"""Explicit, replaceable links between archive records, strategy sources and decisions."""

from collections import Counter, defaultdict
from hashlib import sha256
from posixpath import dirname

from research import graph_collections as groups
from research.archive_import import _key

PREFIX = "oa_lineage:"
VERSION = 4
ARCHIVE = "oa_archive:"

# Reviewed aliases refer to the complete declared family, never a keyword or a score.
# Other curated definitions can declare their own exact openalgo_families.
_FAMILIES = {"NIFTY BTST · staged +2 with daily HM": "hm_chat"}
# These curated definitions explicitly cite the corresponding study's evidence.
_DEFINITIONS = ("oa_ihs", "oa_kronos", "oa_btst")
# An audit or research journey describes the inventory, not a tested strategy.
_OVERVIEWS = {"Strategy Leaderboard · Coverage", "NIFTY 10:18 · BTST · Strategy evidence"}


def _pins(row):
    return {(f["path"], f["sha256"]) for f in row.get("_refs", ()) if f.get("sha256")}


def _type(row):
    return (row.get("key") or "").partition(":")[0]


def _parents(row, rows):
    """Importer-authored associations only. Exclude catalog/lesson containers."""
    parents = [rows[x] for x in row.get("related", ()) if x in rows and _type(rows[x]) == "study"]
    if _type(row) in {"group", "lesson"}:
        files = ("catalogue.csv", "00-all-btst-tests.html", "lessons.json", "archives.json")
        parents = [p for p in parents if not any(f.endswith(files) for f in p["files"])]
    return parents


