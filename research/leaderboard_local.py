"""Adapters for the saved study formats. Only verified local evidence is read."""

import csv
import gzip
import io
import json
import math
import re
from collections import defaultdict
from pathlib import PurePosixPath

from research.leaderboard_history import summaries, supported_json, translate
from research.leaderboard_parity import JOINS, enhance, reconciled_factor
from research.leaderboard_validation import FILES
from services.research_archive_files import digest, evidence_state, verified_bytes

BASE = ".agent-native/experiments/"
GRID = BASE + "nifty-1018/"
MASTER = BASE + "nifty-btst-master-review/00-all-btst-tests.html"
CATALOG = BASE + "btst-monte-carlo/catalogue.csv"
PERIODS = GRID + "graph/periods.json"
WINDOWS = {
    "common": "Common · 14 Mar 2022 – 22 May 2026",
    "training": "Training · Mar 2022 – Dec 2024",
    "later": "Restart · Jan 2025 – May 2026",
    "stress": "Stress · Mar 2022 – May 2026",
    "later-stress": "Restart with stress · Jan 2025 – May 2026",
}
COLUMNS = {
    "trades": ("trades", "closed_trades"),
    "wins": ("wins",),
    "net": ("net_inr", "net_pnl", "net"),
    "fees": ("fees_inr", "recorded_fees_inr"),
    "ret": ("return_pct",),
    "dd": ("max_drawdown_pct", "max_dd_pct", "maxdd_pct", "dd_pct"),
    "win": ("win_pct", "win_rate_pct"),
    "pf": ("profit_factor",),
    "sharpe": ("sharpe",),
    "mc": ("mc_score",),
    "day_dd": ("day_dd_pct",),
    "p05": ("mc_return_p05_pct", "mc_ret05"),
    "dd95": ("mc_dd_p95_pct", "mc_dd95", "dd_pct95"),
    "loss": ("mc_loss_pct", "loss_pct"),
    "avg_win": ("avg_win_inr",),
    "avg_loss": ("avg_loss_inr",),
    "cagr": ("cagr_pct",),
    "sortino": ("sortino",),
    "calmar": ("calmar",),
}
BASIS = "cohort study drawdown_basis comparison_scope symbol market index_name idx basis period sample split stage year month dte_basis dte bps cost_bps slippage_bps start_date end_date capital initial_capital starting_cash horizon block".split()
IDENTITY = "variant_id key id trial book code variant plan model rule name strategy test label arm scenario case setting portfolio method cards scope description".split()
PRIMARY = (
    "win",
    "net",
    "ret",
    "dd",
    "mc",
    "sharpe",
    "loss",
    "dd95",
    "p05",
    "pf",
    "cagr",
    "sortino",
    "calmar",
)


def _num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (ValueError, TypeError, OverflowError):
        return None


def _clean(v):
    return str(v).strip()[:120] if v is not None else ""


def _metrics(row, fields):
    result = {}
    for key, aliases in fields.items():
        for alias in aliases:
            if alias in row and (v := _num(row[alias])) is not None:
                result[key] = abs(v) if key in ("dd", "day_dd", "dd95") else v
                break
    n = result.get("trades")
    w = result.get("wins")
    if n is not None and (n < 0 or not n.is_integer()):
        result.pop("trades")
        n = None
    if w is not None:
        if not n or not 0 <= w <= n or not w.is_integer():
            result.pop("wins")
        elif "win" not in result:
            result["win"] = 100 * w / n
    for key in ("win", "loss"):
        if key in result and not 0 <= result[key] <= 100:
            result.pop(key)
    if n == 0:
        result.pop("win", None)
    return result


def _csv(raw, path):
    stream = io.BytesIO(raw)
    with stream, gzip.GzipFile(fileobj=stream) if path.endswith(".gz") else stream as data:
        with io.TextIOWrapper(data, encoding="utf-8-sig", newline="") as text:
            rows = csv.DictReader(text)
            fields = rows.fieldnames or []
            if not set(fields).intersection(
                {
                    "win_pct",
                    "win_rate_pct",
                    "win_rate",
                    "dd_pct",
                    "max_dd_pct",
                    "maxdd_pct",
                    "max_drawdown_pct",
                    "return_pct",
                    "mc_score",
                    "mc_ret05",
                    "dd_pct95",
                    "net_inr_p50",
                    "net_inr",
                    "sharpe",
                    "closed_trades",
                    "trades",
                    "mc_loss_pct",
                    "return_p05",
                    "new_score",
                    "development_net",
                    "development_net_total",
                    "training_net",
                    "net_pnl_2021_2024",
                    "tr_win",
                    "kept",
                    "wealth_cagr",
                    "sized_mdd_pct",
                    "histCagr",
                    "cagr",
                    "win",
                    "policy",
                    "mc_dd_p95_pct",
                    "mc_return_p05_pct",
                    "loss_pct",
                }
            ):
                return
            size = 0
            for number, item in enumerate(rows, 2):
                size += sum(len(x or "") for x in item.values() if isinstance(x, str))
                if number > 250001 or size > 160 * 1024**2:
                    raise ValueError("Summary exceeds the leaderboard import budget")
                yield from translate(path, number, item)


