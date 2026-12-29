"""Cooperative Stop for hosted Windows Python strategies.

The child owns a session-local event for exactly one launch. The host can
only open an existing event, so a script without support incurs no grace
delay. The kernel drops the event even after a crash. This channel never
grants start permission, touches an execution lock or closes positions.
"""

import os
import re
import threading
import uuid

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel.CreateEventW.argtypes = (
        wintypes.LPVOID,
        wintypes.BOOL,
        wintypes.BOOL,
        wintypes.LPCWSTR,
    )
    _kernel.CreateEventW.restype = wintypes.HANDLE
    _kernel.OpenEventW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
    _kernel.OpenEventW.restype = wintypes.HANDLE
    _kernel.SetEvent.argtypes = (wintypes.HANDLE,)
    _kernel.SetEvent.restype = wintypes.BOOL
    _kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    _kernel.WaitForSingleObject.restype = wintypes.DWORD
    _kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    _kernel.CloseHandle.restype = wintypes.BOOL


def stop_token(strategy_id, started_at):
    """Rebuildable on adoption using the persisted launch time, never PID alone."""
    if not started_at or os.name != "nt":
        return None
    return uuid.uuid5(uuid.NAMESPACE_OID, f"openalgo:{strategy_id}:{started_at}").hex


def _name(token):
    if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{32}", token):
        raise ValueError("Invalid OpenAlgo stop event id")
    return rf"Local\OpenAlgoStrategyStop-{token}"


def request_strategy_stop(token):
    """True means delivered, never proof the process exited."""
    if not token or os.name != "nt":
        return False
    handle = _kernel.OpenEventW(0x0002, False, _name(token))  # EVENT_MODIFY_STATE
    if not handle:
        return False
    try:
        return bool(_kernel.SetEvent(handle))
    finally:
        _kernel.CloseHandle(handle)


class _StopWatch:
    def __init__(self, stop, token):
        self._done = threading.Event()
        self._thread = None
        if not token or os.name != "nt":
            return
        handle = _kernel.CreateEventW(None, True, False, _name(token))
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
                raise RuntimeError("OpenAlgo strategy stop event already owned")
            self._thread = threading.Thread(
                target=self._watch, args=(handle, stop), name="openalgo-stop", daemon=True
            )
            self._thread.start()
        except BaseException:
            _kernel.CloseHandle(handle)
            raise

    def _watch(self, handle, stop):
        try:
            while not self._done.is_set():
                # SetEvent wakes us immediately. The timeout bounds close()
                # on a natural exit, without ever closing a handle in use.
                result = _kernel.WaitForSingleObject(handle, 100)
                if result != 258:  # WAIT_TIMEOUT. Also stop on a failed wait.
                    stop.set()
                    return
        finally:
            _kernel.CloseHandle(handle)

    def close(self):
        self._done.set()
        if self._thread is not None:
            self._thread.join(timeout=1)


def watch_strategy_stop(stop):
    """Register before entering the strategy. Call close() in its finally block."""
    return _StopWatch(stop, os.environ.get("OPENALGO_STOP_EVENT"))
