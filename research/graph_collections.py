"""One primary collection per node, without changing Graphify community IDs or source data."""

import re
from collections import defaultdict

INDEX = "openalgo_collections"
STRATEGIES = "Strategies"
RESEARCH = "Research & Backtests"
RISK = "Risk & Validation"
PERFORMANCE = "Performance"
SOFTWARE = "Software & Architecture"
DECISIONS = "Decisions & Learnings"
NAMES = (STRATEGIES, RESEARCH, RISK, PERFORMANCE, SOFTWARE, DECISIONS)

_KINDS = {
    "strategy": STRATEGIES,
    "strategy_definition": STRATEGIES,
    "backtest": RESEARCH,
    "optimization": RESEARCH,
    "what_if": RESEARCH,
    "monte_carlo": RISK,
    "validation": RISK,
    "risk": RISK,
    "performance": PERFORMANCE,
    "ranking": PERFORMANCE,
    "finding": DECISIONS,
    "decision": DECISIONS,
    "lesson": DECISIONS,
}
_DIAGNOSTICS = frozenset(
    "dd mc p05 dd95 loss day_dd oos_return_pct validation_return_pct later_return_pct "
    "recovery_sessions correlation abs_correlation".split()
)
_RISK = re.compile(
    r"\b(monte carlo|risk|validation|holdouts?|stress test|stress costs|out of sample|oos|"
    r"correlations?|recovery|recoveries|drawdowns?|underwater|robustness|ruin|mc score)\b"
)
_PERFORMANCE = re.compile(
    r"\b(leaderboard|rankings?|win rate|net profit|cagr|sharpe|performance|sortino|profit factor)\b"
)
_LESSON = re.compile(
    r"\b(lessons?|learnings?|findings?|postmortem|retrospective|rejected|decision log)\b"
)
_RULE = re.compile(
    r"\b(strategies|strategy|entry rules?|exit rules?|sizing rules?|signal rules?|trade setup)\b"
)
_SOFTWARE = re.compile(
    r"\b(architecture|software|implementation|deployment|integration|infrastructure|api|schema)\b"
)
_CODE = (
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".css",
    ".sql",
    ".ps1",
    ".sh",
    ".rs",
    ".go",
    ".vue",
)
# Historical collections predate typed archive records. Only use these group hints
# for curated material, never to reclassify the implementation of a financial metric.
_GROUPS = {
    STRATEGIES: {
        "NIFTY BTST and Daily HM",
        "N1018 strategies and sizing",
        "N1018 paper observers",
        "N1018 indicators and BTST",
        "N1018 · Portfolio controllers",
        "N1018 · Pyramiding methods",
        "N1018 · Exit comparisons",
    },
    PERFORMANCE: {
        "N1018 portfolio results",
        "N1018 · Period comparisons",
        "N1018 · Portfolio evidence",
    },
    RISK: {
        "N1018 Monte Carlo",
        "N1018 · Risk controls and stops",
        "N1018 · Position sizing and losses",
        "N1018 · Monte Carlo and execution checks",
    },
    RESEARCH: {"N1018 historical screens", "10:18 hypotheses", "N1018 spot and option paths"},
    SOFTWARE: {
        "Source documents",
        "Operations",
        "Software architecture",
        "Desktop source",
        "Development source",
        "Architecture documents",
    },
    DECISIONS: {"NIFTY research journey"},
}
_GROUP_INDEX = {name: collection for collection, groups in _GROUPS.items() for name in groups}
_TOPICS = {
    RESEARCH: "oa_work:studies oa_archive_root",
    STRATEGIES: "oa_btst oa_ihs oa_w oa_modes oa_kronos hm_core hm_paper hm_pine",
    SOFTWARE: "oa_ui oa_regression hm_cache hm_cold hm_start hm_lease oa_work:research-mcp "
    "oa_work:chartink-activity oa_work:review-browser oa_work:review-verification",
    PERFORMANCE: "hm_result oa_work:compare-review oa_work:metric-parity oa_work:evidence-row",
    RISK: "oa_evidence hm_risk hm_fees hm_step oa_work:evidence-stage oa_work:session-evidence "
    "oa_work:holdout-evidence oa_work:correlation-pairs oa_work:recovery-sessions",
    DECISIONS: "oa_work:quant-review oa_work:win-rate-audit oa_work:net-risk-audit oa_work:diagnostic-audit",
}
_TOPIC_INDEX = {key: collection for collection, keys in _TOPICS.items() for key in keys.split()}