def _grid(path):
    return re.fullmatch(
        r"(joint|pyramid)/(common|training|later|stress|later-stress|followup)\.csv\.gz",
        path.removeprefix(GRID),
    ) and path.startswith(GRID)


def _variant(source, path, line, key, name, metrics):
    return {
        "id": key or f"row-{line}",
        "name": name[:250] or key or f"Row {line}",
        "source": source,
        "file": path.removeprefix(BASE)[-155:],
        "line": line,
        **metrics,
    }


CHECKS = ("stress", "later", "later-stress")


def _risk_reviews(project, inputs, rows):
    """Keep separate scenarios out of the peer ranks. Only join unambiguous grid variants."""
    base = {row["id"]: row["name"] for row in rows}
    if len(base) != len(rows):
        return {}
    reviews = {}
    for period in CHECKS:
        for group in _main_group(project, inputs, period):
            seen = set()
            for peer in group["rows"]:
                key = peer["id"]
                if key in seen:
                    raise ValueError("Ambiguous stress result")
                seen.add(key)
                if base.get(key) != peer["name"]:
                    continue
                reviews.setdefault(key, {}).setdefault("scenarios", {})[period] = {
                    k: peer[k] for k in ("net", "dd", "mc", "trades", "fees") if k in peer
                }
    return reviews


def _main_group(project, inputs, period):
    rows = []
    for path, (ref, owners) in inputs.items():
        if not _grid(path) or not path.endswith((f"/{period}.csv.gz", "/followup.csv.gz")):
            continue
        for n, item in _csv(verified_bytes(project, ref), path):
            if item["period"] != period:
                continue
            fields = ("portfolio", "experiment", "parent", "family", "trigger", "stop", "target")
            tags = [item[k] for k in fields if item.get(k)]
            tags += [
                f"{k} {item[k]}" for k in ("S03", "S06", "gate", "A", "B", "btst_sl") if item.get(k)
            ]
            values = _metrics(
                item,
                {
                    **COLUMNS,
                    "mc": ("score",),
                    "fees": ("fees",),
                    "loss": ("mc_loss",),
                    "avg_win": ("avg_win",),
                    "avg_loss": ("avg_loss",),
                },
            )
            factor = reconciled_factor(item)
            if factor is not None:
                values.setdefault("pf", factor)
            rows.append(_variant(owners[0]["id"], path, n, item["key"], " · ".join(tags), values))
    if rows:
        cost = "Higher slippage" if "stress" in period else "Base costs"
        yield {
            "id": "n1018-" + period,
            "reviews": _risk_reviews(project, inputs, rows) if period == "common" else {},
            "label": "NIFTY 10:18 · " + WINDOWS[period],
            "description": f"{cost} · ₹1,00,000 start. Related historical configurations, including controls. Minute account drawdown includes gaps. Daily Sharpe × √252. Monte Carlo uses 5,000 paths of 252 sessions, 20-session blocks and seed 1018. Previously examined data.",
            "rows": rows,
        }


def _source(owners, study, section):
    for r in owners:
        if r["key"].startswith("group:") and study and r["family"] == study:
            return r["id"]
        if section and r["key"].startswith("periods:") and f"/{section}:" in r["key"]:
            return r["id"]
    return owners[0]["id"]


