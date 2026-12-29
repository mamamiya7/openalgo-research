"""Synthetic UI series and sensitivity data. No user inputs or services."""

from datetime import date, timedelta

from research import leaderboard_local as local
from research.leaderboard_validation import chart_series


def test_curve_preserves_trough_and_starting_capital():
    days = [
        ((date(2022, 1, 1) + timedelta(days=n)).isoformat(), 50 if n == 501 else 100, n == 501)
        for n in range(1200)
    ]
    chart = chart_series(125, days)
    assert chart["sessions"] == 1200 and len(chart["points"]) <= 240
    assert (days[501][0], 50, -60, 1) in chart["points"]
    assert chart["points"][0][2] == -20
    assert chart["points"][-1][0] == days[-1][0]


def test_stress_is_separate_and_cannot_join_by_variant_id_alone(monkeypatch):
    base = [{"id": "1", "name": "A", "dd": 8}, {"id": "2", "name": "B"}]
    def scenarios(project, inputs, period):
        if period == "later":
            yield {"rows": [{"id": "1", "name": "A", "dd": 21}, {"id": "2", "name": "C", "dd": 2}]}
    monkeypatch.setattr(local, "_main_group", scenarios)
    assert local._risk_reviews(None, {}, base) == {"1": {"scenarios": {"later": {"dd": 21}}}}
    assert base[0]["dd"] == 8
