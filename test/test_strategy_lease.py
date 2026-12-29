"""Synthetic process and account fixtures only. No OpenAlgo server required."""

import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from unittest.mock import Mock

import psutil
import pytest

from services.fyers_strategy_recovery import BOOKS, _verify_books, orderly_exit, settled
from utils.strategy_lease import ExecutionLease, LeaseBlocked
from utils.strategy_stop import request_strategy_stop


def lease(tmp_path, key="context", strategy="cam"):
    return ExecutionLease(tmp_path / "execution.lock", tmp_path / "execution.json", key, strategy)


def flat():
    return {"records": [], "clocks": {}, "cash_paise": 9000000, "halt": None}


def crash(tmp_path, routed=False):
    child = """
import os, sys
from pathlib import Path
from utils.strategy_lease import ExecutionLease
folder = Path(sys.argv[1])
lock = ExecutionLease(folder/'execution.lock', folder/'execution.json', 'context', 'cam')
lock.acquire(None, None)
if sys.argv[2] == 'True':
    lock.before_routing()
os._exit(31)
"""
    with (tmp_path / "child.log").open("wb") as log:
        result = subprocess.run(
            [sys.executable, "-B", "-c", child, str(tmp_path), str(routed)],
            cwd=Path(__file__).resolve().parents[1],
            timeout=15,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
    assert result.returncode == 31, (tmp_path / "child.log").read_text()


def test_crash_before_any_wire_call(tmp_path):
    crash(tmp_path)
    lock = lease(tmp_path)
    old = lock.path.read_bytes()
    with pytest.raises(LeaseBlocked):
        lock.acquire(flat, lambda _: False)
    assert lock.path.read_bytes() == old
    check = Mock(return_value=True)
    assert lock.acquire(flat, check) > 0
    check.assert_called_once_with(flat())
    assert old != lock.path.read_bytes()
    lock.close()
    assert not lock.path.exists()


@pytest.mark.skipif(os.name != "nt", reason="Windows host stop channel")
def test_stop_releases_real_child_lease_for_next_launch(tmp_path):
    token = uuid.uuid4().hex
    child = """
import os, sys, threading
from pathlib import Path
from utils.strategy_lease import ExecutionLease
from utils.strategy_stop import watch_strategy_stop
folder = Path(sys.argv[1])
os.environ['OPENALGO_STOP_EVENT'] = sys.argv[2]
event = threading.Event()
watch = watch_strategy_stop(event)
lock = ExecutionLease(folder/'execution.lock', folder/'execution.json', 'context', 'cam')
try:
    lock.acquire(None, None)
    (folder/'ready').touch()
    assert event.wait(12)
finally:
    lock.close()
    watch.close()
"""
    with (
        (tmp_path / "child.log").open("wb") as log,
        subprocess.Popen(
            [sys.executable, "-B", "-c", child, str(tmp_path), token],
            cwd=Path(__file__).resolve().parents[1],
            stdout=log,
            stderr=subprocess.STDOUT,
        ) as process,
    ):
        try:
            deadline = time.monotonic() + 6
            while not (tmp_path / "ready").exists():
                assert process.poll() is None and time.monotonic() < deadline
                time.sleep(0.03)
            with pytest.raises(LeaseBlocked, match="guard"):
                lease(tmp_path).acquire(flat, settled)
            assert request_strategy_stop(token)
            assert process.wait(timeout=5) == 0
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
    lock = lease(tmp_path)
    assert not lock.path.exists()
    assert lock.acquire(None, None) is None
    lock.close()


def test_crash_after_routing_never_recovers(tmp_path):
    crash(tmp_path, True)
    lock = lease(tmp_path)
    old = lock.path.read_bytes()
    check = Mock(return_value=True)
    with pytest.raises(LeaseBlocked, match="routing"):
        lock.acquire(flat, check)
    check.assert_not_called()
    assert old == lock.path.read_bytes()


def test_still_alive_and_reused_pid(tmp_path):
    lock = lease(tmp_path)
    lock.acquire(None, None)
    with pytest.raises(LeaseBlocked, match="guard"):
        lease(tmp_path).acquire(flat, settled)
    lock.close(clean=False)
    with pytest.raises(LeaseBlocked, match="PID"):
        lease(tmp_path).acquire(flat, settled)


def test_race_during_recovery(tmp_path):
    crash(tmp_path)
    lock = lease(tmp_path)
    old = lock.path.read_bytes()

    def race(_):
        with pytest.raises(LeaseBlocked, match="guard"):
            lease(tmp_path).acquire(flat, settled)
        lock.path.write_bytes(b"replacement")
        return True

    with pytest.raises(LeaseBlocked, match="changed"):
        lock.acquire(flat, race)
    assert lock.path.read_bytes() == b"replacement"
    lock.path.write_bytes(old)
    with pytest.raises(LeaseBlocked, match="Checkpoint changed"):
        lock.acquire(Mock(side_effect=[flat(), {}]), settled)
    assert lock.path.read_bytes() == old


def test_other_context_or_strategy_cannot_take_over(tmp_path):
    crash(tmp_path)
    for item in (lease(tmp_path, key="other"), lease(tmp_path, strategy="other")):
        with pytest.raises(LeaseBlocked, match="different"):
            item.acquire(flat, settled)


@pytest.mark.parametrize("raw", [b"", b"999999", b"broken", b"[]" * 600, b"{}"])
def test_legacy_or_corrupt_marker_stays(tmp_path, raw):
    lock = lease(tmp_path)
    lock.path.write_bytes(raw)
    with pytest.raises(LeaseBlocked):
        lock.acquire(flat, settled)
    assert lock.path.read_bytes() == raw


def test_replaced_file_never_removed_or_used(tmp_path):
    lock = lease(tmp_path)
    lock.acquire(None, None)
    lock.path.unlink()
    lock.path.write_bytes(b"new")
    with pytest.raises(LeaseBlocked):
        lock.before_routing()
    with pytest.raises(LeaseBlocked):
        lock.close()
    assert lock.path.read_bytes() == b"new"


def test_held_after_read_failure(tmp_path):
    crash(tmp_path)
    lock = lease(tmp_path)
    old = lock.path.read_bytes()
    for step in (0, 1):
        callbacks = [flat, settled]
        callbacks[step] = Mock(side_effect=TimeoutError)
        with pytest.raises(TimeoutError):
            lock.acquire(*callbacks)
        assert lock.path.read_bytes() == old and lock.guard is None


def test_no_handle_growth_on_contention(tmp_path):
    process = psutil.Process()
    count = process.num_handles if os.name == "nt" else process.num_fds
    first = count()
    for _ in range(125):
        lock = lease(tmp_path)
        lock.acquire(None, None)
        with pytest.raises(LeaseBlocked):
            lease(tmp_path).acquire(flat, settled)
        lock.before_routing()
        lock.before_routing()
        lock.close()
    last = count()
    print(f"125 lock and rejection cycles: {first} -> {last}")
    assert last <= first + 1


@pytest.mark.parametrize(
    "change",
    [
        {"records": [{}]},
        {"halt": "unknown"},
        {"clocks": []},
        {"records": None},
        {"records": [{"phase": "entry_intent", "remaining": 0}]},
        {"records": [{"phase": "protected", "remaining": 65}]},
        {
            "records": [
                {
                    "phase": "closed",
                    "remaining": 0,
                    "reserve_remaining": 0,
                    "buy": {"terminal": False},
                }
            ]
        },
    ],
)
def test_unsettled_state(change):
    assert not settled({**flat(), **change})


def test_clean_protected_carry_differs_from_crash():
    row = {
        "phase": "protected",
        "remaining": 65,
        "buy": {"terminal": True},
        "active_protection": True,
        "gtt_id": "fixture",
    }
    state = {**flat(), "records": [row]}
    assert orderly_exit(state)
    assert not settled(state)
    assert orderly_exit(flat()) and settled(flat())
    assert not orderly_exit({**flat(), "halt": "unknown"})
    for change in (
        {"gtt_id": ""},
        {"active_protection": False},
        {"gtt_cancel_confirmed": True},
        {"phase": "exit_intent"},
        {"sell": {"terminal": False}},
        {"buy": {"cancel_requested": True, "terminal": False}},
    ):
        assert not orderly_exit({**flat(), "records": [{**row, **change}]})


def books():
    return {
        path: {
            "s": "ok",
            "code": 200,
            field: [],
            "_history_receipt": {"outcome": "success", "http_status": 200},
        }
        for path, field in BOOKS
    }


def verify(data, *, mode="live", changed=False, stopping=False):
    client = Mock()
    client.analyzerstatus.return_value = {
        "status": "success",
        "data": {"mode": mode, "analyze_mode": False},
    }
    stop = threading.Event()
    session = Mock(
        side_effect=[("token", "fyers", "a"), ("token", "fyers", "b" if changed else "a")]
    )
    calls = []

    def read(path, auth, request_control):
        assert request_control["max_attempts"] == 1
        calls.append(path)
        if stopping:
            stop.set()
        return data[path]

    assert _verify_books("fake", client, stop, read, session)
    assert calls == list(data)
    assert len(client.method_calls) == 1


def test_all_books_required():
    verify(books())
    for options in ({"mode": "sandbox"}, {"changed": True}, {"stopping": True}):
        with pytest.raises(LeaseBlocked):
            verify(books(), **options)


@pytest.mark.parametrize("path,field", BOOKS)
def test_exposure_or_malformed_read(path, field):
    for change in (
        {field: [{}]},
        {field: None},
        {"s": "error"},
        {"code": 429},
        {"_history_receipt": {"outcome": "auth_expired"}},
    ):
        data = books()
        data[path].update(change)
        with pytest.raises(LeaseBlocked):
            verify(data)
