"""Read historical, offline research as evidence. Never import or execute a study's code.

One study per folder, with linked views of grouped trials, simulation series and
hand-written findings. Counts describe source rows, not independent strategies.
The originals remain authoritative, including their units and precision.
"""

import csv
import gzip
import hashlib
import html
import json
import os
import posixpath
import re
import stat
from collections import defaultdict
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

_ROOTS = (
    ".agent-native/experiments",
    ".agent-native/options-backtest/public-nifty-1m",
    ".agent-native/options-backtest/fia-october",
    ".agent-native/preview-fia-backtest",
    "workspace/backtests",
    "workspace/research",
)
_ROOT_PARTS = tuple(PurePosixPath(x).parts for x in _ROOTS)
_EXCLUDED = re.compile(
    r"(?:^|[ ._-])(?:account-credentials|api-?keys?|auth|broker-trigger|cache|cleanup|"
    r"config|controller|cookies?|credentials?|current-session|databases?|db|dist|env|examples|graphify|"
    r"history-check|host|installation|installed|keys?|live|logs?|log-view|manual-preview|"
    r"master-timeout|node_modules|paper|passwords?|private|rehearsal|retry|"
    r"runtime|secrets?|startup|telegram|templates?|tokens?|venv|vendor|handoff|"
    r"candles|quotes|download|pid|portfolio_notes|sessions?-cookie)(?:$|[ ._-])"
    r"|password|passphrase|credential|secret|api.?key|token|cookie|session.?id|"
    r"access.?key|\.bak\.|\.pem\.",
    re.I,
)
_EXTENSIONS = (".html", ".csv", ".csv.gz", ".json", ".md")
_PARQUET = re.compile(
    r"(?:spot-(?:combinations?|combination-years|results|yearly)|(?:focus-)?trades|"
    r"portfolio-sheets|transactions|daily-paise-\w+|instructions|fills|signals|"
    r"results|equity|trials|ledger|archive|breadth|context|controls)\.parquet",
    re.I,
)
_ANCHOR = re.compile(
    r"(^|[-_. ])(?:reports?|findings?|review|analysis|optimization|optimisation|"
    r"results?|summary|comparisons?|backtests?|catalogue|explorer|simulations?|"
    r"scenarios?|trials|validation|monte[-_ ]?carlo|what[-_ ]?if|lots|sizes|reasons|"
    r"portfolios|sizing|stud(?:y|ies)|variants|withdrawals|replay-evidence|periods|"
    r"lessons|archives|trades?|equity|ledger|benchmark|metrics?|scores?|performance|"
    r"returns?|traces?)([._ -]|$)",
    re.I,
)
_GRID = re.compile(
    r"(^|[-_. ])(?:results?|summary|catalogue|comparisons?|simulations?|trials|"
    r"portfolios|scenarios?|variants?|search|grid|ranking|training|common|stress|"
    r"sensitivity|locked|resize|annual-resets|bootstrap|uncertainty|block_tests|"
    r"sizing|sizes|lots|starts|withdrawals|reasons|risk|alpha-review|monte[-_ ]?carlo|"
    r"option-sheets|intact|followup|later|focus|cases|all-setups-by-dte)"
    r"\.csv(?:\.gz)?$",
    re.I,
)
_SPECIAL = "00-research-inventory.html"
_HEADERS = (
    "test trial label name rule study id plan key strategy period scope case variant symbol "
    "year family direction condition exit_rule book bps start end horizon block paths "
    "capital net_pnl net trades closed_trades cagr_pct max_drawdown_pct drawdown_basis "
    "return_pct recommendation validation settings path p05 median p95 loss_pct dd_pct95 "
    "mc_loss_pct mc_dd_p95"
).split()
_LIMIT = 64 * 1024 * 1024


def _safe_part(part):
    return (
        re.fullmatch(r"\w[\w. +()_-]{0,179}", part)
        and not part.endswith((" ", "."))
        and not part.startswith("__")
        and not _EXCLUDED.search(part)
    )


