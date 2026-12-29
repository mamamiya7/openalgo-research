"""Only synthetic saved evidence, with no access to broker state or application databases."""

import csv
import gzip
import json
import sqlite3
from contextlib import closing

import pytest

from research.leaderboard import BUILTINS
from research.leaderboard_local import _csv
from services.research_archive_files import INDEX_DIR, LOCAL, _content
from tools import strategy_metric_gaps as gaps


def _snapshot(root, generation=3):
    main = {
        "id": "n1018-common",
        "generated": 3,
        "file": "1",
        "count": 3,
        "label": "Example",
        "description": "Same capital",
    }
    control = dict(main, id="signals", count=1, label="Spot signals")
    source = {"id": "local_demo", "count": 4, "source": "local", "title": "Study", "reason": ""}
    manifest = {
        "version": 1,
        "generated": 5,
        "variants": 4,
        "methods": BUILTINS,
        "total": 2,
        "covered": 1,
        "cohorts": [main, control],
        "coverage": [
            source,
            dict(source, id="local_other", count=0, title="=text", reason="Research lesson"),
        ],
    }
    row = {
        "source": "local_demo",
        "file": "example.csv",
        "line": 1,
        "id": "A",
        "name": "+Example",
        "net": 50,
        "trades": 30,
        "dd": 5,
        "win": 50,
        "profit_dd": 10,
        "sharpe": -0.3,
        "mc": 0,
    }
    payload = {
        "version": 1,
        "generated": generation,
        "groups": {
            main["id"]: [
                row,
                dict(row, id="B", net=1000, trades=29),
                dict(row, id="C", net=0, pf=1.2, ret=0),
            ],
            control["id"]: [dict(row, file="spot-results.parquet", net=None)],
        },
    }
    refs = []
    for name, obj in (("board", manifest), ("part", payload)):
        path = f".agent-native/experiments/leaderboard-data/{name}.json"
        (root / path).parent.mkdir(exist_ok=True, parents=True)
        (root / path).write_text(json.dumps(obj), encoding="utf-8")
        refs.append({"path": path, **_content(root, path)[0]})
    db_path = root / INDEX_DIR / "research.db"
    db_path.parent.mkdir()
    with closing(sqlite3.connect(db_path)) as db, db:
        db.execute("CREATE TABLE research_archive_entries (id,owner,source,key,current,detail)")
        db.execute(
            "INSERT INTO research_archive_entries VALUES (?,?,?,?,?,?)",
            (
                "strategy_leaderboard_v1",
                LOCAL,
                "local",
                "derived:leaderboard:v1",
                0,
                json.dumps({"files": refs}),
            ),
        )
    return root / refs[1]["path"]


def test_snapshot_is_read_only_and_distinguishes_absence_from_zero(tmp_path):
    _snapshot(tmp_path)
    index = tmp_path / INDEX_DIR / "research.db"
    before = index.read_bytes()
    result = gaps.export(tmp_path)
    assert index.read_bytes() == before
    assert result["coverage"]["net"] == 3
    assert result["coverage"]["mc"] == 4
    assert result["coverage"]["complete"] == 1
    assert result["scope_hints"]["signal"] == 1
    assert result["candidates"] == 1
    folder = tmp_path / ".agent-native/metric-gaps"
    with gzip.open(folder / gaps.DETAIL, "rt", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        assert len(rows) == 4
        assert "mc" not in rows[0]["missing_fields"].split()
        assert "net" in rows[-1]["missing_fields"].split()
    with (folder / gaps.PICKS).open(encoding="utf-8-sig") as stream:
        [pick] = csv.DictReader(stream)
        assert pick["candidate_key"] == "A" and pick["candidate_name"] == "'+Example"
        assert pick["missing_core"] == "ret pf"
    with (folder / gaps.SOURCES).open(encoding="utf-8-sig") as stream:
        [excluded] = csv.DictReader(stream)
        assert excluded["exclusion_reason"] == "Research lesson"
    for path in folder.iterdir():
        assert not list(_csv(path.read_bytes(), path.name))
    with pytest.raises(FileExistsError):
        gaps.export(tmp_path)


@pytest.mark.parametrize("tamper", [True, False])
def test_mixed_or_changed_files_leave_no_partial_export(tmp_path, tamper):
    path = _snapshot(tmp_path, generation=4)
    if tamper:
        path.write_bytes(b"{}")
    with pytest.raises(LookupError if tamper else ValueError):
        gaps.export(tmp_path)
    assert not (tmp_path / ".agent-native/metric-gaps").exists()
    assert not list((tmp_path / ".agent-native").glob(".gaps-*"))


def test_no_attribution_shortcut():
    group = {"id": "local_demo", "label": "DTE"}
    row = {"file": "source/all-setups-by-dte.csv"}
    assert gaps.classify(group, row) == "attribution"
    assert not list(gaps.candidates(group, [row], {}))