def _inputs(raw, path):
    if path == MASTER:
        # Parse the inert JSON data element only. No HTML or script execution.
        from research.archive_import import _embedded_catalog

        data = _embedded_catalog(raw)
        for i, values in enumerate(data["rows"], 1):
            yield i, dict(zip(data["fields"], values, strict=True))
    elif path == PERIODS:
        data = json.loads(raw)
        for section in ("rows", "mc"):
            for i, row in enumerate(data[section], 1):
                if section == "mc" or row.get("grain") == "official":
                    yield i, dict(row, section=section)
    elif supported_json(path):
        yield from summaries(raw)
    elif path.endswith(".parquet"):
        import pyarrow.parquet as pq

        cols = "symbol trial strategy eligible n wins win_pct net_pct maxdd_pct sharpe sortino calmar profit_factor mc252_p05_pct mc252_loss_pct mc252_dd_p95_pct code combo".split()
        with io.BytesIO(raw) as stream, pq.ParquetFile(stream) as reader:
            if reader.metadata.num_rows > 250000:
                raise ValueError("Spot grid exceeds the leaderboard budget")
            i = 0
            for batch in reader.iter_batches(batch_size=2048, columns=cols, use_threads=False):
                for row in batch.to_pylist():
                    i += 1
                    if row.get("eligible", True):
                        yield i, row
    else:
        yield from _csv(raw, path)


def _basis(row, path, sim):
    result = []
    for k in BASIS + ["section", "start", "end", "initial"]:
        v = _clean(row.get(k))
        if not v or (k in ("start", "end") and not re.match(r"^\d{4}-\d\d-\d\d$", v)):
            continue
        if k == "initial" and _num(v) is None:
            continue
        if k == "symbol" and len(v) > 25:
            continue
        result.append(
            f"{k} {v}" if k in ("bps", "capital", "block", "initial", "horizon", "year") else v
        )
    if sim:
        result.append("Monte Carlo · simulated medians")
    return tuple(result)


def _columns(path, first):
    fields = COLUMNS.copy()
    if path.startswith(BASE + "nifty-") and not path.startswith(GRID) and "closed_trades" in first:
        fields["win"] += ("win_rate",)
        if "btst-hm-" in path:
            fields.update(
                win=("win_pct", "win_rate_pct", "win_rate", "win"), pf=("profit_factor", "PF")
            )
    if path.startswith(GRID):
        fields.update(avg_win=("avg_win",), avg_loss=("avg_loss",))
        if "marked_dd_pct" in first and "filled" in first:
            fields.update(dd=("marked_dd_pct",), trades=("filled",))
        if "mc_ret05" in first and "mc_dd95" in first:
            fields.update(mc=("score",), loss=("mc_loss",))
        if "mc_dd_p95" in first:
            fields["dd95"] = ("mc_dd_p95",)
    if path == PERIODS:
        fields.update(p05=("return_p05",), dd95=("dd_p95",))
    if path.endswith(".parquet"):
        fields.update(
            trades=("n",),
            ret=("net_pct",),
            p05=("mc252_p05_pct",),
            loss=("mc252_loss_pct",),
            dd95=("mc252_dd_p95_pct",),
        )
    if "net_inr_p50" in first:
        fields.update(
            net=("net_inr_p50",),
            ret=("return_pct_p50",),
            dd=("max_dd_pct_p50",),
            p05=("return_pct_p05",),
            dd95=("max_dd_pct_p95",),
        )
    return fields