def is_evidence_path(rel: str) -> bool:
    """Check syntax and location only. Recheck file identity and ancestry at read time."""
    if not isinstance(rel, str) or len(rel) > 460:
        return False
    parts = tuple(rel.split("/"))
    prefix = next((p for p in _ROOT_PARTS if p == parts[: len(p)]), None)
    if not prefix or not 1 <= len(parts) - len(prefix) <= 8:
        return False
    if any(p.lower() == "parquet" for p in parts[:-1]) or not all(
        _safe_part(part) for part in parts[len(prefix) :]
    ):
        return False
    name = parts[-1].lower()
    if name in {_SPECIAL, "00-backtest-library.html", "research-index.md", "report.in.html"}:
        return False
    if re.fullmatch(r"(?:nifty|sensex)(?:\d[^.]*)?\.csv|sample-\d{4}-\d\d-\d\d\.json", name):
        return False  # Raw contract/spot bars belong to data storage.
    return name.endswith(_EXTENSIONS) or bool(_PARQUET.fullmatch(name))


def _direct(path: Path, directory: bool) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return False
    return (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode)


def _paths(root, directory, depth, budget, notes=None):
    with os.scandir(directory) as stream:
        names = []
        for item in stream:
            budget[0] -= 1
            if budget[0] < 0:
                raise ValueError("Research discovery exceeds 50,000 entries. Review source roots.")
            if _safe_part(item.name):
                names.append(item.name)
    files, folders = [], []
    for name in sorted(names):
        path = directory / name
        if path.relative_to(root).as_posix() == ".agent-native/experiments/leaderboard-data":
            continue  # derived index, never source evidence
        if _direct(path, True):
            if name.lower() == "parquet" or (path / ".git").exists():
                continue
            folders.append(path)
            continue
        rel = path.relative_to(root).as_posix()
        if is_evidence_path(rel) and _direct(path, False):
            if name.lower() == "research-note.json":
                if notes is not None:
                    notes.append(rel)
                continue
            files.append(rel)
    # A stray CSV or documentation readme should not publish an unrelated folder.
    if any(_anchor(path) for path in files):
        if len(files) > 64:
            raise ValueError(f"More than 64 evidence files in {directory.name}")
        yield files
    for child in folders:
        if depth >= 7:
            raise ValueError(f"Research folders deeper than seven levels at {child.name}")
        yield from _paths(root, child, depth + 1, budget, notes)


def _anchor(path):
    name = posixpath.basename(path)
    return name.lower().endswith(".html") or _ANCHOR.search(name)


def _studies(root, notes=None):
    budget = [50000]
    if not _direct(root, True):
        raise ValueError("Research root must be a real directory")
    for prefix in _ROOT_PARTS:
        folder = root
        for part in prefix:
            folder /= part
            if not _direct(folder, True):
                break
        else:
            yield from _paths(root, folder, 0, budget, notes)


def inventory(root: Path):
    """Find reports and explicitly named conclusions, including note-only studies."""
    notes = []
    files = [p for group in _studies(root, notes) for p in group]
    preview = root / _ROOTS[0] / _SPECIAL
    if _direct(preview.parent, True) and _direct(preview, False):
        files.append(preview.relative_to(root).as_posix())
    return files, notes


def discover_files(root: Path):
    """Yield approved local evidence names relative to the project."""
    for paths in _studies(root):
        yield from paths


def _key(prefix, label):
    slug = re.sub(r"[^a-z0-9._/-]+", "-", label.lower()).strip("-")[:380]
    return f"{prefix}:{slug}:{hashlib.sha256(label.encode()).hexdigest()[:16]}"


def _links(paths):
    return [{"path": p, "label": posixpath.basename(p)[:120]} for p in dict.fromkeys(paths)]


