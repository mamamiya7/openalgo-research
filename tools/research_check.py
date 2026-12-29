"""Read-only distribution checks; never import the app, engines or broker clients.

Run after a locked installation, before startup. --source-only checks a source
bundle without installed dependencies. These are structural compatibility checks;
numerical, data and lifecycle regression tests still gate each supported update.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tomllib
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_RESEARCH_FILES = {
    "tools/verified_rank.py",
    "tools/strategy_metric_gaps.py",
    "tools/strategy_leaderboard.py",
    "tools/research_archive_runtime.py",
    "tools/research_archive.py",
    "tools/graphify_software_parse.py",
    "tools/graphify_software.py",
    "tools/archive_lineage.py",
    "services/research_archive_portfolio.py",
    "services/research_archive_files.py",
    "services/research_archive.py",
    "research/leaderboard_validation.py",
    "research/leaderboard_parity.py",
    "research/leaderboard_native.py",
    "research/leaderboard_local.py",
    "research/leaderboard_history.py",
    "research/leaderboard.py",
    "research/graph_view.html",
    "research/graph_lineage.py",
    "research/graph_collections.py",
    "research/archive_import.py",
    "research/archive_graph.py",
    "frontend/src/pages/StrategyLeaderboard.tsx",
    "frontend/src/pages/ResearchArchive.tsx",
    "frontend/src/lib/researchReview.ts",
    "frontend/src/hooks/useResearchRecents.ts",
    "frontend/src/components/research/ReviewComparison.tsx",
    "frontend/src/components/research/ArchiveSelection.tsx",
    "services/research_visual_patterns.py",
    "services/research_visual_workspace.py",
    "tools/research_visual_worker.py",
    "frontend/src/api/visualResearch.ts",
    "frontend/src/pages/VisualPatterns.tsx",
    "services/research_frontier.py",
    "services/research_stop_review.py",
    "services/research_failure_diagnosis.py",
    "services/research_learning_feedback.py",
    "research/economic_repetition.py",
    "services/research_configuration_context.py",
    ".sample.env",
    "START_HERE.html",
    "Setup.cmd",
    "Start.cmd",
    "frontend/src/components/auth/BrokerCredentialsSetup.tsx",
    "setup-research.sh",
    "start-research.sh",
    "tools/research_desktop.py",
    "tools/research_desktop_web.py",
    "tools/research_install_smoke.py",
    "tools/research_setup.ps1",
    "tools/research_setup.py",
    "tools/research_study_worker.py",
    "research/study_diagnostics.py",
    "research/automatic_comparison.py",
    "research/automatic_design.py",
    "research/capital_planning.py",
    "research/prepared_calculation.py",
    "research/owned_entry_features.py",
    "research/gate_input_binding.py",
    "research/causal_gate_components.py",
    "research/prepared_stock_catalogue.py",
    "research/prepared_daily_signals.py",
    "research/native_report_ownership.py",
    "research/connectors/vectorbt_compiled.py",
    "research/recommendation_seeds.py",
    "research/search_calibration.py",
    "research/native_calibration.py",
    "research/portfolio_allocation.py",
    "research/procedure_seed_calibration.py",
    "tools/research_calibration.py",
    "research/failures.py",
    "services/research_recovery.py",
    "research/supervisor_accounts.py",
    "services/research_supervisor.py",
    "services/research_validation_scorecard.py",
    "services/research_notifications.py",
    "tools/research_native_ready.py",
    "services/research_supervisor_program.py",
    "services/research_automation.py",
    "services/research_journey.py",
    "services/research_playbook.py",
    "services/research_memory.py",
    "services/research_experiments.py",
    "services/agent/research_decision.py",
    "services/agent/research_provider.py",
    "services/agent/tools/research.py",
    "services/research_attempt_budget.py",
    "services/research_worker_sessions.py",
    "services/research_windows_inventory.py",
    "frontend/src/components/research/SaveTestedSetup.tsx",
    "frontend/src/components/research/PrepareTestedReport.tsx",
    "research/distribution.json",
    "research/connectors/registry.py",
    "research/connectors/openalgo_portfolio.py",
    "research/connectors/openalgo_runtime.py",
    "tools/openalgo_backtest_worker.py",
    "tools/install_openalgo_backtest.py",
    "research/connectors/vectorbt_adapter.py",
    "research/connectors/optuna_adapter.py",
    "research/portfolio.py",
    "research/canonical_json.py",
    "research/checkpoint_bytes.py",
    "research/market_suitability.py",
    "research/analytics.py",
    "research/native_stats_cache.py",
    "research/report_contract.py",
    "research/evaluation_basis.py",
    "research/comparison.py",
    "frontend/src/components/research/PortfolioContinuousReport.tsx",
    "frontend/src/components/research/portfolioReportMetrics.ts",
    "frontend/src/components/research/ReportDrawdowns.tsx",
    "frontend/src/components/research/ReportInvestigation.tsx",
    "frontend/src/components/research/reportInvestigationEvidence.ts",
    "frontend/src/components/research/reportChartPresentation.ts",
    "frontend/src/components/research/ReportCustomize.tsx",
    "frontend/src/components/research/useReportPreferences.ts",
    "frontend/src/api/reportPreferences.ts",
    "frontend/src/api/researchCandidates.ts",
    "frontend/src/api/researchStudyActivity.ts",
    "frontend/src/api/researchPartialStudy.ts",
    "frontend/src/api/researchShortlist.ts",
    "frontend/src/api/researchComparisons.ts",
    "frontend/src/api/researchDecisions.ts",
    "frontend/src/api/researchTradeChart.ts",
    "frontend/src/components/research/SavedTradeChart.tsx",
    "frontend/src/components/research/SavedTradeChartDialog.tsx",
    "frontend/src/components/research/savedTradeChartFeed.ts",
    "frontend/src/components/research/savedTradeIndicators.ts",
    "frontend/src/components/research/ResearchShortlist.tsx",
    "frontend/src/components/research/ResearchComparisons.tsx",
    "frontend/src/components/research/ResearchDecisions.tsx",
    "frontend/src/components/research/CandidateDecision.tsx",
    "frontend/src/components/research/DecisionEvidence.tsx",
    "frontend/src/components/research/ShortlistCompare.tsx",
    "frontend/src/components/research/ReportCurrency.tsx",
    "frontend/src/components/research/SaveToShortlist.tsx",
    "frontend/src/components/research/StudyActivity.tsx",
    "frontend/src/components/research/PartialStudy.tsx",
    "frontend/src/components/research/PortfolioStudyWorkspace.tsx",
    "frontend/src/components/research/studyPresentation.ts",
    "frontend/src/components/research/studyTrialView.ts",
    "frontend/src/components/research/useStudyWorkspaceView.ts",
    "services/research_candidates.py",
    "services/research_study_activity.py",
    "services/research_live_progress.py",
    "services/research_partial_study.py",
    "services/research_shortlist.py",
    "services/research_comparisons.py",
    "services/research_decisions.py",
    "services/research_trade_chart.py",
    "services/research_baselines.py",
    "services/research_study_continuation.py",
    "services/research_chosen_setups.py",
    "services/research_decision_targets.py",
    "services/research_result_identity.py",
    "services/research_setup_reuse.py",
    "services/research_validation.py",
    "research/study_analysis.py",
    "research/portfolio_coverage.py",
    "research/portfolio_validation.py",
    "research/connectors/vectorbt_portfolio.py",
    "research/connectors/optuna_portfolio.py",
    "research/automatic_protocol.py",
    "research/automatic_walk_forward.py",
    "research/hands_off_plan.py",
    "research/hands_off_runtime.py",
    "research/hands_off_feedback.py",
    "research/planning_recovery.py",
    "research/unique_proposals.py",
    "research/user_flow.py",
    "services/agent/research_planning.py",
    "services/research_hands_off.py",
    "research/execution_policy.py",
    "research/execution_activity.py",
    "research/recommendation_evidence.py",
    "research/recommendation_plan.py",
    "research/recommendation_sensitivity.py",
    "research/volume_admission.py",
    "research/volume_provenance.py",
    "research/portfolio_execution_features.py",
    "research/portfolio_constraint_evidence.py",
    "services/research_volume_provenance.py",
    "services/research_portfolio_features.py",
    "research/research_tradeoffs.py",
    "services/research_tradeoffs.py",
    "frontend/src/api/researchTradeoffs.ts",
    "frontend/src/components/research/ResearchTradeoffs.tsx",
    "research/execution_features.py",
    "research/execution_search.py",
    "research/walk_forward_protocol.py",
    "research/research_mandate.py",
    "research/development_evidence.py",
    "services/research_development_evidence.py",
    "research/method_registry.py",
    "research/expanded_stock_market.py",
    "research/method_coverage.py",
    "services/research_method_coverage.py",
    "frontend/src/api/researchMethodCoverage.ts",
    "frontend/src/components/research/MethodCoverage.tsx",
    "research/automatic_trailing.py",
    "research/automatic_timing.py",
    "research/timing_admission.py",
    "research/timing_search.py",
    "services/research_timing_prices.py",
    "research/joint_stock_market.py",
    "research/stock_market_context.py",
    "services/research_stock_market_context.py",
    "frontend/src/components/chart/mountChartDataWindow.ts",
    "frontend/src/components/research/SavedTradeValues.tsx",
    "frontend/src/components/research/researchRecipeLabels.ts",
    "research/automatic_research.py",
    "research/automatic_conditions.py",
    "research/entry_conditions.py",
    "services/research_entry_conditions.py",
    "services/research_automatic_periods.py",
    "frontend/src/components/research/ChosenEntryConditions.tsx",
    "research/benchmark.py",
    "research/market_series.py",
    "research/regimes.py",
    "research/market_conditions.py",
    "research/condition_replay.py",
    "research/connectors/nautilus_portfolio.py",
    "research/connectors/nautilus_runtime.py",
    "research/runtimes/nautilus/pyproject.toml",
    "research/runtimes/nautilus/uv.lock",
    "blueprints/scanner_research.py",
    "database/research_db.py",
    "database/research_calendar.py",
    "research/calendar_coverage.py",
    "services/research_acquisition.py",
    "services/research_activity.py",
    "services/research_checkpoint.py",
    "services/research_historify.py",
    "services/research_intraday.py",
    "services/research_library.py",
    "services/research_chartink.py",
    "services/research_native_calendar.py",
    "services/research_native_prices.py",
    "services/research_result_presentation.py",
    "services/research_analysis.py",
    "services/research_benchmarks.py",
    "services/research_market_series.py",
    "services/research_regimes.py",
    "services/research_condition_replay.py",
    "services/research_preferences.py",
    "services/research_sources.py",
    "services/research_storage.py",
    "services/research_portfolio.py",
    "services/research_preparation.py",
    "services/research_instruments.py",
    "services/research_mcp.py",
    "tools/research_engine_worker.py",
    "tools/research_install_nautilus.py",
    "services/scanner_research_service.py",
    "services/scanner_research_worker.py",
    "upgrade/migrate_scanner_research.py",
    "upgrade/migrate_qty_freeze_nov_2026.py",
    "upgrade/migrate_muhurat_2026.py",
    "upgrade/migrate_broker_keys.py",
    "upgrade/migrate_alert_channels.py",
    "upgrade/migrate_password_reset_grants.py",
    "upgrade/migrate_research_nse_calendar.py",
    "tools/research_runtime.py",
    "tools/research_check.py",
}


def distribution(root=ROOT):
    with (Path(root) / "research/distribution.json").open(encoding="utf-8") as handle:
        release = json.load(handle)
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-zA-Z0-9.]+)?", release["version"]):
        raise ValueError("Invalid research release version")
    return release


def source_path(root, name):
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("Compatibility source escapes the installation")
    return path


def syntax(root, name):
    return ast.parse(source_path(root, name).read_text(encoding="utf-8-sig"))


def constant(tree, name):
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise ValueError(f"Missing connector constant: {name}")


def accepts_keywords(tree, function, supplied):
    """Reject a removed keyword or an added required argument without executing code."""
    node = next(
        (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == function),
        None,
    )
    if node is None or node.args.posonlyargs:
        return False
    args = node.args
    accepted = {arg.arg for arg in [*args.args, *args.kwonlyargs]}
    required = {arg.arg for arg in args.args[: len(args.args) - len(args.defaults)]}
    required.update(
        arg.arg
        for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True)
        if default is None
    )
    return required <= set(supplied) and (args.kwarg is not None or set(supplied) <= accepted)


def check(root=ROOT, *, source_only=False, installed_version=metadata.version, python=None):
    root = Path(root)
    checks = []

    def record(name, okay, detail):
        checks.append({"name": name, "ok": bool(okay), "detail": detail})

    try:
        release = distribution(root)
        if release["format"] != "openalgo-research-distribution-v1":
            raise ValueError("Unsupported distribution format")
        with (root / "pyproject.toml").open("rb") as handle:
            project = tomllib.load(handle)["project"]
        record(
            "OpenAlgo",
            project["version"] == release["openalgo_version"],
            f"Expected {release['openalgo_version']}; found {project['version']}",
        )
        current_python = python or f"{sys.version_info.major}.{sys.version_info.minor}"
        record(
            "Python",
            current_python == release["python"],
            f"Expected {release['python']}; found {current_python}",
        )
        for name in sorted(REQUIRED_RESEARCH_FILES):
            record(name, source_path(root, name).is_file(), "Required research module")
        registry = syntax(root, "research/connectors/registry.py")
        record(
            "Connector contract",
            constant(registry, "CONTRACT_VERSION") == release["connector_contract"],
            release["connector_contract"],
        )
        record(
            "Portfolio contract",
            constant(syntax(root, "research/portfolio.py"), "VERSION")
            == release["portfolio_contract"],
            release["portfolio_contract"],
        )
        for name, expected in release["portfolio_adapters"].items():
            adapter = constant(
                syntax(root, f"research/connectors/{name}_portfolio.py"), "ADAPTER_VERSION"
            )
            record(f"{name} portfolio adapter", adapter == expected, adapter)
        side = release["side_runtime"]
        with source_path(root, side["path"] + "/pyproject.toml").open("rb") as handle:
            side_project = tomllib.load(handle)["project"]
        with source_path(root, side["path"] + "/uv.lock").open("rb") as handle:
            side_lock = tomllib.load(handle)
        record("Nautilus Python", side_project["requires-python"] == side["python"], side["python"])
        locked_packages = {
            (package["name"], package.get("version")) for package in side_lock["package"]
        }
        for name, expected in side["packages"].items():
            record(
                f"{name} side runtime pin",
                f"{name}=={expected}" in side_project["dependencies"]
                and (name, expected) in locked_packages,
                f"Expected locked {name}=={expected}",
            )
        record(
            "Nautilus engine contract",
            constant(syntax(root, "research/connectors/nautilus_portfolio.py"), "TESTED_VERSION")
            == side["packages"]["nautilus-trader"],
            side["packages"]["nautilus-trader"],
        )
        pins = constant(registry, "TESTED_PACKAGES")
        requirements = set(project["dependencies"] + project["optional-dependencies"]["research"])
        for name, expected in release["packages"].items():
            record(
                f"{name} dependency pin",
                f"{name}=={expected}" in requirements,
                f"Expected {name}=={expected}",
            )
            if name in release["adapters"]:
                record(f"{name} registry pin", pins.get(name) == expected, expected)
                adapter = constant(
                    syntax(root, f"research/connectors/{name}_adapter.py"), "ADAPTER_VERSION"
                )
                record(f"{name} adapter", adapter == release["adapters"][name], adapter)
            if not source_only:
                try:
                    actual = installed_version(name)
                except metadata.PackageNotFoundError:
                    actual = "missing"
                record(
                    f"{name} installed",
                    actual == expected,
                    f"Expected {expected}; found {actual}. Install with uv sync --frozen --extra research.",
                )
        for name, calls in release["host_calls"].items():
            tree = syntax(root, name)
            for function, keywords in calls.items():
                record(
                    f"{name}:{function}",
                    accepts_keywords(tree, function, keywords),
                    "Native host call contract",
                )
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        record("Distribution metadata", False, f"{type(exc).__name__}: {exc}")
        release = {}
    return {
        "ok": all(item["ok"] for item in checks),
        "distribution": release.get("name"),
        "version": release.get("version"),
        "scope": "source" if source_only else "source-and-installed-packages",
        "checks": checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = check(args.root, source_only=args.source_only)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(
            f"OpenAlgo Research {result['version'] or 'unknown'}: {'compatible' if result['ok'] else 'needs attention'}"
        )
        for item in result["checks"]:
            if not item["ok"]:
                print(f"- {item['name']}: {item['detail']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