def _generic(project, path, ref, owners):
    groups = defaultdict(list)
    fields = None
    title = (
        path.removeprefix(BASE)
        .removesuffix(".gz")
        .rsplit(".", 1)[0]
        .replace("/", " · ")
        .replace("-", " ")
    )
    for n, row in _inputs(verified_bytes(project, ref), path):
        if fields is None:
            if not set(row).intersection(
                {
                    "win_pct",
                    "win_rate_pct",
                    "win_rate",
                    "max_drawdown_pct",
                    "max_dd_pct",
                    "dd_pct",
                    "maxdd_pct",
                    "dd_pct95",
                    "mc_ret05",
                    "mc_score",
                    "net_inr",
                    "net_inr_p50",
                    "return_pct",
                    "sharpe",
                    "mc_loss_pct",
                    "return_p05",
                    "net_pnl",
                    "mc_dd_p95_pct",
                    "mc_return_p05_pct",
                    "loss_pct",
                    "cagr_pct",
                }
            ):
                return
            if "date" in row and not ("variant_id" in row or "study" in row):
                return
            fields = _columns(path, row)
        values = _metrics(row, fields)
        sim = "net_inr_p50" in row
        if sim and (paths := _num(row.get("paths"))) and paths > 0:
            losing = _num(row.get("losing_paths"))
            if losing is not None and 0 <= losing <= paths:
                values["loss"] = 100 * losing / paths
        if not any(k in values for k in PRIMARY):
            continue
        if not set(row).intersection(
            IDENTITY
            + ["symbol", "idx", "index_name", "cohort", "market", "period", "size", "sample"]
        ):
            continue
        basis = _basis(row, path, sim)
        if values.get("trades") == 0:
            basis += ("No closed trades",)
        names = list(dict.fromkeys(_clean(row[k]) for k in IDENTITY if _clean(row.get(k))))
        key = names[0] if names else f"row-{n}"
        source = _source(
            owners, row.get("study") if path in (MASTER, CATALOG) else "", row.get("section")
        )
        groups[basis].append(_variant(source, path, n, key, " · ".join(names), values))
        if len(groups) > 1500:
            raise ValueError("Too many groups in " + path)
    for basis, rows in groups.items():
        label = " · ".join([title, *basis])
        description = "Within this saved table only. " + (
            " · ".join(basis) or "See the source for the evaluation window and assumptions."
        )
        if path.endswith(".parquet"):
            description += " Eligible spot signals. Returns are percentages. No rupee P&L."
        if path == CATALOG:
            description += " Net is historical. Drawdown and loss frequency use simulated daily marks. Labels may share paths."
        if path.endswith("all-setups-by-dte.csv"):
            description += " Attribution by days to expiry. Starting cash may vary between setups."
        if sim:
            description += " Net, return and drawdown are separate path medians. Loss frequency uses losing paths / paths."
        yield {
            "id": "local-" + digest(json.dumps([path, basis]).encode())[:20],
            "label": label[:330],
            "description": description[:600],
            "rows": rows,
        }


def local_batches(project, records):
    """Yield stable source sets and lazy loaders so unchanged tables cost no CSV parsing."""
    refs = {}
    owners = defaultdict(list)
    order = {"series": 0, "study": 1, "group": 2, "periods": 3, "note": 4}
    for r in sorted(records, key=lambda x: order.get(x["key"].partition(":")[0], 5)):
        for ref in r["_refs"]:
            path = ref["path"]
            if not ref.get("sha256") or evidence_state(project, ref) != "available":
                continue
            refs.setdefault(path, ref)
            if ref["sha256"] == refs[path]["sha256"]:
                owners[path].append(r)

    def key_for(path):
        return [
            path,
            refs[path]["sha256"],
            [o["id"] for o in owners[path] if not o["key"].startswith("note:")]
            or [owners[path][0]["id"]],
        ]

    paths = sorted(refs)
    for period in WINDOWS:
        selected = {
            p: (refs[p], owners[p])
            for p in paths
            if _grid(p) and p.endswith((f"/{period}.csv.gz", "/followup.csv.gz"))
        }
        if selected:
            # Auxiliary sources invalidate the common review, without counting as base results.
            extras = {
                p: (refs[p], owners[p])
                for p in paths
                if period == "common" and _grid(p) and p.endswith(tuple(f"/{k}.csv.gz" for k in CHECKS))
            }
            yield (
                "n1018-" + period,
                [key_for(p) for p in selected] + [[p, refs[p]["sha256"], []] for p in extras],
                lambda s={**selected, **extras}, w=period: _main_group(project, s, w),
            )
    for path in paths:
        file = PurePosixPath(path).name
        if file in FILES:
            continue
        if _grid(path) or (
            path.startswith((GRID + "joint/", GRID + "pyramid/"))
            and file not in ("sensitivity.csv", "block_tests.csv", "resize.csv")
        ):
            continue
        if path.endswith((".csv", ".csv.gz")):
            if file != "orders-results.csv" and re.search(
                r"^(?:equity|ledger|trades|tickets|orders|fills|daily|paths|signals|transactions|picks)(?:[-.]|$)",
                file,
                re.I,
            ):
                continue
        elif not supported_json(path) and path not in (
            MASTER,
            PERIODS,
            GRID + "lab/exits/full/spot-results.parquet",
            GRID + "lab/exits/full/spot-combinations.parquet",
        ):
            continue
        inputs = [key_for(path)]
        if path in JOINS and all(k in refs for k in JOINS[path]):
            inputs.extend([k, refs[k]["sha256"], []] for k in JOINS[path])
            yield (
                path,
                inputs,
                lambda p=path: enhance(project, p, refs, _generic(project, p, refs[p], owners[p])),
            )
        else:
            yield path, inputs, lambda p=path: _generic(project, p, refs[p], owners[p])