def _text(value, limit=220):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    text = " ".join(str(value).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _script(path, ident):
    with path.open("rb") as stream:
        raw = stream.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError(f"Catalog exceeds 16 MiB in {path.name}")
    return _embedded_catalog(raw, ident)


def _embedded_catalog(raw, ident="catalog-data"):
    text = raw.decode("utf-8-sig")
    match = re.search(rf"""<script\s+[^>]*\bid=["']{ident}["'][^>]*>""", text, re.I)
    if not match:
        return None
    return json.loads(text[match.end() : text.index("</script>", match.end())])


def _preview(root, admitted):
    directory = root / ".agent-native" / "experiments"
    preview = directory / _SPECIAL
    if not all(_direct(p, True) for p in (directory.parent, directory)) or not _direct(
        preview, False
    ):
        return {}, []
    reports = _script(preview, "report-index") or []
    findings = _script(preview, "finding-index") or []
    reports = [
        (_text(name), _text(market), _text(topic), posixpath.normpath(f"{_ROOTS[0]}/{rel}"))
        for name, market, topic, rel in reports
    ]
    descriptions = {r[-1]: r[:3] for r in reports if r[-1] in admitted}
    records = []
    kinds = {"what-if": "what_if", "monte carlo": "monte_carlo", "backtest": "backtest"}
    if len(findings) > 1000:
        raise ValueError("Too many findings in the preview")
    ids = {f["id"] for f in findings}
    for f in findings:
        if type(f["report"]) is not int or not 0 <= f["report"] < len(reports):
            raise ValueError("The preview references an unknown report")
        title, market, topic, report = reports[f["report"]]
        directory = posixpath.dirname(report)
        links = [report]
        for _, rel in f.get("sources", []):
            if rel.lower().endswith("handoff.md"):
                continue
            links.append(posixpath.normpath(posixpath.join(directory, rel)))
        missing = [p for p in links if p not in admitted]
        records.append(
            {
                "key": _key("finding", f["id"]),
                "title": _text(f["question"]),
                "family": _text(f["family"], 160),
                "kind": kinds.get(f["kind"].lower(), "finding"),
                "status": _text(f["status"], 70) if not missing else "Source unavailable",
                "scope": _text(f["scope"], 3000),
                "summary": _text(f["answer"], 3000),
                "basis": _text(f["basis"], 3000),
                "revisit": _text(f["next"], 3000),
                "keywords": _text(
                    f"{market} {title} {topic} {directory} {f.get('keywords', '')}", 2000
                ),
                "table": [[_text(c) for c in row[:20]] for row in f.get("table", [])[:50]],
                "related": [_key("study", directory)]
                + [_key("finding", item) for item in f.get("related", [])[:63] if item in ids],
                "files": _links(p for p in links[:64] if p in admitted),
            }
        )
    return descriptions, records


def _lines(stream):
    total = 0
    while raw := stream.readline(256 * 1024):
        total += len(raw)
        if total > _LIMIT or len(raw) == 256 * 1024:
            raise ValueError("CSV exceeds the offline preview budget")
        yield raw.decode("utf-8-sig")


def _cell(value):
    # A reduced cell must not silently present a partially truncated financial value.
    return _text(value, 125)


def _series(name, fields, rows):
    """Preview original rows and index labels, preserving missing fields and units."""
    fields = list(fields)
    headings = [x for x in _HEADERS if x in fields]
    if "trial" in fields and "recommendation" in fields:
        headings = [
            "test",
            "trial",
            "net_pnl",
            "trades",
            "max_drawdown_pct",
            "drawdown_basis",
            "recommendation",
            "validation",
        ]
    elif "dd_pct95" in fields and "median" in fields:
        headings = [
            "label",
            "plan",
            "rule",
            "bps",
            "year",
            "horizon",
            "block",
            "period",
            "p05",
            "median",
            "p95",
            "loss_pct",
            "dd_pct95",
            "path",
        ]
    elif "mc_" in " ".join(fields) or "return_p50" in fields:
        headings = [
            "name",
            "key",
            "symbol",
            "book",
            "period",
            "block",
            "paths",
            "mc_paths",
            "return_p50",
            "mc_net_p50",
            "mc_ret50",
            "mc_dd_p95",
            "dd_p95",
            "mc_dd95",
            "mc_loss_pct",
            "loss_pct",
            "mc_loss",
        ]
    columns = [x for x in dict.fromkeys([*headings, *fields]) if x in fields][:11]
    identifiers = [
        x
        for x in fields
        if x in _HEADERS[:20]
        or x
        in {"settings", "path", "criterion", "cards", "method", "mode", "portfolio", "experiment"}
    ]
    terms, table = {}, [[_cell(x) for x in columns]]
    paths = set()
    count = size = 0
    for count, row in enumerate(rows, 1):
        if count > 250000:
            raise ValueError(f"Too many summary rows in {name}")
        if count < 25:
            table.append([_cell(row.get(x)) for x in columns])
        if row.get("path") and "dd_pct95" in fields:
            paths.add(row["path"])
        for x in identifiers:
            raw = row.get(x)
            if raw is None or raw == "":
                continue
            term = _text(raw, 8192)
            if term not in terms:
                size += len(json.dumps(term).encode()) + 2
                if size > 960000:
                    raise ValueError(f"Too many search terms in {name}")
                terms[term] = None
    note = f"{count:,} saved rows in {name}."
    if paths:
        note += f" {len(paths):,} distinct recorded path IDs in this group."
    if count > 24:
        note += " Preview shows the first 24 rows in source order."
    return {"summary": note, "table": table if count else [], "terms": list(terms)}


def _groups(root, path, admitted):
    """The original BTST catalog and daily scenario catalog share studies and sources."""
    is_master = path.endswith(".html")
    groups = defaultdict(list)
    if is_master:
        data = _script(root / path, "catalog-data")
        if data is None:
            raise ValueError(f"No embedded results in {path}")
        for row in data["rows"]:
            item = dict(zip(data["fields"], row, strict=True))
            groups[item["study"]].append(item)
    else:
        with (root / path).open("rb") as stream:
            reader = csv.DictReader(_lines(stream))
            if not {"study", "label", "path", "dd_pct95"}.issubset(reader.fieldnames or []):
                return
            for index, item in enumerate(reader, 1):
                if index > 25000 or len(item) > 100:
                    raise ValueError(f"Scenario catalog exceeds the import budget in {path}")
                groups[item["study"]].append(item)
    directory = posixpath.dirname(path)
    inputs = posixpath.join(directory, "inputs.json")
    metadata = _read_json(root / inputs) if not is_master and inputs in admitted else {}
    if not isinstance(metadata, dict):
        metadata = {}
    if len(groups) > 1000:
        raise ValueError(f"Too many study groups in {path}")
    for label, rows in sorted(groups.items()):
        sources = [path]
        if metadata:
            sources.append(inputs)
        for source in dict.fromkeys(item.get("source") for item in rows):
            if not isinstance(source, str):
                continue
            base = directory if is_master else posixpath.dirname(directory)
            rel = posixpath.normpath(posixpath.join(base, unquote(source)))
            if rel in admitted:
                sources.append(rel)
        parents = list(dict.fromkeys(_key("study", posixpath.dirname(p)) for p in sources))
        role = "Backtests" if is_master else "Daily Monte Carlo"
        record = _series(_text(label), rows[0], rows)
        if is_master:
            kind = "optimization" if any(r.get("trial") is not None for r in rows) else "backtest"
            if re.search(r"verification|pilot", label, re.I):
                kind = "validation"
            scope = " · ".join(
                dict.fromkeys(str(r["comparison_scope"]) for r in rows if r.get("comparison_scope"))
            )
            basis = "Catalog rows include benchmarks, repeated tests and controls. Check validation and drawdown definitions before comparing."
        else:
            kind = "monte_carlo"
            scope = (
                "Daily marked equity. Original path IDs identify shared histories across labels."
            )
            basis = "These are resampled scenarios. They overlap with historical studies and exclude intraday extremes."
            for field in ("seed", "draws"):
                if type(metadata.get(field)) is int:
                    scope += f" {field.title()} {metadata[field]}."
            if isinstance(metadata.get("method"), str):
                basis += f" {metadata['method']}"
        yield {
            **record,
            "key": _key("group", f"{path}/{label}"),
            "title": _text(f"{role} · {label}"),
            "family": _text(label, 160),
            "kind": kind,
            "status": "Saved",
            "scope": _text(scope, 3000),
            "basis": _text(basis, 3000),
            "keywords": _text(" ".join([label, *sources]), 2000),
            "related": parents[:64],
            "files": _links(sources[:64]),
        }


def _title(root, path):
    with (root / path).open("rb") as f:
        head = f.read(32768).decode("utf-8-sig", errors="replace")
    pattern = (
        r"<title(?:\s[^>]*)?>([^<]{1,500})</title>"
        if path.lower().endswith(".html")
        else r"^#\s+([^\r\n]{1,500})"
    )
    match = re.search(pattern, head, re.I | re.M)
    return _text(html.unescape(match[1])) if match else ""


def _role(text):
    if re.search(r"monte[-_ ]?carlo|simulations?\b|block_tests", text, re.I):
        return "monte_carlo"
    if re.search(
        r"what[-_ ]?if|scenarios?|withdraw|sizing|compound|stress|sensitivity|resize|recovery",
        text,
        re.I,
    ):
        return "what_if"
    if re.search(r"optim|optuna|trials?|(?<![a-z])search(?![a-z])|training|grid", text, re.I):
        return "optimization"
    if re.search(r"validat|verification|bootstrap|uncertainty", text, re.I):
        return "validation"
    if re.search(r"comparison|compare|\bvs\b|overlap", text, re.I):
        return "comparison"
    return "backtest"


def _grid(root, path, title, family):
    opener = gzip.open if path.lower().endswith(".gz") else open
    name = posixpath.basename(path)
    with opener(root / path, "rb") as stream:
        reader = csv.DictReader(_lines(stream))
        fields = reader.fieldnames
        if not fields:
            return None
        result = _series(name, fields, reader)
    label = re.sub(r"[-_]+", " ", name.split(".")[0])
    kind = _role(name)
    if any(f.startswith("mc_") for f in fields) or {"dd95", "p05", "median", "block"} <= set(
        fields
    ):
        kind = "monte_carlo"
    elif kind == "backtest":
        kind = _role(title)
    return {
        **result,
        "key": _key("series", path),
        "title": _text(f"{title} · {label}"),
        "family": family,
        "kind": kind,
        "status": "Saved" if result["table"] else "No saved rows",
        "scope": "Original column names and units. The linked file contains all rows and columns.",
        "keywords": path,
        "related": [_key("study", posixpath.dirname(path))],
        "files": _links([path]),
    }


def _read_json(path):
    with path.open("rb") as f:
        data = f.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024:
        raise ValueError(f"Study notes exceed 8 MiB in {path.name}")
    return json.loads(data)


def _notebook(root, path, family, admitted):
    """Import the structured study notebooks separately from order-capable controllers."""
    directory, name = posixpath.split(path)
    parent = _key("study", directory)
    data = _read_json(root / path)
    if name == "periods.json" and isinstance(data, dict):
        meta = data.get("meta", {})
        for field, label, kind in (
            ("mc", "Monte Carlo", "monte_carlo"),
            ("rows", "Period results", "backtest"),
            ("pairs", "Pair comparisons", "comparison"),
        ):
            rows = data.get(field)
            if not rows or not isinstance(rows, list) or not isinstance(rows[0], dict):
                continue
            basis = meta.get("definitions", {}).get("period" if field == "rows" else field, "")
            if field == "mc":
                basis += f" Seed {meta.get('mc_seed', 'unknown')} · {meta.get('generator', 'generator unknown')}."
            yield {
                **_series(name, rows[0], rows),
                "key": _key("periods", path + "/" + field),
                "title": _text(f"{family} · {label}"),
                "kind": kind,
                "family": family,
                "status": "Saved",
                "basis": _text(basis, 3000),
                "related": [parent],
                "files": _links([path]),
            }
        return
    if name == "archives.json" and isinstance(data, dict):
        data = data.get("panels", [])
    if not isinstance(data, list):
        return
    # Supplementary notes mix historical observations with deployment notes. Only
    # admit observations grounded in files independently approved by discovery.
    if name == "lessons.json":
        extra = root / directory / "recent" / "portfolio_notes.json"
        if _direct(extra.parent, True) and _direct(extra, False):
            data.extend(row for row in _read_json(extra) if row.get("source_file") in admitted)
    if len(data) > 1000:
        raise ValueError(f"Too many research notes in {name}")
    for row in data:
        if not isinstance(row, dict):
            continue
        label = row.get("title") or row.get("label")
        note = row.get("summary") or row.get("note") or row.get("description")
        if not label or not note:
            continue
        source = row.get("source") or row.get("source_file")
        links, parents = ([] if "source_file" in row else [path]), [parent]
        if source in admitted:
            links.append(source)
            parents.append(_key("study", posixpath.dirname(source)))
        stage = row.get("stage", "")
        role = _role(f"{label} {stage} {source}")
        yield {
            "key": _key("lesson", f"{path}/{row.get('id') or label}"),
            "title": _text(label),
            "family": family,
            "kind": role if role != "backtest" else "finding",
            "summary": _text(note, 3000),
            "scope": _text(stage),
            "status": "Saved",
            "keywords": _text(row.get("related", []), 2000),
            "files": _links(links),
            "related": list(dict.fromkeys(parents)),
        }


def discover(root: Path):
    """Yield deterministic records for local indexing. No runtime data or broker calls."""
    directories = list(_studies(root))
    admitted = {p for paths in directories for p in paths}
    descriptions, findings = _preview(root, admitted)
    yield from findings
    for paths in directories:
        directory = posixpath.dirname(paths[0])
        parent = _key("study", directory)
        paths.sort(
            key=lambda p: (p not in descriptions, not p.lower().endswith((".html", ".md")), p)
        )
        label = " · ".join(re.sub(r"[-_]+", " ", part) for part in directory.split("/")[-2:])
        if paths[0] in descriptions:
            title, market, topic = descriptions[paths[0]]
            family = _text(f"{market} · {topic}", 160)
        else:
            titles = [_title(root, p) for p in paths if p.lower().endswith((".md", ".html"))]
            title = next((t for t in titles if t), label)
            family = _text(label, 160)
        related = [f["key"] for f in findings if parent in f["related"]]
        table = [["Evidence", "Contents"]]
        counts = []
        for path in paths:
            name = posixpath.basename(path)
            if name in {"periods.json", "lessons.json", "archives.json"}:
                yield from _notebook(root, path, family, admitted)
            if name == "00-all-btst-tests.html" or name == "catalogue.csv":
                groups = 0
                for record in _groups(root, path, admitted):
                    groups += 1
                    related.append(record["key"])
                    if len(table) < 50:
                        table.append([record["family"], record["summary"]])
                    yield record
                if groups:
                    counts.append(f"{groups} catalog groups")
                    continue
            if _GRID.search(name) or (name == "paired.csv" and "monte" in directory.lower()):
                grid = _grid(root, path, title, family)
                if grid:
                    if len(table) < 50:
                        table.append([name, grid["summary"]])
                    related.append(grid["key"])
                    yield grid
        counts.append(f"{len(paths)} evidence files")
        yield {
            "key": parent,
            "title": _text(title),
            "kind": _role(f"{title} {family} {directory}"),
            "family": family,
            "status": "Saved",
            "summary": " · ".join(counts),
            "scope": "Saved research folder. Check each source for its own assumptions, dates and validation.",
            "keywords": _text(
                f"{directory} {label} " + " ".join(posixpath.basename(p) for p in paths), 2000
            ),
            "table": table if len(table) > 1 else [],
            "related": related[:64],
            "files": _links(paths),
        }
