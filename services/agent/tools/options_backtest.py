"""Review saved OpenScript options runs and request controlled historical replays."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from services import options_backtest_jobs as jobs
from services.agent.prompts import wrap_tool_result
from services.agent.tools.base import (
    SERVICE_BUSY_MESSAGE,
    OpenAlgoToolkit,
    _HubTimeout,
    call_service,
)

if TYPE_CHECKING:
    from services.agent.tools import ToolContext


class OptionsBacktestToolkit(OpenAlgoToolkit):
    def __init__(self, context: ToolContext) -> None:
        super().__init__(
            context,
            name="options_backtest",
            tools=[self.read_options_backtest, self.compare_options_backtest],
            requires_confirmation_tools=["compare_options_backtest"],
        )

    def _call(self, label, run_id, method, *args):
        owner = self.context.user_id
        if not owner or not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
            return {"error": "A signed-in account and a saved options run ID are required."}
        try:
            return call_service(method, owner, run_id, *args)
        except ValueError as exc:
            return {"error": str(exc)}
        except _HubTimeout:
            return {"error": SERVICE_BUSY_MESSAGE.format(label=label)}

    def _evidence(self, label, result):
        return wrap_tool_result(label, self.to_json(result))

    def read_options_backtest(self, run_id: str) -> str:
        """Read the status or saved evidence for a historical options run ID.

        Compare net P&L, coverage, costs, funding, drawdown and sample size. Treat a
        result as historical evidence on the saved data. Report data gaps separately.
        """
        label = "read_options_backtest"
        row = self._call(label, run_id, jobs.get_run)
        if "error" in row:
            return self._evidence(label, row)
        result = row.get("result") or {}
        evidence = {
            key: row.get(key)
            for key in ("id", "status", "message", "summary", "settings", "data_digest")
        }
        for key in ("engine", "coverage", "assumptions", "gaps", "selections"):
            value = result.get(key)
            evidence[key] = value[:12] if isinstance(value, list) else value
        return self._evidence(label, evidence)

    def compare_options_backtest(
        self, run_id: str, name: str, changes: dict, rationale: str
    ) -> str:
        """Ask the user to approve one useful historical replay of a completed run.

        Read the baseline first. Explain the hypothesis. Keep the exact script,
        historical data and execution model fixed. Change supported strategy inputs,
        selector premiums, lots or capital. Re-read the returned run ID to see its
        outcome. Any improvement on this dataset requires separate held-out evidence.
        """
        label = "compare_options_backtest"
        allowed = {"premium_min", "premium_target", "premium_max", "lots", "capital", "inputs"}
        if not isinstance(changes, dict) or not changes or set(changes) - allowed:
            return self._evidence(
                label, {"error": "Provide a supported strategy or funding change."}
            )
        if not isinstance(rationale, str) or not 1 <= len(rationale.strip()) <= 500:
            return self._evidence(
                label,
                {"error": "Explain the reason for this comparison in 500 characters or fewer."},
            )
        row = self._call(label, run_id, jobs.compare_run, name, changes)
        return self._evidence(
            label, {**row, "baseline_run_id": run_id, "rationale": rationale.strip()}
        )