def _classify(node):
    key = node["id"]
    manual = node.get("openalgo_collection")
    if manual in NAMES:
        return manual
    archive = node.get("archive") or {}
    kind = str(archive.get("kind") or node.get("kind") or "").lower()
    group = node.get("community_name") or ""
    path = (node.get("source_file") or "").replace("\\", "/").casefold()
    text = re.sub(r"[_./-]+", " ", (archive.get("title") or node.get("label") or "").casefold())

    if key.startswith("oa_lb:"):
        if key.startswith("oa_lb:method:") and key.split(":")[-1] in _DIAGNOSTICS:
            return RISK
        return PERFORMANCE
    if kind in _KINDS:
        return _KINDS[kind]
    if key in _TOPIC_INDEX:
        return _TOPIC_INDEX[key]
    if (
        group == "N1018 strategies and sizing"
        and node.get("_origin") == "semantic"
        and node.get("members")
        and node.get("sizing")
    ):
        return STRATEGIES
    if key.startswith("oa_work:rank-"):
        return PERFORMANCE
    if key.startswith("nifty_journey:") or node.get("_nifty_journey"):
        return DECISIONS
    if key.startswith("oa_work:") and group == "Workflow":
        return RESEARCH
    if not archive:
        if path.endswith(("strategy-metrics.csv", "strategy-metrics.csv.gz")):
            return PERFORMANCE
        if path.endswith(("strategy-validation.csv", "strategy-sessions.csv.gz")):
            return RISK
        if path.endswith(".pine") or re.match(r"^(?:@desktop/)?strategies/scripts/.*\.py$", path):
            return STRATEGIES
        if path.endswith(".md") and (
            "/adr/" in path
            or "/decisions/" in path
            or _LESSON.search(text)
            or re.search(r"\b(?:adr \d+|architecture decision|design decision)\b", text)
        ):
            return DECISIONS
        if node.get("_origin") == "ast" or node.get("_software_projection") or path.endswith(_CODE):
            if not (path.startswith(".agent-native/experiments/") and path.endswith(".md")):
                return SOFTWARE
        if group.startswith("N1018 calendars"):
            return RISK if group.endswith(("Later reset", "Higher costs")) else PERFORMANCE
        if group in _GROUP_INDEX:
            return _GROUP_INDEX[group]
    if _RISK.search(text):
        return RISK
    if _PERFORMANCE.search(text):
        return PERFORMANCE
    if _LESSON.search(text):
        return DECISIONS
    if archive or kind in {"study", "comparison"} or group == "Study evidence":
        return RESEARCH
    if _SOFTWARE.search(text):
        return SOFTWARE
    if _RULE.search(text) or group in ("Strategies", "Strategy definitions"):
        return STRATEGIES
    return RESEARCH


def build(nodes, links):
    """Keep study descriptions and unambiguous supporting files with their source study."""
    by_id = {n["id"]: n for n in nodes}
    choices = {key: _classify(n) for key, n in by_id.items()}
    sources = defaultdict(set)
    for edge in links:
        src, dst = edge["source"], edge["target"]
        if (
            edge.get("relation") == "documented_by"
            and dst.startswith("oa_work:study:")
            and src.startswith("oa_archive:")
            and by_id[dst].get("openalgo_collection") not in NAMES
        ):
            choices[dst] = choices[src]
        if edge.get("relation") in {"study_file", "shared_evidence_file", "cites_evidence"}:
            sources[dst].add(src)
    for key, parents in sources.items():
        n = by_id[key]
        if n.get("openalgo_collection") in NAMES or choices[key] != RESEARCH:
            continue
        if n.get("community_name") == "Study evidence" or key.startswith("oa_archive_file:"):
            inherited = {choices[parent] for parent in parents}
            if len(inherited) == 1:
                choices[key] = inherited.pop()
    index = {name: [] for name in NAMES}
    for key, name in choices.items():
        index[name].append(key)
    return index


def memberships(index):
    return {key: name for name in NAMES for key in index.get(name, ())}
