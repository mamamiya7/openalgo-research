"""Windows Stop must reach Python cleanup and still require real process exit."""

import os
import subprocess
import threading
import time
import uuid
from pathlib import Path

import pytest

from blueprints import python_strategy as host
from utils import strategy_stop as channel

windows = pytest.mark.skipif(os.name != "nt", reason="Windows session-local event")


def test_manual_run_needs_no_host(monkeypatch):
    monkeypatch.delenv("OPENALGO_STOP_EVENT", raising=False)
    stop = threading.Event()
    channel.watch_strategy_stop(stop).close()
    assert not stop.is_set()
    assert not channel.request_strategy_stop(None)


@windows
def test_only_active_launch_receives_stop(monkeypatch):
    sid = uuid.uuid4().hex
    token = channel.stop_token(sid, "first")
    other = channel.stop_token(sid, "second")
    stop = threading.Event()
    monkeypatch.setenv("OPENALGO_STOP_EVENT", token)
    watch = channel.watch_strategy_stop(stop)
    try:
        with pytest.raises(RuntimeError, match="already owned"):
            channel.watch_strategy_stop(threading.Event())
        assert not channel.request_strategy_stop(other)
        assert not stop.is_set()
        assert channel.request_strategy_stop(token)
        assert stop.wait(2)
    finally:
        watch.close()
    assert not channel.request_strategy_stop(token)


@windows
def test_watch_releases_handle_after_natural_exit_and_failed_setup(monkeypatch):
    token = uuid.uuid4().hex
    monkeypatch.setenv("OPENALGO_STOP_EVENT", token)
    stop = threading.Event()
    watch = channel.watch_strategy_stop(stop)
    watch.close()
    assert not stop.is_set()
    assert not channel.request_strategy_stop(token)

    def fail_start(_thread):
        raise RuntimeError("thread refused")

    monkeypatch.setattr(threading.Thread, "start", fail_start)
    with pytest.raises(RuntimeError, match="thread refused"):
        channel.watch_strategy_stop(stop)
    assert not channel.request_strategy_stop(token)


@pytest.fixture
def quiet_host(tmp_path, monkeypatch):
    monkeypatch.setattr(host, "RUNNING_STRATEGIES", {})
    monkeypatch.setattr(host, "STRATEGY_CONFIGS", {})
    monkeypatch.setattr(host, "STOPPING_STRATEGIES", set())
    monkeypatch.setattr(host, "LOGS_DIR", tmp_path)
    monkeypatch.setattr(host, "check_master_contract_ready", lambda: (True, "ready"))
    monkeypatch.setattr(host, "save_configs", lambda: True)
    monkeypatch.setattr(host, "broadcast_status_update", lambda *args: None)
    monkeypatch.setattr(host, "cleanup_strategy_logs", lambda *args: None)
    monkeypatch.setattr(host, "get_schedule_status", lambda cfg: ("stopped", "Stopped"))
    monkeypatch.setattr(host, "IS_WINDOWS", True)
    return host


@windows
@pytest.mark.parametrize("adopted", [False, True])
def test_hosted_child_runs_finally_before_stop_returns(quiet_host, tmp_path, monkeypatch, adopted):
    # Only a synthetic child. No API, broker, live scripts or configuration.
    monkeypatch.delenv("OPENALGO_API_KEY", raising=False)
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[1]))
    script = tmp_path / "watch_test.py"
    script.write_text(
        """
from pathlib import Path
import threading
from utils.strategy_stop import watch_strategy_stop
stop = threading.Event()
watch = watch_strategy_stop(stop)
try:
    Path(__file__).with_suffix(".ready").touch()
    assert stop.wait(12)
finally:
    watch.close()
    Path(__file__).with_suffix(".done").touch()
""",
        encoding="utf-8",
    )
    cfg = {"name": "test", "file_path": str(script), "exchange": "NSE"}
    host.STRATEGY_CONFIGS["test"] = cfg
    ok, message = host.start_strategy_process("test")
    assert ok, message
    info = host.RUNNING_STRATEGIES["test"]
    child = info["process"]
    try:
        deadline = time.monotonic() + 6
        while not script.with_suffix(".ready").exists():
            assert child.poll() is None and time.monotonic() < deadline, Path(
                info["log_file"]
            ).read_text()
            time.sleep(0.025)
        if adopted:
            host.RUNNING_STRATEGIES.clear()
            assert host.restore_running_strategy_process("test", cfg)
        assert host.stop_strategy_process("test")[0]
        assert child.wait(timeout=3) == 0
        assert script.with_suffix(".done").exists()
        assert not channel.request_strategy_stop(info["stop_token"])
        assert not cfg["is_running"]
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)


@pytest.mark.parametrize("delivered", [False, True])
def test_unregistered_or_unresponsive_falls_back_and_stays_tracked(
    quiet_host, monkeypatch, delivered
):
    class Child(subprocess.Popen):
        def __init__(self):
            self.pid = 12345

    child = Child()
    host.RUNNING_STRATEGIES["test"] = {"process": child, "pid": child.pid, "stop_token": "test"}
    calls = []
    monkeypatch.setattr(host, "request_strategy_stop", lambda token: delivered)
    monkeypatch.setattr(host, "wait_for_popen_exit", lambda proc, timeout: calls.append(timeout))
    monkeypatch.setattr(host, "terminate_popen_safely", lambda *a, **kw: calls.append("forced"))
    assert not host.stop_strategy_process("test")[0]
    assert calls == ([5, "forced"] if delivered else ["forced"])
    assert host.RUNNING_STRATEGIES["test"]["process"] is child
    assert not host.STOPPING_STRATEGIES
