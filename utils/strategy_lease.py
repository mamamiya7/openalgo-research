"""Single-host execution lease for strategies with durable order state.

Keep the kernel lock file permanently. Its byte lock dies with the process.
The separate crash marker also excludes older O_EXCL launchers. A dead PID
alone never grants the right to replace it. No trading operations here.
"""

import hashlib
import hmac
import json
import os
import platform
import secrets
import stat
import time
from pathlib import Path

import psutil


class LeaseBlocked(RuntimeError):
    pass


def _regular(path):
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or getattr(info, "st_file_attributes", 0) & 0x400
    ):
        raise LeaseBlocked("Unsafe execution lock path")
    return info


def _exclusive(fd):
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


class ExecutionLease:
    """Hold one shared guard from checkpoint reload through final cleanup."""

    def __init__(self, path, checkpoint, context, strategy):
        self.path = Path(path)
        self.guard_path = self.path.with_suffix(self.path.suffix + ".guard")
        self.guard = None
        self.owner = None
        self.dirty = False
        self.key = context.encode()
        self.scope = [platform.node(), str(Path(checkpoint).resolve()), strategy]

    def _signature(self, pid, nonce):
        content = json.dumps([1, self.scope, pid, nonce]).encode()
        return hmac.new(self.key, content, hashlib.sha256).hexdigest()

    def _read(self):
        info = _regular(self.path)
        with self.path.open("rb") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())):
                raise LeaseBlocked("Execution lock changed during read")
            data = stream.read(513)
        if not data or len(data) > 512:
            raise LeaseBlocked("Invalid execution marker")
        return info, data

    def _check_previous(self, data):
        if data.endswith(b"\nROUTING"):
            raise LeaseBlocked("Prior run reached broker routing. Verify fills, positions and GTTs")
        try:
            pid, nonce, signature = json.loads(data)
            if (
                type(pid) is not int
                or not 0 < pid <= 0xFFFFFFFF
                or not isinstance(nonce, str)
                or len(nonce) != 32
                or not isinstance(signature, str)
                or not hmac.compare_digest(signature, self._signature(pid, nonce))
            ):
                raise ValueError
        except (TypeError, ValueError, UnicodeError) as exc:
            raise LeaseBlocked(
                "Legacy, damaged or different strategy/account lock. Review manually"
            ) from exc
        if psutil.pid_exists(pid):
            raise LeaseBlocked("Previous execution PID is still present or reused")
        return pid

    def acquire(self, load_state, confirm_flat):
        if self.guard is not None:
            raise LeaseBlocked("Already holding execution guard")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.guard = os.open(self.guard_path, os.O_RDWR | os.O_CREAT, 0o600)
            if not os.path.samestat(_regular(self.guard_path), os.fstat(self.guard)):
                raise LeaseBlocked("Execution guard changed")
            try:
                _exclusive(self.guard)
            except OSError as exc:
                raise LeaseBlocked(
                    "Another execution process owns the guard or locking failed"
                ) from exc
            try:
                previous, raw = self._read()
            except FileNotFoundError:
                previous = None
            old_pid = None
            if previous is not None:
                old_pid = self._check_previous(raw)
                before = load_state()
                if confirm_flat is None or confirm_flat(before) is not True:
                    raise LeaseBlocked("Flat checkpoint and broker books were not confirmed")
                if load_state() != before:
                    raise LeaseBlocked("Checkpoint changed during recovery")
                current, again = self._read()
                if not os.path.samestat(previous, current) or raw != again:
                    raise LeaseBlocked("Execution lock changed during recovery")
                self._check_previous(again)
            pid, nonce = os.getpid(), secrets.token_hex(16)
            marker = json.dumps([pid, nonce, self._signature(pid, nonce)]).encode()
            # A takeover rewrites the verified file in place. Never open a
            # gap for a legacy process. A torn write always blocks recovery.
            with self.path.open("r+b" if previous else "xb") as target:
                identity = os.fstat(target.fileno())
                if previous and (
                    not os.path.samestat(identity, previous) or target.read(513) != raw
                ):
                    raise LeaseBlocked("Execution lock replaced before takeover")
                target.seek(0)
                target.write(marker)
                target.truncate()
                target.flush()
                os.fsync(target.fileno())
            self.owner = identity, marker
            self._verify()
            return old_pid
        except BaseException:
            self._release()
            raise

    def _verify(self):
        if self.guard is None or self.owner is None:
            raise LeaseBlocked("Missing execution lease")
        info, data = self._read()
        if (
            not os.path.samestat(os.fstat(self.guard), _regular(self.guard_path))
            or not os.path.samestat(self.owner[0], info)
            or self.owner[1] != data
        ):
            raise LeaseBlocked("Execution ownership changed. Reconcile before restarting")

    def before_routing(self):
        """Durable before the FIRST possible broker mutation, even a cancel."""
        self._verify()
        if self.dirty:
            return
        info, marker = self.owner
        with self.path.open("r+b") as stream:
            if not os.path.samestat(info, os.fstat(stream.fileno())) or stream.read(513) != marker:
                raise LeaseBlocked("Execution owner changed before routing")
            stream.write(b"\nROUTING")
            stream.flush()
            os.fsync(stream.fileno())
        self.owner = info, marker + b"\nROUTING"
        self.dirty = True
        self._verify()

    def _release(self):
        self.owner = None
        self.dirty = False
        if self.guard is not None:
            fd, self.guard = self.guard, None
            os.close(fd)

    def close(self, *, clean=True):
        try:
            if clean and self.owner is not None:
                for attempt in range(4):
                    try:
                        self._verify()
                        self.path.unlink()
                        break
                    except PermissionError as exc:
                        if getattr(exc, "winerror", None) != 32 or attempt == 3:
                            raise
                        time.sleep(0.1)
        finally:
            self._release()
