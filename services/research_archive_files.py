"""Private offline evidence index. Only the local CLI may register files."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import time
from pathlib import Path

from sqlalchemy import select, update

from database.research_db import ResearchArchiveEntry as Entry

KINDS = {
    "backtest",
    "what_if",
    "monte_carlo",
    "optimization",
    "validation",
    "finding",
    "comparison",
    "study",
}
LOCAL = "local-workspace"
MAX_FILE = 64 * 1024**2
INDEX_DIR = ".agent-native/research-archive"


def canonical(data):
    return json.dumps(
        data, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":")
    )


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _regular(root, relative):
    """No URLs, app-controlled paths, alternate streams, links or junctions."""
    from research.archive_import import is_evidence_path

    if (
        not relative
        or not is_evidence_path(relative)
        or any(c in relative for c in ("\\", ":", "\0"))
        or any(p in ("", ".", "..") or p.endswith((" ", ".")) for p in relative.split("/"))
    ):
        raise ValueError("Invalid evidence reference")
    path = root.resolve(strict=True)
    for part in relative.split("/"):
        path /= part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Redirected evidence path")
    if not stat.S_ISREG(info.st_mode) or not path.resolve(strict=True).is_relative_to(
        root.resolve()
    ):
        raise ValueError("The reference must be a regular evidence file")
    return path, info


def _content(root, relative, *, download=False):
    path, info = _regular(root, relative)
    if info.st_size > MAX_FILE:
        raise ValueError("File exceeds the archive download limit")
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if not os.path.samestat(info, before):
            raise ValueError("Evidence changed while opening")
        if download:
            payload = stream.read(MAX_FILE + 1)
            sha.update(payload)
        else:
            payload = None
            remaining = before.st_size
            while remaining:
                chunk = stream.read(min(remaining, 256 * 1024))
                if not chunk:
                    raise ValueError("Incomplete evidence")
                sha.update(chunk)
                remaining -= len(chunk)
        after = os.fstat(stream.fileno())
    if (after.st_size, after.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
        raise ValueError("Evidence changed while reading")
    return {"size": info.st_size, "mtime": info.st_mtime_ns, "sha256": sha.hexdigest()}, payload


def evidence_state(root, file):
    try:
        _, info = _regular(root, file["path"])
        if not file.get("sha256"):
            return "unavailable"
        if info.st_size != file["size"] or info.st_mtime_ns != file["mtime"]:
            return "changed"
        return "available"
    except FileNotFoundError:
        return "missing"
    except (OSError, ValueError):
        return "unavailable"


def verified_bytes(root, file):
    try:
        if evidence_state(root, file) == "available":
            meta, raw = _content(root, file["path"], download=True)
            if meta["sha256"] == file["sha256"]:
                return raw
    except (OSError, ValueError):
        pass
    raise LookupError("Evidence is missing, changed or unavailable")


def _text(record, key, length, required=False):
    value = record.get(key, "")
    if not isinstance(value, str) or len(value) > length or (required and not value.strip()):
        raise ValueError(f"Invalid archive {key}")
    return value.strip()


def terms_for(record):
    words = record.get("terms", [])
    if not isinstance(words, list) or not all(isinstance(w, str) for w in words):
        raise ValueError("Invalid search terms")
    extras = " ".join(words)
    if len(extras.encode()) > 1024**2:
        raise ValueError("Search terms too long")
    return " ".join(
        [
            *[
                record.get(k, "")
                for k in (
                    "key",
                    "title",
                    "kind",
                    "family",
                    "status",
                    "summary",
                    "basis",
                    "scope",
                    "keywords",
                    "revisit",
                )
            ],
            extras,
            canonical(record.get("table", [])),
        ]
    ).casefold()


def _make_entry(owner, source, record, detail, updated):
    fields = {
        k: _text(record, k, limit, k in ("key", "title", "status", "kind"))
        for k, limit in (
            ("key", 500),
            ("title", 240),
            ("status", 120),
            ("kind", 24),
            ("family", 160),
            ("summary", 3000),
            ("scope", 3000),
        )
    }
    if fields["kind"] not in KINDS or not re.fullmatch(r"[a-zA-Z0-9_:./-]+", fields["key"]):
        raise ValueError("Invalid research key or kind")
    fields["terms"] = terms_for(record)
    fields["detail"] = canonical(detail)
    fingerprint = digest(canonical([owner, source, fields]).encode())
    return Entry(id=fingerprint, owner=owner, source=source, updated_at=updated, **fields)


def _local_entry(root, record, cache):
    from research.archive_import import is_evidence_path

    detail = {k: _text(record, k, 3000) for k in ("basis", "revisit")}
    _text(record, "keywords", 2000)
    table = record.get("table", [])
    related = record.get("related", [])
    files = record.get("files", [])
    if (
        not isinstance(table, list)
        or len(table) > 50
        or any(
            not isinstance(row, list)
            or len(row) > 20
            or any(not isinstance(c, str) or len(c) > 512 for c in row)
            for row in table
        )
        or len(canonical(table).encode()) > 102400
    ):
        raise ValueError("Invalid comparison table")
    if (
        not isinstance(related, list)
        or len(related) > 64
        or any(not isinstance(k, str) or len(k) > 500 for k in related)
    ):
        raise ValueError("Invalid related keys")
    if not isinstance(files, list) or len(files) > 64:
        raise ValueError("Too many file references")
    refs = []
    for item in files:
        rel = _text(item, "path", 1024, True)
        if not is_evidence_path(rel):
            raise ValueError("Outside the approved research evidence directories")
        if rel not in cache:
            if len(cache) >= 20000:
                raise ValueError("Split the import into smaller studies")
            try:
                cache[rel] = _content(root, rel)[0]
            except (OSError, ValueError):
                cache[rel] = {"size": 0, "mtime": 0}
        refs.append({"label": _text(item, "label", 160, True), "path": rel, **cache[rel]})
    detail.update(table=table, related=related, files=refs)
    if "strategy_ids" in record:
        ids = record["strategy_ids"]
        if (
            not isinstance(ids, list)
            or len(ids) > 32
            or any(not isinstance(k, str) or not k.strip() or len(k) > 256 for k in ids)
        ):
            raise ValueError("Expected a list of Graphify strategy IDs")
        detail["strategy_ids"] = sorted(set(ids))
    if "methods" in record:
        from research.leaderboard import methods_from_note

        detail["methods"] = methods_from_note(record["methods"])
    modified = max((f["mtime"] for f in refs), default=0) / 1e9
    return _make_entry(LOCAL, "local", record, detail, modified or time.time())


def sync(store, root: Path, *, note=None):
    """Publish one atomic catalog revision. Reruns do not duplicate records."""
    from research.archive_import import discover

    seen, cache = set(), {}
    created = unchanged = revised = 0
    if note is not None:
        if not isinstance(note, dict) or not _text(note, "summary", 3000):
            raise ValueError("A research note needs a question and a summary")
        note = {**note, "key": "note:" + _text(note, "key", 480, True)}
        records = [note]
    else:
        records = discover(root)
    with store.sessions.begin() as db:
        if note and note.get("methods"):
            from research.leaderboard import methods_from_note, registry

            previous_methods = db.scalars(
                select(Entry.detail).where(Entry.owner == LOCAL, Entry.key.startswith("note:"))
            )
            registry(
                [
                    *methods_from_note(note["methods"]),
                    *(m for raw in previous_methods for m in json.loads(raw).get("methods", [])),
                ]
            )
        for record in records:
            entry = _local_entry(root, record, cache)
            if entry.key in seen or (note is None and entry.key.startswith("note:")):
                raise ValueError(f"Duplicate or reserved archive key {entry.key}")
            seen.add(entry.key)
            if len(seen) > 100000:
                raise ValueError("Too many records in one import")
            match = (Entry.owner == LOCAL, Entry.key == entry.key, Entry.current.is_(True))
            previous = db.scalar(select(Entry.id).where(*match))
            if previous == entry.id:
                unchanged += 1
                continue
            if previous:
                db.execute(update(Entry).where(*match).values(current=False))
                revised += 1
            else:
                created += 1
            old = db.get(Entry, entry.id)
            if old:
                old.current = True
            else:
                db.add(entry)
    return {
        "discovered": len(seen),
        **({"record_id": "local_" + entry.id} if note is not None else {}),
        "new": created,
        "unchanged": unchanged,
        "revised": revised,
        "files": len(cache),
        "unavailable": [p for p, v in cache.items() if not v.get("sha256")],
    }