def project(rows, nodes, edges, metadata, link):
    """Add only archive-owned edges. Reuse an existing directed pair when appropriate."""
    by_id = {n["id"]: n for n in nodes}
    pairs = {(e["source"], e["target"]): e for e in edges}
    curated = {k: n for k, n in by_id.items() if not n.get("_archive_projection")}
    membership = groups.memberships(groups.build(list(curated.values()), []))
    strategies = {k for k in curated if membership[k] == groups.STRATEGIES}
    # A multi-strategy notebook has no single baseline. Follow explicit evaluation
    # and resampling links to identify the rules actually represented in each view.
    runs = defaultdict(set)
    period_rules = defaultdict(set)
    for edge in edges:
        if (
            edge.get("relation") == "evaluated_in"
            and edge.get("confidence") == "EXTRACTED"
            and edge["source"] in strategies
            and edge["target"] in curated
        ):
            runs[edge["target"]].add(edge["source"])
            period_rules[curated[edge["target"]].get("source_file"), "rows"].add(edge["source"])
    for edge in edges:
        if (
            edge.get("relation") == "resampled_as"
            and edge.get("confidence") == "EXTRACTED"
            and edge["source"] in runs
            and edge["target"] in curated
        ):
            period_rules[curated[edge["target"]].get("source_file"), "mc"].update(
                runs[edge["source"]]
            )
    aliases = defaultdict(set)
    for name, key in _FAMILIES.items():
        if key in strategies:
            aliases[name].add(key)
    for key in strategies:
        names = curated[key].get("openalgo_families", [])
        if isinstance(names, list):
            for name in names:
                if isinstance(name, str) and name:
                    aliases[name].add(key)

    def add(role, identity, title, description, row):
        uid = PREFIX + role + ":" + sha256(identity.encode()).hexdigest()
        if uid not in by_id:
            origin = by_id[ARCHIVE + row["id"]]
            node = {
                **metadata,
                "id": uid,
                "label": title,
                "norm_label": title.casefold(),
                "description": description,
                "source_file": origin["source_file"],
                "source_location": row["id"],
                "href": origin["href"],
                "openalgo_collection": groups.DECISIONS
                if role == "decision"
                else groups.STRATEGIES,
            }
            nodes.append(node)
            by_id[uid] = node
        elif not by_id[uid].get("_archive_projection"):
            raise ValueError("Conflicting Graphify lineage ID")
        return uid

    def attach(key, target, role, relation, proof):
        source = ARCHIVE + key
        edge = pairs.get((source, target))
        if edge is None:
            link(source, target, relation, by_id[source]["source_file"], key)
            edge = pairs[source, target] = edges[-1]
        if edge.get("_archive_projection") and edge.get("confidence") == "EXTRACTED":
            edge.update(lineage=role, evidence=proof)
            if role in {"strategy", "strategy_set", "decision"}:
                roles[key][role].add(target)

    roles = defaultdict(lambda: defaultdict(set))
    lessons = defaultdict(set)
    documents = defaultdict(set)
    # A curated lesson may cite several studies even though it has one primary topic.
    for e in edges:
        a, b = e["source"], e["target"]
        if e.get("confidence") != "EXTRACTED":
            continue
        if e.get("relation") == "draws_on_study" and membership.get(a) == groups.DECISIONS:
            lessons[b].add(a)
        if e.get("relation") == "documented_by" and a.startswith(ARCHIVE):
            documents[a[len(ARCHIVE) :]].add(b)

    ordered = sorted(rows)
    problems = {}
    overview = set()
    studies = {r["key"]: r for r in rows.values() if _type(r) == "study"}
    # One note can describe a whole folder only if it pins every saved study file.
    # An incidental shared ledger or a previous search result never establishes identity.
    notes = defaultdict(set)
    pinned_studies = defaultdict(set)
    partial = defaultdict(set)
    for key in ordered:
        r = rows[key]
        if _type(r) != "note":
            continue
        pinned = _pins(r)
        for directory in sorted({dirname(f) for f, _ in pinned}):
            study = studies.get(_key("study", directory))
            if not study:
                continue
            evidence = _pins(study)
            if evidence and len(evidence) == len(study["files"]) and evidence <= pinned:
                notes[study["id"]].add(key)
                pinned_studies[key].add(study["id"])
                attach(key, ARCHIVE + study["id"], "source", "uses_study", "matching file digests")
            elif evidence & pinned and study["id"] in r.get("related", ()):
                partial[study["id"]].add(key)

    def strategy(key, target, proof, role="strategy"):
        attach(
            key,
            target,
            role,
            "references_strategy" if role == "strategy" else "references_strategy_set",
            proof,
        )

    def inherit(key, parent, proof):
        for role in ("strategy", "strategy_set"):
            for target in sorted(roles[parent][role]):
                strategy(key, target, proof, role)

    def scope(row, identity, title, proof, role="strategy_set"):
        description = (
            "Identical saved source definition. Run settings and results remain separate."
            if role == "strategy"
            else "Research scope only. Individual variants and their results remain separate."
        )
        target = add(role, identity, title, description, row)
        strategy(row["id"], target, proof, role)

    for key in ordered:
        r = rows[key]
        kind = _type(r)
        family = r.get("family") or ""
        docs = documents[key]
        decisions = {d for d in docs if membership.get(d) == groups.DECISIONS}
        for doc in docs:
            decisions.update(lessons[doc])
        for target in sorted(decisions):
            attach(
                key,
                target,
                "decision",
                "cited_by_decision",
                "exact archive topic" if target in docs else "curated study citation",
            )
        for uid, label, reason in r.get("_decisions", ()):
            target = add("decision", "event:" + uid, label, reason, r)
            attach(key, target, "decision", "has_decision", "current decision for source job")
        if (
            kind in {"note", "finding", "lesson"}
            and r.get("summary")
            and r.get("status")
            and not decisions
        ):
            if r.get("kind") == "finding":
                roles[key]["decision"].add(ARCHIVE + key)
            else:
                target = add(
                    "decision",
                    "conclusion:" + r["key"],
                    f"{r['status']} · {r['title']}",
                    r["summary"],
                    r,
                )
                attach(key, target, "decision", "has_finding", "saved status and conclusion")
        if kind == "note":
            ids = set(r.get("_strategy_ids", ()))
            if ids:
                if ids - strategies:
                    problems[key] = "unknown or non-strategy ID"
                for target in sorted(ids & strategies):
                    strategy(key, target, "declared strategy_ids")
            elif family in _OVERVIEWS:
                overview.add(key)
            elif len(aliases[family]) == 1:
                strategy(key, next(iter(aliases[family])), "declared family: " + family)
            elif len(aliases[family]) > 1:
                problems[key] = "ambiguous strategy family"
            elif family:
                scope(r, "family:" + family, "Strategy family · " + family, "declared family")
        elif r.get("_strategy"):
            source, fingerprint = r["_strategy"]
            role = "strategy_set" if source == "experiment" else "strategy"
            scope(
                r,
                source + ":" + fingerprint,
                f"{source.capitalize()} · {fingerprint[:12]}",
                "saved " + source + " fingerprint",
                role,
            )
        elif r.get("source") == "portfolio" and kind == "portfolio":
            receipt = r["key"].rsplit(":", 1)[0]
            scope(r, receipt, "Portfolio · " + r["title"].partition(" · ")[2], "same saved receipt")
        elif r.get("source") == "research" and r.get("scope") in {"acquire", "prepare"}:
            overview.add(key)

    for key in ordered:
        r = rows[key]
        if _type(r) != "study":
            continue
        if r.get("_report_finding") and not notes[key]:
            path, location, heading, excerpt = r["_report_finding"]
            target = add(
                "decision", "report:" + r["key"], "Report finding · " + heading, excerpt, r
            )
            by_id[target].update(source_file=path, source_location=location)
            attach(key, target, "decision", "reports_finding", "verified report lead")
        for review in sorted(partial[key]):
            for target in sorted(roles[review]["decision"]):
                if target in curated and target not in documents[review]:
                    continue
                if target not in roles[key]["decision"]:
                    attach(
                        key,
                        target,
                        "context",
                        "cited_in_review",
                        "partial evidence citation by " + rows[review]["key"],
                    )
        if len(notes[key]) == 1:
            parent = next(iter(notes[key]))
            if parent in overview:
                overview.add(key)
                continue
            inherit(key, parent, "study files pinned by note " + rows[parent]["key"])
            for target in sorted(roles[parent]["decision"]):
                attach(key, target, "decision", "has_study_finding", "study files pinned by note")
        for target in _DEFINITIONS:
            if target in strategies and curated[target].get("source_file") in r["files"]:
                strategy(
                    key, target, "definition cites study file " + curated[target]["source_file"]
                )
        for path in sorted(r["files"]):
            for target in sorted(period_rules.get((path, "rows"), ())):
                strategy(key, target, "evaluated_in saved results " + path)
        if not roles[key]["strategy"] and not roles[key]["strategy_set"]:
            scope(r, r["key"], "Study scope · " + r["title"], "registered study key")

    for key in ordered:
        r = rows[key]
        kind = _type(r)
        if kind in {"group", "series", "finding", "lesson", "periods"}:
            parents = _parents(r, rows)
            if kind == "periods":
                for path in r["files"]:
                    for field in ("rows", "mc"):
                        if r["key"] == _key("periods", path + "/" + field):
                            for target in sorted(period_rules[path, field]):
                                strategy(
                                    key,
                                    target,
                                    "evaluated_in"
                                    + (" and resampled_as" if field == "mc" else "")
                                    + " in "
                                    + path,
                                )
            if kind == "group":
                for pk in r["related"]:
                    if pk in rows and _type(rows[pk]) == "study" and rows[pk] not in parents:
                        attach(
                            key, ARCHIVE + pk, "source", "in_catalog", "catalog containing group"
                        )
            for parent in sorted(parents, key=lambda p: p["id"]):
                pk = parent["id"]
                if pk in overview:
                    overview.add(key)
                    continue
                if kind != "periods" or not roles[key]["strategy"]:
                    inherit(key, pk, "imported source study " + parent["key"])
                attach(key, ARCHIVE + pk, "source", "uses_study", "imported source study")
                if kind in {"finding", "lesson"}:
                    for target in sorted(roles[key]["decision"]):
                        attach(pk, target, "decision", "has_study_finding", "finding cites study")
            if not parents and kind == "group":
                scope(r, r["key"], "Catalog group · " + r["family"], "saved catalog study group")
        elif r.get("source") == "research" and r.get("scope") == "portfolio_analysis":
            for parent in r["related"]:
                inherit(key, parent, "native parent job " + parent)
        elif (
            kind == "note"
            and not roles[key]["strategy"]
            and not roles[key]["strategy_set"]
            and key not in problems
        ):
            if key not in overview:
                for study in sorted(pinned_studies[key]):
                    inherit(key, study, "pinned study files")

    # Do this last so a native simulation can refer to a parent analysis.
    for key in ordered:
        r = rows[key]
        if r.get("source") == "research" and key.startswith("research_mc-"):
            parent = "research_" + key.removeprefix("research_mc-")
            if parent in rows and parent in r["related"]:
                inherit(key, parent, "native resampling parent " + parent)
                attach(key, ARCHIVE + parent, "source", "resamples", "native resampling parent")
                for target in sorted(roles[parent]["decision"]):
                    attach(
                        key, target, "decision", "parent_decision", "decision on parent job only"
                    )

    counts = Counter()
    reviewed = {e["source"] for e in edges if e.get("lineage") == "context"}
    context = reviewed | {
        e["source"]
        for e in edges
        if e.get("lineage") == "source"
        and e["target"].startswith(ARCHIVE)
        and (roles[e["target"][len(ARCHIVE) :]]["decision"] or e["target"] in reviewed)
    }
    for key in ordered:
        subject = (
            "strategy"
            if roles[key]["strategy"]
            else "strategy_set"
            if roles[key]["strategy_set"]
            else "supporting"
            if key in overview
            else "unresolved"
        )
        if subject == "unresolved":
            problems.setdefault(key, "no unambiguous strategy source")
        by_id[ARCHIVE + key]["lineage"] = {
            "subject": subject,
            "decisions": len(roles[key]["decision"]),
            **({"warning": problems[key]} if key in problems else {}),
        }
        counts[subject] += 1
        if roles[key]["decision"]:
            counts["with_decision"] += 1
        elif ARCHIVE + key in context:
            counts["with_study_context_only"] += 1
        if rows[key].get("kind") == "monte_carlo" and subject in ("strategy", "strategy_set"):
            counts["linked_simulations"] += 1
    return {**counts, "warnings": len(problems), "review": sorted(problems)[:10]}
