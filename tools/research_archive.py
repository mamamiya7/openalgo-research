"""Search the project archive before a study, then index its saved evidence and conclusion."""

import argparse
import json
import sys
import time
from pathlib import Path

from sqlalchemy.exc import SQLAlchemyError

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from database.research_db import ResearchStore  # noqa: E402
from services import research_archive as archive  # noqa: E402
from services.research_archive_files import INDEX_DIR, LOCAL  # noqa: E402
from tools import research_archive_runtime as runtime  # noqa: E402
from tools import strategy_leaderboard as board  # noqa: E402

BOARD_COMMANDS = ("rank", "methods", "cohorts")


def _lookup(store, owner, source, args):
    if args.command == "show":
        result = archive.detail(store, owner, args.query)
        if args.query.startswith("local_"):
            with archive._session(store, owner, "local") as db:
                entry, data = archive._saved(db, "local", owner, args.query[6:])
                result["key"] = entry.key
                for item, ref in zip(result["files"], data["files"], strict=True):
                    item.update(path=ref["path"], sha256=ref.get("sha256"))
        return result
    return archive.search(
        store,
        owner,
        source=source,
        q=args.query,
        limit=args.limit,
        offset=args.offset,
        kind=args.kind,
        prefer_title=args.command == "before" and not args.method,
    )


def _refresh(store, root, args):
    scheduled = args.command == "tick"
    # A verified answer must see a complete generation. Give the scheduled
    # writer time to finish a cold backfill without polling a partial snapshot.
    verified = args.command == "rank" or (args.command == "before" and args.method)
    timeout = 240 if verified or args.command == "after" else 5 if args.command == "before" else 60
    with runtime.publishing(root, timeout=timeout):
        try:
            initialize = not (root / "research.db").exists() or args.command == "sync"
            if initialize:
                store.initialize()
            result = runtime.refresh(
                PROJECT, store, explicit=args.record, scheduled=scheduled, full=initialize
            )
            if verified:
                from tools.verified_rank import lookup

                if (
                    result.get("leaderboard", {}).get("status") not in ("updated", "unchanged")
                    or result.get("graph", {}).get("status") not in ("updated", "unchanged")
                    or result.get("notes_needing_review")
                    or result["sync"].get("unavailable")
                ):
                    raise ValueError("Incomplete refresh. Cannot certify an answer.")
                result["ranking"] = lookup(PROJECT, store, args, force=args.reverify)
        except Exception as error:
            if scheduled:
                runtime._write(
                    root / "heartbeat.json",
                    {"time": time.time(), "status": "error", "reason": type(error).__name__},
                )
            raise
        if result.get("leaderboard", {}).get("diagnostic_warnings"):
            result.setdefault("warnings", []).append(
                "Some strategy diagnostics are unavailable. Check leaderboard.diagnostic_warnings."
            )
        if scheduled:
            failed = (
                result.get("graph", {}).get("status") in ("missing", "unavailable")
                or result.get("leaderboard", {}).get("diagnostic_warnings")
                or result.get("notes_needing_review")
                or result["sync"].get("unavailable")
            )
            runtime._write(
                root / "heartbeat.json",
                {"time": time.time(), "status": "incomplete" if failed else "ok", **result},
            )
            if failed:
                raise SystemExit(1)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        choices=("before", "after", "sync", "search", "show", "tick", "software", *BOARD_COMMANDS),
    )
    parser.add_argument("--method", default="")
    parser.add_argument(
        "--dd-below", type=float, help="Exclusive maximum drawdown in percentage points"
    )
    parser.add_argument("--mc-above", type=float, help="Exclusive minimum Monte Carlo score")
    parser.add_argument(
        "--reverify", action="store_true", help="Recheck the ranking even on an identical snapshot"
    )
    parser.add_argument("--cohort", default="")
    parser.add_argument(
        "--reference",
        default="",
        help="Compare against this exact verified variant ID in the selected group",
    )
    for name in board.FILTERS:
        parser.add_argument("--" + name.replace("_", "-"), type=float)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--kind", default="")
    parser.add_argument("--limit", default=12, type=int)
    parser.add_argument("--offset", default=0, type=int)
    parser.add_argument("--record", type=Path, help="JSON conclusion to append after a study")
    args = parser.parse_args()
    args.method = {
        "oos": "oos_return_pct",
        "validation": "validation_return_pct",
        "later": "later_return_pct",
        "recovery": "recovery_sessions",
    }.get(args.method, args.method)
    if args.command == "rank" and not args.method:
        args.method = "win"
    if (
        args.dd_below is not None or args.mc_above is not None or args.reverify or args.reference
    ) and (args.command not in ("rank", "before") or not args.method):
        parser.error("Strict thresholds and revalidation require rank or before with --method.")
    if args.record and args.command != "after":
        parser.error("--record is only available with after")
    if args.command in ("before", "show") and not args.query.strip():
        parser.error("Supply a search phrase for before or an archive ID for show")
    root = PROJECT / INDEX_DIR
    if args.command in ("search", "show") and not (root / "research.db").is_file():
        parser.error("Run sync first to index the local evidence")
    store = ResearchStore(root)
    # Only the private project catalog is writable. No app launch, .env or broker calls.
    store.archive_root = PROJECT
    store.archive_owner = LOCAL
    result = {}
    try:
        if args.command in ("software", "tick"):
            from tools.graphify_software import refresh

            # Check software before a potentially long leaderboard rebuild. Never
            # let a failed parser prevent the independent archive refresh.
            try:
                software = refresh(PROJECT, store, scheduled=args.command == "tick")
            except Exception as exc:
                if args.command == "software":
                    raise
                software = {"status": "error", "reason": type(exc).__name__}
            if args.command == "software":
                print(json.dumps(software, indent=2))
                if software.get("errors"):
                    raise SystemExit(1)
                return
        if args.command in ("before", "sync", "after", "tick", *BOARD_COMMANDS):
            try:
                result.update(_refresh(store, root, args))
            except (OSError, RuntimeError, ValueError, LookupError, SQLAlchemyError) as error:
                if args.command == "rank" or (args.command == "before" and args.method):
                    parser.error(
                        str(error)
                        if isinstance(error, ValueError)
                        else "Verification unavailable. Check the archive and Graphify."
                    )
                if args.command != "before" or not (root / "research.db").is_file():
                    raise
                result["sync"] = {"status": "unavailable", "reason": type(error).__name__}
            if args.command == "tick":
                if software["status"] in ("error", "incomplete"):
                    raise SystemExit(1)
                return
            if args.command in BOARD_COMMANDS:
                if result.get("leaderboard", {}).get("status") not in ("updated", "unchanged"):
                    parser.error(
                        "Leaderboard refresh unavailable. Check the archive binding and sync status."
                    )
                try:
                    if args.command == "rank":
                        result.update(result.pop("ranking"))
                    else:
                        result.update(board.lookup(PROJECT, store, args))
                except ValueError as exc:
                    parser.error(str(exc))
                print(json.dumps(result, ensure_ascii=True, indent=2))
                return
        if args.command == "before":
            # Keep high-signal paths before potentially long result previews.
            result["research_paths"] = []
        try:
            with runtime.sources(PROJECT, store) as (catalog, owner, source):
                result.update(_lookup(catalog, owner, source, args))
        except (OSError, RuntimeError, KeyError, SQLAlchemyError, ValueError):
            if args.command == "show" and not args.query.startswith("local_"):
                raise
            result.update(_lookup(store, LOCAL, "local", args))
            result.setdefault("warnings", []).append(
                "Desktop lookup unavailable. Showing project records only."
            )
        for row in result.get("items", [result]):
            row["url"] = "http://127.0.0.1:5000/scanner-research?view=archive&id=" + row["id"]
        if args.command in ("show", "after"):
            record_id = (
                result.get("note", {}).get("record_id")
                if args.command == "after"
                else result.get("id")
            )
            if record_id:
                try:
                    result["graph_connections"] = runtime.graph_connections(PROJECT, record_id)
                except (ValueError, KeyError, OSError):
                    result.setdefault("warnings", []).append(
                        "No current Graphify links for this record."
                    )
        if args.command == "before":
            if not args.method and result.get("leaderboard", {}).get("status") in (
                "updated",
                "unchanged",
            ):
                try:
                    result["leaderboard"].update(
                        board.hints(board.load(PROJECT, store)[0], args.query)
                    )
                except (OSError, ValueError):
                    result.setdefault("warnings", []).append(
                        "Leaderboard changed. Refresh before use."
                    )
            if result["sync"].get("status") == "unavailable":
                result.setdefault("warnings", []).append(
                    "Refresh failed. Saved results may be out of date."
                )
            try:
                result["graph_matches"] = runtime.graph_matches(
                    PROJECT,
                    args.query,
                    hits=result.get("items", []),
                    paths=result["research_paths"],
                )
            except (ValueError, OSError, KeyError):
                result.setdefault("warnings", []).append("Graphify lookup unavailable.")
        print(json.dumps(result, ensure_ascii=True, indent=2))
    finally:
        store.close()


if __name__ == "__main__":
    main()
