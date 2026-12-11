"""Content-addressed evidence and bounded, persisted calculation admission."""

import base64
import gzip
import hashlib
import json
import os
import re
import tempfile
import time
import uuid
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from threading import get_ident

from sqlalchemy import case, func, or_, select, update

from database.research_db import (
    ResearchAttempt,
    ResearchExperiment,
    ResearchJob,
    ResearchRequest,
    ResearchSource,
    ResearchSourceReceipt,
    ResearchWorker,
)

MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_COMPRESSED_BYTES = 32 * 1024 * 1024
CHUNK_ARTIFACT_BYTES = 256 * 1024
MAX_COMPACT_CHECKPOINT_BYTES = 4 * 1024 * 1024
MAX_ARTIFACT_NODES = 100000
MAX_MANAGED_ENTRIES = 100000
CHUNK_FORMAT = "research-chunks-v1"
ACTIVE = ("queued", "running", "pausing", "cancelling")
_artifact_publication = ContextVar("research_artifact_publication", default=None)
_compact_checkpoint_publication = ContextVar(
    "research_compact_checkpoint_publication", default=None
)
_SCANDIR = os.scandir


class _CompactCheckpointPublication:
    __slots__ = ("owner", "closed")

    def __init__(self):
        self.owner, self.closed = get_ident(), False


@contextmanager
def compact_checkpoint_publication():
    """Use one physical file for a bounded, fully validated checkpoint.

    Only the owning synchronous thread may use this opt-in. The ordinary chunk
    traversal still admits every structure, leaf and manifest before publication;
    no settings, logical identities, reader limits or quota guards change.
    """
    scope = _CompactCheckpointPublication()
    token = _compact_checkpoint_publication.set(scope)
    try:
        yield
    finally:
        scope.closed = True
        _compact_checkpoint_publication.reset(token)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def write_guard(db):
    db.execute(update(ResearchWorker).where(ResearchWorker.id == 1).values(id=1))
    lease = db.get(ResearchWorker, 1)
    if lease and (lease.token or "").startswith("maintenance:"):
        raise ValueError(
            "Research storage is in maintenance; retry after backup or cleanup finishes"
        )


def _managed_storage_snapshot(store):
    # Custom/instrumented directory providers retain the portable walk. The
    # optional native implementation always enumerates fresh metadata and falls
    # back for unsupported platforms/filesystems, never for access failures.
    if os.scandir is _SCANDIR:
        from services.research_windows_inventory import managed_storage_snapshot

        snapshot = managed_storage_snapshot(store.root, MAX_MANAGED_ENTRIES)
        if snapshot is not None:
            return snapshot
    return _portable_managed_storage_snapshot(store)


def _portable_managed_storage_snapshot(store):
    # DirEntry reuses directory metadata on Windows. Repeated Path.stat calls
    # made checkpoint admission increasingly expensive as saved work accumulated.
    pending, used, count = [store.root], 0, 0
    while pending:
        with os.scandir(pending.pop()) as entries:
            for entry in entries:
                count += 1
                if count > MAX_MANAGED_ENTRIES:
                    raise ValueError("Research storage exceeds the 100000-entry management bound")
                # Immutable regular artifacts dominate this directory. With
                # no-follow semantics a symlink cannot enter this file branch;
                # keep the same strict rejection on the remaining entries.
                if entry.is_file(follow_symlinks=False):
                    used += entry.stat(follow_symlinks=False).st_size
                elif entry.is_symlink():
                    raise ValueError("Research storage must not contain symlinks")
                elif entry.is_dir(follow_symlinks=False):
                    pending.append(entry.path)
    return used, count


def managed_storage_bytes(store):
    return _managed_storage_snapshot(store)[0]


def ensure_storage_capacity(store, additional=0):
    quota = int(os.getenv("RESEARCH_QUOTA_MB", "2048")) * 1024 * 1024
    used = managed_storage_bytes(store)
    if used + additional > quota:
        raise ValueError("Research storage is full. Your saved progress is safe.")


def _retry_windows_file_busy(operation):
    """Allow a brief Windows sharing lock to clear; other I/O failures stay fatal."""
    for attempt in range(6):
        try:
            return operation()
        except OSError as error:
            if getattr(error, "winerror", None) not in (32, 33) or attempt == 5:
                raise
            time.sleep(0.05 * 2**attempt)


class _ArtifactPublication:
    """One synchronous publisher; the SQL write guard fences its byte reservation."""

    def __init__(self, store, stack):
        self.store, self.root, self.stack = store, store.root.resolve(), stack
        self.owner, self.closed, self.failed = get_ident(), False, False
        self.used = self.entries = self.quota = None
        self.published_files = 0

    def check_owner(self, store):
        if self.closed or get_ident() != self.owner:
            raise ValueError("Research publication cannot escape its owning context")
        if self.failed:
            raise ValueError("Research publication failed; leave its scope before retrying")
        if store is not self.store or store.root != self.root:
            raise ValueError("Research publication cannot span different stores")

    def paths(self, digest):
        self.check_owner(self.store)
        if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("Invalid evidence identity")
        directory = self.root / "artifacts"
        paths = [directory / f"{digest}{suffix}" for suffix in (".json.gz", ".json")]
        # Validated digest names are direct children. Resolve their directory,
        # and check files for links without resolving every reused leaf again.
        if (
            directory.is_symlink()
            or not directory.resolve().is_relative_to(self.root)
            or any(path.is_symlink() for path in paths)
        ):
            raise ValueError("Unsafe research artifact path")
        return directory, paths

    def publish(self, digest, raw):
        directory, paths = self.paths(digest)
        if any(path.exists() for path in paths):
            return digest
        compressed = gzip.compress(raw, compresslevel=3, mtime=0)
        if len(compressed) > MAX_COMPRESSED_BYTES:
            raise ValueError("Evidence exceeds the 32 MiB compressed research limit")
        directory.mkdir(exist_ok=True)
        if self.used is None:
            try:
                db = self.stack.enter_context(self.store.sessions.begin())
                write_guard(db)
                self.used, self.entries = _managed_storage_snapshot(self.store)
                self.quota = int(os.getenv("RESEARCH_QUOTA_MB", "2048")) * 1024 * 1024
            except BaseException:
                self.failed = True
                raise
        # Another publisher may have committed while this scope waited for the
        # guard. Reuse its file without reserving or replacing the same evidence.
        directory, paths = self.paths(digest)
        if any(path.exists() for path in paths):
            return digest
        if self.used + len(compressed) > self.quota:
            raise ValueError("Research storage is full. Your saved progress is safe.")
        if self.entries + 1 > MAX_MANAGED_ENTRIES:
            raise ValueError("Research storage exceeds the 100000-entry management bound")
        # Reserve before opening a temporary file. On failure this scope keeps
        # the reservation, including a temporary file Windows may refuse to
        # remove; the next independent scope measures actual disk usage again.
        self.used += len(compressed)
        self.entries += 1
        fd, name = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            try:
                stream = os.fdopen(fd, "wb")
            except BaseException:
                try:
                    os.close(fd)
                except OSError:
                    pass
                raise
            with stream:
                stream.write(compressed)
                stream.flush()
                os.fsync(stream.fileno())
            _retry_windows_file_busy(lambda: os.replace(name, paths[0]))
            self.published_files += 1
        except BaseException:
            try:
                _retry_windows_file_busy(lambda: os.unlink(name))
            except OSError:
                # An unreferenced temporary file must not mask the original error.
                pass
            raise
        return digest

    def reconcile(self):
        if self.published_files > 1:
            # Native acquisition sidecars and external filesystem writers do
            # not take this SQL guard. Reconcile a longer, multi-file batch
            # before its caller can publish metadata. Any excess remains an
            # unreferenced, accounted orphan; immutable evidence is not deleted.
            used, entries = _managed_storage_snapshot(self.store)
            if used > self.quota:
                raise ValueError("Research storage is full. Your saved progress is safe.")
            if entries > MAX_MANAGED_ENTRIES:
                raise ValueError("Research storage exceeds the 100000-entry management bound")


@contextmanager
def artifact_publication(store):
    """Share one strict admission scan across bounded immutable artifact writes.

    Only save_artifact/file reads belong inside this synchronous scope. Publish
    metadata or update worker progress afterwards: those use separate SQL
    sessions and must not nest inside the held writer transaction. No allowance
    survives the scope, and a different store or thread cannot reuse it. Artifact
    publishers serialize; raw sidecars and arbitrary filesystem writers are not
    fenced. Multi-file scopes also check their growth before returning.
    """
    current = _artifact_publication.get()
    if current is not None:
        current.check_owner(store)
        yield current
        return
    with ExitStack() as stack:
        publication = _ArtifactPublication(store, stack)
        token = _artifact_publication.set(publication)
        try:
            yield publication
            publication.reconcile()
        finally:
            publication.closed = True
            _artifact_publication.reset(token)


def _write_artifact_bytes(store, digest, raw):
    """Publish one immutable physical file; children precede their manifest."""
    with artifact_publication(store) as publication:
        return publication.publish(digest, raw)


def save_artifact(store, value):
    with artifact_publication(store):
        return _save_artifact(store, value)


def _save_owned_artifact(store, owned):
    """Consume native owned root bytes; all artifact admission remains shared."""
    from research.checkpoint_bytes import _OwnedCanonicalJSON

    if type(owned) is not _OwnedCanonicalJSON:
        raise ValueError("Owned artifact publication requires a native checkpoint payload")
    value, raw = owned.take()
    with artifact_publication(store):
        return _save_artifact(store, value, _owned_raw=raw)


def _save_artifact(store, value, *, _owned_raw=None):
    raw = encoded(value) if _owned_raw is None else _owned_raw
    if len(raw) > MAX_ARTIFACT_BYTES:
        raise ValueError("Evidence exceeds the decoded research size limit")
    digest = hashlib.sha256(raw).hexdigest()
    if len(raw) <= CHUNK_ARTIFACT_BYTES or not isinstance(value, (dict, list)):
        return _write_artifact_bytes(store, digest, raw)
    _, paths = _artifact_publication.get().paths(digest)
    if any(path.exists() for path in paths):
        return digest
    decoded_bytes = len(raw)
    scope = _compact_checkpoint_publication.get()
    compact = (
        scope is not None
        and not scope.closed
        and scope.owner == get_ident()
        and type(value) in (dict, list)
        and decoded_bytes <= MAX_COMPACT_CHECKPOINT_BYTES
    )
    if not compact and _owned_raw is None:
        del raw
    nodes = 0

    def validate_unpublished_part(identifier, part):
        # Match the ordinary writer's path/reuse/compressed-size admission even
        # though this representation does not create physical chunk leaves.
        _, candidates = _artifact_publication.get().paths(identifier)
        if not any(path.exists() for path in candidates):
            # gzip.compress(..., mtime=0) has no optional header fields. zlib's
            # deflateBound worst cases add at most ~13% plus a small constant,
            # and its gzip wrapper is 18 bytes. 2*n+64 is deliberately looser
            # for every n >= 0, avoiding throwaway compression only when it
            # proves the unchanged compressed limit cannot possibly be hit.
            if 2 * len(part) + 64 <= MAX_COMPRESSED_BYTES:
                return
            if len(gzip.compress(part, compresslevel=3, mtime=0)) > MAX_COMPRESSED_BYTES:
                raise ValueError("Evidence exceeds the 32 MiB compressed research limit")

    def node(item, depth=0, *, part=None):
        nonlocal nodes
        nodes += 1
        if depth > 32 or nodes > MAX_ARTIFACT_NODES:
            raise ValueError("Research evidence exceeds the chunk structure limit")
        if part is None:
            part = encoded(item)
        if len(part) <= min(4096, max(1, CHUNK_ARTIFACT_BYTES // 4)):
            return {"value": item}
        if len(part) <= CHUNK_ARTIFACT_BYTES or not isinstance(item, (dict, list)):
            child = hashlib.sha256(part).hexdigest()
            if compact:
                validate_unpublished_part(child, part)
            else:
                _write_artifact_bytes(store, child, part)
            return {"artifact": child}
        average = max(1, len(part) // max(1, len(item)))
        target_count = min(512, max(1, CHUNK_ARTIFACT_BYTES // average), len(item) - 1)
        width = 1 << max(0, target_count.bit_length() - 1)
        del part
        # Fixed groups preserve earlier chunks as later observations arrive.
        # Small dictionaries split at semantic keys (e.g. bars per symbol).
        if isinstance(item, dict):
            keys = sorted(item)
            if width > 1:
                return {
                    "dicts": [
                        node({k: item[k] for k in keys[i : i + width]}, depth + 1)
                        for i in range(0, len(keys), width)
                    ]
                }
            return {"object": {key: node(item[key], depth + 1) for key in keys}}
        if width > 1:
            return {
                "lists": [node(item[i : i + width], depth + 1) for i in range(0, len(item), width)]
            }
        return {"array": [node(child, depth + 1) for child in item]}

    manifest = encoded(
        {
            "format": CHUNK_FORMAT,
            "logical_sha256": digest,
            "decoded_bytes": decoded_bytes,
            # Compact checkpoints and private owned payloads retain the exact
            # identity bytes. Reuse only that bounded root; every child still
            # takes the ordinary encoding/admission path in either format.
            "tree": node(value, 1, part=raw if compact or _owned_raw is not None else None),
        }
    )
    if compact:
        validate_unpublished_part(digest, manifest)
        return _write_artifact_bytes(store, digest, raw)
    return _write_artifact_bytes(store, digest, manifest)


def _artifact_content(store, digest, *, max_bytes=None):
    limit = MAX_ARTIFACT_BYTES if max_bytes is None else max_bytes
    if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise ValueError("Invalid evidence identity")
    path = store.root / "artifacts" / f"{digest}.json"
    if not path.exists():
        path = path.with_suffix(".json.gz")
    if path.is_symlink() or not path.resolve().is_relative_to(store.root.resolve()):
        raise ValueError("Unsafe research artifact path")
    try:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rb") as stream:
            if max_bytes is None:
                # Gzip's buffered reader may reserve the requested size even
                # for a small chunk. Keep the same full historical admission
                # bound without allocating 512 MiB for every chunk read.
                buffered = bytearray()
                while len(buffered) <= MAX_ARTIFACT_BYTES:
                    part = stream.read(min(64 * 1024, MAX_ARTIFACT_BYTES + 1 - len(buffered)))
                    if not part:
                        break
                    buffered.extend(part)
                raw = bytes(buffered)
            else:
                # Our chunk writer puts the three scalar envelope fields before
                # the tree. Inspect only this bounded preamble before allocating
                # a manifest, whose wrappers can exceed its logical JSON size.
                overhead = 256 + 96 * min(MAX_ARTIFACT_NODES, limit)
                prefix_size = min(2048, limit + overhead + 1)
                prefix = stream.read(prefix_size)
                header = prefix.partition(b'"tree"')[0]
                declared = re.search(rb'"decoded_bytes"\s*:\s*([0-9]+)\s*[,}]', header)
                manifest_header = (
                    header.lstrip().startswith(b"{")
                    and re.search(rb'"format"\s*:\s*"research-chunks-v1"', header)
                    and re.search(rb'"logical_sha256"\s*:\s*"' + digest.encode() + rb'"', header)
                    and declared is not None
                )
                if manifest_header:
                    if not 1 <= int(declared[1]) <= limit:
                        raise ValueError("Research chunks exceed the decoded size limit")
                    physical_limit = min(MAX_ARTIFACT_BYTES, limit + overhead)
                else:
                    physical_limit = limit
                if len(prefix) > physical_limit:
                    raise ValueError("Research chunks exceed the decoded size limit")
                # Regular local/gzip reads return short only at EOF. Avoid a
                # limit-sized allocation for already complete small evidence.
                if len(prefix) < prefix_size:
                    raw = prefix
                else:
                    buffered = bytearray(prefix)
                    while len(buffered) <= physical_limit:
                        part = stream.read(min(64 * 1024, physical_limit + 1 - len(buffered)))
                        if not part:
                            break
                        buffered.extend(part)
                    raw = bytes(buffered)
                if len(raw) > physical_limit:
                    raise ValueError("Research chunks exceed the decoded size limit")
    except (OSError, EOFError) as exc:
        raise ValueError("Saved evidence is missing or damaged") from exc
    if len(raw) > MAX_ARTIFACT_BYTES:
        raise ValueError("Saved evidence integrity check failed")
    try:
        value = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("Saved evidence integrity check failed") from exc
    if hashlib.sha256(raw).hexdigest() == digest:
        if len(raw) > limit:
            raise ValueError("Research chunks exceed the decoded size limit")
        return value, None, len(raw)
    if (
        not isinstance(value, dict)
        or set(value) != {"format", "logical_sha256", "decoded_bytes", "tree"}
        or value["format"] != CHUNK_FORMAT
        or value["logical_sha256"] != digest
        or type(value["decoded_bytes"]) is not int
        or not 1 <= value["decoded_bytes"] <= limit
    ):
        raise ValueError("Saved evidence integrity check failed")
    return None, value, len(raw)


def artifact_dependencies(store, digest):
    """Physical dependencies, also required by backup and orphan collection."""
    _, manifest, _ = _artifact_content(store, digest)
    if manifest is None:
        return set()
    pending, found, nodes = [(manifest["tree"], 0)], set(), 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if depth > 32 or nodes > MAX_ARTIFACT_NODES or not isinstance(item, dict) or len(item) != 1:
            raise ValueError("Invalid research chunk structure")
        key, child = next(iter(item.items()))
        if key == "artifact":
            if not isinstance(child, str) or not re.fullmatch(r"[a-f0-9]{64}", child):
                raise ValueError("Invalid research chunk reference")
            found.add(child)
        elif key == "object" and isinstance(child, dict):
            pending.extend((v, depth + 1) for v in child.values())
        elif key in ("array", "lists", "dicts") and isinstance(child, list):
            pending.extend((v, depth + 1) for v in child)
        elif key != "value":
            raise ValueError("Invalid research chunk structure")
    return found


def read_artifact(store, digest, *, max_bytes=None):
    """Read exact evidence, optionally admitting a smaller logical JSON payload.

    A caller limit also bounds decompression and cumulative chunk expansion.
    Bounded mode admits native manifest metadata within a 2 KiB preamble; the
    default continues accepting the historical reader's full manifest layout.
    """
    if max_bytes is not None and (
        type(max_bytes) is not int or not 1 <= max_bytes <= MAX_ARTIFACT_BYTES
    ):
        raise ValueError("Artifact byte limit must be a positive integer within the research limit")
    limit = MAX_ARTIFACT_BYTES if max_bytes is None else max_bytes
    node_allowance = MAX_ARTIFACT_NODES if max_bytes is None else min(MAX_ARTIFACT_NODES, limit)
    remaining = limit + 4 * node_allowance
    nodes = 0
    active = set()

    def read(identifier, depth=0):
        nonlocal remaining, nodes
        if not isinstance(identifier, str) or not re.fullmatch(r"[a-f0-9]{64}", identifier):
            raise ValueError("Invalid research chunk reference")
        if identifier in active or depth > 33:
            raise ValueError("Cyclic or overly nested research chunks")
        active.add(identifier)
        try:
            if max_bytes is not None and remaining <= 0:
                raise ValueError("Research chunks exceed the decoded size limit")
            value, manifest, size = _artifact_content(
                store, identifier, max_bytes=None if max_bytes is None else min(limit, remaining)
            )
            if manifest is None:
                remaining -= size
                if remaining < 0:
                    raise ValueError("Research chunks exceed the decoded size limit")
                return value
            if depth == 0:
                remaining = min(remaining, manifest["decoded_bytes"] + 4 * node_allowance)

            def expand(item, level):
                nonlocal nodes, remaining
                nodes += 1
                if (
                    level > 32
                    or nodes > MAX_ARTIFACT_NODES
                    or not isinstance(item, dict)
                    or len(item) != 1
                ):
                    raise ValueError("Invalid research chunk structure")
                key, child = next(iter(item.items()))
                if key == "value":
                    remaining -= len(encoded(child))
                    if remaining < 0:
                        raise ValueError("Research chunks exceed the decoded size limit")
                    return child
                if key == "artifact":
                    return read(child, level + 1)
                if key == "object" and isinstance(child, dict):
                    return {k: expand(v, level + 1) for k, v in child.items()}
                if key in ("array", "lists", "dicts") and isinstance(child, list):
                    result = {} if key == "dicts" else []
                    for part in child:
                        decoded = expand(part, level + 1)
                        if key == "array":
                            result.append(decoded)
                        elif key == "lists" and isinstance(decoded, list):
                            result.extend(decoded)
                        elif (
                            key == "dicts"
                            and isinstance(decoded, dict)
                            and not result.keys() & decoded.keys()
                        ):
                            result.update(decoded)
                        else:
                            raise ValueError("Invalid research chunk collection")
                    return result
                raise ValueError("Invalid research chunk structure")

            value = expand(manifest["tree"], depth + 1)
            raw = encoded(value)
            if (
                len(raw) > limit
                or len(raw) != manifest["decoded_bytes"]
                or hashlib.sha256(raw).hexdigest() != identifier
            ):
                raise ValueError("Saved evidence integrity check failed")
            return value
        finally:
            active.remove(identifier)

    return read(digest)


def source_for(store, owner, source_id):
    with store.sessions() as db:
        source = db.get(ResearchSource, source_id)
        if source is None or source.owner != owner:
            raise LookupError("Source not found")
        return read_artifact(store, source.artifact)


def compact_source_receipt(receipt):
    """Keep intake/drafts small; exact per-bar lineage stays in hashed inputs."""
    provenance = dict(receipt["provenance"])
    for key in ("source_receipts", "symbol_identities", "missing_minutes"):
        if key in provenance:
            provenance[key + "_count"] = len(provenance.pop(key))
    provenance["lineage_detail"] = (
        "Complete per-bar identity and archive receipts are retained in the exact evidence export"
    )
    coverage = {key: value for key, value in receipt["coverage"].items() if key != "provenance"}
    if isinstance(coverage.get("symbols"), list):
        summaries = []
        for symbol in coverage["symbols"]:
            row = dict(symbol)
            for key, value in symbol.items():
                if isinstance(value, list):
                    row.setdefault(key + "_count", len(value))
                    row[key] = value[:10]
                    if len(value) > 10:
                        row[key + "_detail"] = "First 10 shown; full list retained in exact export"
            summaries.append(row)
        coverage["symbols"] = summaries
    return {**receipt, "provenance": provenance, "coverage": coverage}


def create_source(
    store, owner, raw, kind, requirements=None, *, defer_preparation=False, filename=None
):
    from research.data import fixture_snapshot
    from research.signals import normalize_csv

    normalized = normalize_csv(raw)
    # New source metadata only: existing immutable sources remain untouched.
    # Both identities are required before a picker can group equivalent inputs.
    normalized["receipt"]["original_csv_sha256"] = hashlib.sha256(raw).hexdigest()
    normalized["receipt"]["signals_sha256"] = hashlib.sha256(
        encoded(normalized["signals"])
    ).hexdigest()
    if isinstance(filename, str):
        import unicodedata

        basename = filename.replace("\\", "/").rsplit("/", 1)[-1]
        basename = "".join(c for c in basename if not unicodedata.category(c).startswith("C"))
        basename = basename.strip(" .")[:120].rstrip()
        if basename:
            normalized["receipt"]["filename"] = basename
    if requirements is not None:
        from research.connectors.registry import validate_capabilities
        from research.requirements import normalize_request

        requirements = normalize_request(requirements)[0]
        requirements["specification"] = validate_capabilities(
            requirements["kind"],
            requirements["specification"],
            requirements["config"],
            signals=normalized["signals"],
        )
    if kind == "fixture":
        snapshot = fixture_snapshot(normalized["signals"])
    elif kind in ("public", "broker", "historify"):
        snapshot = {
            "sessions": [],
            "bars": {},
            "provenance": {
                "provider": "public-evidence-import"
                if kind == "public"
                else "queued-openalgo-history",
                "synthetic": False,
                **(
                    {
                        "acquisition_mode": "stored_only"
                        if kind == "historify"
                        else "stored_then_broker"
                    }
                    if kind != "public"
                    else {}
                ),
            },
            "coverage": {
                "status": "preparing",
                "warnings": [],
            },
        }
    else:
        raise ValueError(
            "Choose OpenAlgo history, public evidence, a synthetic demo or stored prices only"
        )
    evidence = {
        **normalized,
        "snapshot": snapshot,
        "original_csv": raw.decode("utf-8-sig"),
        "original_csv_base64": base64.b64encode(raw).decode("ascii"),
        "original_csv_sha256": hashlib.sha256(raw).hexdigest(),
    }
    if requirements is not None or any(signal.get("timestamp") for signal in normalized["signals"]):
        from research.requirements import VERSION, normalize_request, select_interval

        evidence["data_request"] = normalize_request(requirements)[0]
        evidence["data_source_kind"] = kind
        if kind in {"broker", "historify"}:
            interval = select_interval(normalized["signals"], evidence["data_request"])
            snapshot["provenance"].update(
                interval=interval,
                requirements_version=VERSION,
                native_price_policy="openalgo-native-history-v1",
            )
            if interval == "1m":
                snapshot["provenance"]["temporal_version"] = "minute-open-v1"
    digest = save_artifact(store, evidence)
    source_id = hashlib.sha256((owner + ":" + digest).encode()).hexdigest()[:32]
    receipt = compact_source_receipt(
        {
            "id": source_id,
            "receipt": normalized["receipt"],
            "coverage": snapshot["coverage"],
            "provenance": snapshot["provenance"],
        }
    )
    with store.sessions.begin() as db:
        write_guard(db)
        if db.get(ResearchSource, source_id) is None:
            db.add(
                ResearchSource(id=source_id, owner=owner, artifact=digest, created_at=time.time())
            )
            db.add(ResearchSourceReceipt(source_id=source_id, receipt=encoded(receipt).decode()))
    if kind in ("public", "broker", "historify") and not defer_preparation:
        receipt["preparation_job"] = submit(
            store,
            owner,
            source_id,
            {},
            request_id="prepare-" + source_id,
            kind="prepare" if kind == "public" else "acquire",
            specification={"provider": "public" if kind == "public" else "openalgo"},
        )
        with store.sessions() as db:
            latest = db.scalar(
                select(ResearchAttempt)
                .where(ResearchAttempt.root_job_id == receipt["preparation_job"]["id"])
                .order_by(ResearchAttempt.created_at.desc(), ResearchAttempt.job_id.desc())
                .limit(1)
            )
            if latest:
                receipt["preparation_job"] = job_receipt(store, db.get(ResearchJob, latest.job_id))
    return receipt


def submit(
    store,
    owner,
    source_id,
    config,
    request_id=None,
    kind="backtest",
    specification=None,
    previous_attempt_id=None,
):
    from research.connectors.registry import (
        policy_for_request,
        validate_capabilities,
        validate_specification,
    )
    from research.engine import policy_for_snapshot, validate_config, validate_snapshot

    evidence = source_for(store, owner, source_id)
    config = validate_config(config)
    if kind == "portfolio_analysis":
        from services.research_analysis import validate_request

        specification = validate_request(store, owner, source_id, specification)
    elif kind in ("portfolio_backtest", "portfolio_optimize"):
        from services.research_portfolio import validate_submission

        specification = validate_submission(evidence, kind, specification)
    elif kind in ("prepare", "acquire"):
        if (
            specification
            not in (
                [{"provider": "public"}]
                if kind == "prepare"
                else [{"provider": "fyers"}, {"provider": "openalgo"}]
            )
            or evidence["snapshot"].get("coverage", {}).get("status") != "preparing"
        ):
            raise ValueError("Invalid data preparation request")
    elif kind == "evidence_update":
        from datetime import date

        if not isinstance(specification, dict) or set(specification) != {"end_date"}:
            raise ValueError("An official evidence update requires only end_date")
        try:
            requested = date.fromisoformat(specification["end_date"])
        except (ValueError, TypeError):
            raise ValueError("Use a valid end date for official evidence") from None
        if requested > date.today():
            raise ValueError("Official evidence cannot be requested for a future date")
    else:
        specification = validate_capabilities(
            kind, specification or {}, config, signals=evidence["signals"]
        )
        if data_preparation_needed(store, evidence, config, kind, specification or {}):
            raise ValueError(
                "The settings need additional OpenAlgo prices. Review this setup to prepare them automatically."
            )
        validate_snapshot(evidence["snapshot"])
        specification = validate_specification(kind, specification or {}, config, evidence)
        validate_follow_up(store, owner, source_id, config, kind, specification)
    request_id = request_id or uuid.uuid4().hex
    if not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,128}", request_id):
        raise ValueError("request_id must contain 8–128 letters, numbers, underscores or hyphens")
    identity = hashlib.sha256(
        encoded(
            {
                "source_id": source_id,
                "config": config,
                "kind": kind,
                "specification": specification,
                "policy_version": policy_for_request(evidence["snapshot"], specification),
                **({"previous_attempt_id": previous_attempt_id} if previous_attempt_id else {}),
            }
        )
    ).hexdigest()
    now = time.time()
    with store.sessions.begin() as db:
        # Acquire the SQLite write reservation before counting admission slots.
        write_guard(db)
        previous = db.get(ResearchRequest, (owner, request_id))
        if previous:
            if previous.payload_hash != identity:
                raise ValueError(
                    "This request_id was already used with different inputs; create a new request"
                )
            return job_receipt(store, db.get(ResearchJob, previous.job_id))
        prior_attempt = None
        if previous_attempt_id:
            prior = db.get(ResearchJob, previous_attempt_id)
            if not prior or prior.owner != owner or prior.status in ACTIVE:
                raise ValueError("A new attempt requires an owner-visible terminal run")
            prior_attempt = db.get(ResearchAttempt, previous_attempt_id)
        count = db.scalar(
            select(func.count()).select_from(ResearchJob).where(ResearchJob.status.in_(ACTIVE))
        )
        if count >= 4:
            raise ValueError("Research queue is full (four active or pending jobs)")
        job = ResearchJob(
            id=uuid.uuid4().hex,
            owner=owner,
            source_id=source_id,
            config=encoded(config).decode(),
            status="queued",
            progress=0,
            created_at=now,
            updated_at=now,
        )
        db.add(job)
        if previous_attempt_id:
            db.add(
                ResearchAttempt(
                    job_id=job.id,
                    previous_job_id=previous_attempt_id,
                    root_job_id=prior_attempt.root_job_id if prior_attempt else previous_attempt_id,
                    created_at=now,
                )
            )
        db.add(ResearchRequest(owner=owner, token=request_id, payload_hash=identity, job_id=job.id))
        db.add(
            ResearchExperiment(
                job_id=job.id,
                kind=kind,
                specification=encoded(specification).decode(),
                identity=identity,
                counts="{}",
                parent_job_id=specification.get("parent_job_id")
                if kind in ("optimize", "portfolio_analysis")
                else None,
            )
        )
    return job_receipt(store, job)


def retry_attempt(store, owner, job_id, request_id):
    if not request_id:
        raise ValueError("A new attempt requires a request identity for safe retries")
    prior = get_job(store, owner, job_id)
    with store.sessions() as db:
        experiment = db.get(ResearchExperiment, job_id)
        kind = experiment.kind if experiment else "backtest"
        specification = json.loads(experiment.specification) if experiment else {}
    if kind in ("prepare", "acquire") and prior.status == "completed":
        raise ValueError("This source is already prepared; reuse the saved source")
    if kind == "optimize" and not specification.get("parent_job_id"):
        specification.pop("experiment_version", None)
    return submit(
        store,
        owner,
        prior.source_id,
        json.loads(prior.config),
        request_id=request_id,
        kind=kind,
        specification=specification,
        previous_attempt_id=job_id,
    )


def list_sources(store, owner):
    with store.sessions() as db:
        sources = db.scalars(
            select(ResearchSource)
            .where(ResearchSource.owner == owner)
            .order_by(ResearchSource.created_at.desc())
            .limit(100)
        ).all()
    receipts = []
    for source in sources:
        with store.sessions() as db:
            cached = db.get(ResearchSourceReceipt, source.id)
        if cached:
            receipt = compact_source_receipt(json.loads(cached.receipt))
            if receipt["coverage"].get("status") != "preparing":
                receipts.append(receipt)
            continue
        evidence = read_artifact(store, source.artifact)
        if evidence["snapshot"].get("coverage", {}).get("status") == "preparing":
            continue
        receipts.append(
            {
                "id": source.id,
                "receipt": evidence["receipt"],
                "coverage": evidence["snapshot"]["coverage"],
                "provenance": evidence["snapshot"]["provenance"],
            }
        )
    return [compact_source_receipt(receipt) for receipt in receipts]


def source_receipt(store, owner, source_id):
    with store.sessions() as db:
        source = db.get(ResearchSource, source_id)
        if source is None or source.owner != owner:
            raise LookupError("Source not found")
        cached = db.get(ResearchSourceReceipt, source_id)
        if cached:
            return compact_source_receipt(json.loads(cached.receipt))
        evidence = read_artifact(store, source.artifact)
    return compact_source_receipt(
        {
            "id": source_id,
            "receipt": evidence["receipt"],
            "coverage": evidence["snapshot"]["coverage"],
            "provenance": evidence["snapshot"]["provenance"],
        }
    )


def prepare_source(store, owner, evidence, progress=None, *, publish=True):
    from research.evidence_import import public_snapshot

    directory = os.getenv("RESEARCH_PUBLIC_EVIDENCE_DIR")
    if not directory:
        raise ValueError(
            "No public evidence bundle configured; set RESEARCH_PUBLIC_EVIDENCE_DIR to the reviewed public seeds directory"
        )
    snapshot = public_snapshot(
        evidence["signals"],
        directory,
        progress=progress,
        extension_dir=os.getenv("RESEARCH_PUBLIC_EXTENSION_DIR"),
    )
    prepared = {**evidence, "snapshot": snapshot}
    return register_source(store, owner, prepared, publish=publish)


def register_source(store, owner, prepared, *, publish=True):
    snapshot = prepared["snapshot"]
    digest = save_artifact(store, prepared)
    source_id = hashlib.sha256((owner + ":" + digest).encode()).hexdigest()[:32]
    details = dict(prepared["receipt"])
    csv_hash = prepared.get("original_csv_sha256")
    if isinstance(csv_hash, str) and re.fullmatch(r"[a-f0-9]{64}", csv_hash):
        details["original_csv_sha256"] = csv_hash
        details["signals_sha256"] = hashlib.sha256(encoded(prepared["signals"])).hexdigest()
    else:
        details.pop("original_csv_sha256", None)
        details.pop("signals_sha256", None)
    receipt = compact_source_receipt(
        {
            "id": source_id,
            "receipt": details,
            "coverage": snapshot["coverage"],
            "provenance": snapshot["provenance"],
        }
    )
    if not publish:
        return prepared, receipt
    with store.sessions.begin() as db:
        write_guard(db)
        if db.get(ResearchSource, source_id) is None:
            db.add(
                ResearchSource(id=source_id, owner=owner, artifact=digest, created_at=time.time())
            )
            db.add(ResearchSourceReceipt(source_id=source_id, receipt=encoded(receipt).decode()))
    return prepared, receipt


def validate_follow_up(store, owner, source_id, config, kind, spec):
    """Previously tested counts must come from immutable, owner-visible evidence."""
    from research.engine import policy_for_snapshot

    if kind != "optimize":
        if kind == "research" and (
            spec.get("search", {}).get("exclude_indices")
            or spec.get("search", {}).get("parent_job_id")
        ):
            raise ValueError(
                "Earlier-only selection must start a fresh search for each training window"
            )
        return
    parent_id = spec.get("parent_job_id")
    if not parent_id:
        if spec.get("exclude_indices"):
            raise ValueError("Previously tested settings require a completed parent search")
        return
    with store.sessions() as db:
        parent = db.get(ResearchJob, parent_id)
        experiment = db.get(ResearchExperiment, parent_id)
        if (
            not parent
            or parent.owner != owner
            or parent.status != "completed"
            or not experiment
            or experiment.kind != "optimize"
        ):
            raise ValueError("Completed parent search not found")
        if parent.source_id != source_id or json.loads(parent.config) != config:
            raise ValueError("Follow-up must preserve the parent source and base setup")
        parent_spec = json.loads(experiment.specification)
        bundle = read_artifact(store, parent.result_artifact)
    parent_inputs = (
        read_artifact(store, bundle["inputs_artifact"])
        if "inputs_artifact" in bundle
        else bundle["inputs"]
    )
    if bundle["result"]["policy_version"] != policy_for_snapshot(parent_inputs["snapshot"]):
        raise ValueError("Parent execution policy changed; start a fresh search")
    for key in (
        "axes",
        "mode_strategies",
        "include_trailing_off",
        "rank_by",
        "trailing_choices",
        "experiment_version",
    ):
        if spec.get(key) != parent_spec.get(key):
            raise ValueError("Follow-up must preserve the parent search boundaries and ranking")
    indices = set(parent_spec.get("exclude_indices", []))
    indices.update(row["grid_index"] for row in bundle["result"]["experiment"]["rows"])
    if spec["exclude_indices"] != sorted(indices):
        raise ValueError("Previously tested settings do not match the saved parent evidence")


def data_preparation_needed(store, evidence, config, kind, specification):
    from research.requirements import build_plan, covers_plan, select_interval

    snapshot = evidence["snapshot"]
    # Explicit daily demo/public evidence and exact legacy reports remain reusable.
    native = bool(evidence.get("data_request")) and bool(evidence.get("reference_artifact"))
    timed = (
        select_interval(
            evidence["signals"], {"config": config, "kind": kind, "specification": specification}
        )
        == "1m"
    )
    if not native and not timed:
        return False
    if snapshot.get("provenance", {}).get("synthetic"):
        if timed:
            raise ValueError("Timed setups require OpenAlgo price history")
        return False
    reference_id = evidence.get("reference_artifact")
    reference = read_artifact(store, reference_id) if reference_id else snapshot
    plan = build_plan(
        evidence["signals"],
        {"config": config, "kind": kind, "specification": specification},
        reference,
    )
    return not covers_plan(snapshot, plan)


def preflight(store, owner, source_id, config, kind, specification):
    from research.connectors.registry import (
        policy_for_request,
        split_specification,
        validate_capabilities,
        validate_specification,
    )
    from research.engine import policy_for_snapshot, validate_config, validate_snapshot
    from research.experiments import research_windows, search_preflight

    evidence = source_for(store, owner, source_id)
    config = validate_config(config)
    specification = validate_capabilities(kind, specification, config, signals=evidence["signals"])
    if data_preparation_needed(store, evidence, config, kind, specification):
        raw = base64.b64decode(evidence["original_csv_base64"])
        prepared = create_source(
            store,
            owner,
            raw,
            "historify" if evidence.get("data_source_kind") == "historify" else "broker",
            {"config": config, "kind": kind, "specification": specification},
        )
        return {"status": "preparing", "preparation_job": prepared["preparation_job"]}
    validate_snapshot(evidence["snapshot"])
    spec = validate_specification(kind, specification, config, evidence)
    validate_follow_up(store, owner, source_id, config, kind, spec)
    if kind == "optimize":
        execution, search_spec = split_specification(spec)
        return {
            **search_preflight(search_spec, config),
            "config": config,
            "policy_version": policy_for_request(evidence["snapshot"], spec),
            **({"specification": spec, "execution": execution} if execution else {}),
        }
    if kind == "research":
        return {
            "config": config,
            "policy_version": policy_for_snapshot(evidence["snapshot"]),
            "specification": spec,
            "windows": research_windows(evidence["signals"], evidence["snapshot"], spec),
            "planned_evaluations": spec["folds"]
            * (spec.get("search", {}).get("budget", 0) + 1 + len(spec["variants"])),
            "interpretation": "Possible entries are upper bounds before trigger, coverage and cash checks; folds use fresh capital",
        }
    return {
        "config": config,
        "specification": spec,
        "policy_version": policy_for_request(evidence["snapshot"], spec),
        "planned_evaluations": 1 + len(spec.get("variants", [])),
    }


def list_jobs(store, owner, *, page_size=30, cursor=None, query="", kind=None, status=None):
    try:
        page_size = int(page_size)
    except (ValueError, TypeError):
        raise ValueError("Page size must be an integer") from None
    if not 1 <= page_size <= 100:
        raise ValueError("Page size must be between 1 and 100")
    if not isinstance(query, str) or len(query) > 120:
        raise ValueError("Search must be at most 120 characters")
    statement = (
        select(ResearchJob)
        .outerjoin(ResearchExperiment, ResearchExperiment.job_id == ResearchJob.id)
        .outerjoin(ResearchSourceReceipt, ResearchSourceReceipt.source_id == ResearchJob.source_id)
        .where(ResearchJob.owner == owner)
    )
    if kind:
        statement = statement.where(ResearchExperiment.kind == kind)
    if status:
        statement = statement.where(ResearchJob.status == status)
    if query:
        term = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        statement = statement.where(
            or_(
                ResearchJob.id.like(term, escape="\\"),
                ResearchJob.config.like(term, escape="\\"),
                ResearchSourceReceipt.receipt.like(term, escape="\\"),
            )
        )
    if cursor:
        try:
            created, identity = json.loads(base64.urlsafe_b64decode(cursor.encode()))
            if not isinstance(created, (int, float)) or not re.fullmatch(r"[a-f0-9]{32}", identity):
                raise ValueError()
        except Exception:
            raise ValueError("Invalid saved-run cursor") from None
        statement = statement.where(
            or_(
                ResearchJob.created_at < created,
                (ResearchJob.created_at == created) & (ResearchJob.id < identity),
            )
        )
    with store.sessions() as db:
        rows = db.scalars(
            statement.order_by(ResearchJob.created_at.desc(), ResearchJob.id.desc()).limit(
                page_size + 1
            )
        ).all()
    selected = rows[:page_size]
    return {
        "items": [job_receipt(store, row) for row in selected],
        "next_cursor": base64.urlsafe_b64encode(
            encoded([selected[-1].created_at, selected[-1].id])
        ).decode()
        if len(rows) > page_size
        else None,
    }


def _pausable(job, experiment):
    """Cheap capability hint from the last atomically published checkpoint metadata."""
    validation = (
        json.loads(experiment.specification).get("portfolio", {}).get("validation")
        if experiment
        else None
    )
    return bool(
        experiment
        and experiment.kind == "portfolio_optimize"
        and experiment.checkpoint
        and job.status in ("queued", "running")
        and json.loads(experiment.counts).get("stage") in ("backtest", "optimization")
        and (not validation or validation.get("mode", "evaluate") == "reserve")
    )


def job_receipt(store, job, include_result=False, *, experiment_id=None):
    value = {
        key: getattr(job, key)
        for key in ("id", "source_id", "status", "progress", "created_at", "updated_at", "error")
    }
    value["config"] = json.loads(job.config)
    value["evidence_id"] = job.result_artifact
    with store.sessions() as db:
        experiment = db.get(ResearchExperiment, job.id)
        attempt = db.get(ResearchAttempt, job.id)
        cached_source = db.get(ResearchSourceReceipt, job.source_id)
        cached_receipt = json.loads(cached_source.receipt) if cached_source else {}
        source_summary = cached_receipt.get("receipt", {})
        value["source_summary"] = source_summary
        value["previous_attempt_id"] = attempt.previous_job_id if attempt else None
        value.update(
            kind=experiment.kind if experiment else "backtest",
            specification=json.loads(experiment.specification) if experiment else {},
            counts=json.loads(experiment.counts) if experiment else {},
            pausable=_pausable(job, experiment),
        )
        from services.research_recovery import assessment

        value["failure"], value["recovery"] = assessment(store, job, experiment)
        value["resumable"] = value["recovery"]["status"] == "available"
        if experiment and experiment.kind in ("portfolio_backtest", "portfolio_optimize"):
            from research.result_descriptor import display_result
            from services.research_activity import initial_activity
            from services.research_result_identity import display_links

            descriptor_args = {
                "kind": experiment.kind,
                "evidence_id": job.result_artifact,
                "calculation_id": experiment.identity,
                "specification": value["specification"],
                "source_receipt": cached_receipt,
                **display_links(db, job, experiment_id=experiment_id),
            }
            value["display"] = display_result(
                **descriptor_args, recorded=value["counts"].get("result_display")
            )

            activity = value["counts"].get("activity")
            if activity:
                value["activity"] = activity
            elif job.status == "queued" and not experiment.checkpoint:
                value["activity"] = initial_activity(
                    source_summary, value["specification"].get("portfolio", {}), job.created_at
                )
        queue_priority = case((ResearchExperiment.kind == "portfolio_analysis", 1), else_=0)
        current_priority = 1 if experiment and experiment.kind == "portfolio_analysis" else 0
        value["queue_position"] = (
            db.scalar(
                select(func.count())
                .select_from(ResearchJob)
                .outerjoin(ResearchExperiment, ResearchExperiment.job_id == ResearchJob.id)
                .where(
                    ResearchJob.status == "queued",
                    or_(
                        queue_priority < current_priority,
                        (queue_priority == current_priority)
                        & or_(
                            ResearchJob.updated_at < job.updated_at,
                            (ResearchJob.updated_at == job.updated_at)
                            & (ResearchJob.created_at < job.created_at),
                            (ResearchJob.updated_at == job.updated_at)
                            & (ResearchJob.created_at == job.created_at)
                            & (ResearchJob.id <= job.id),
                        ),
                    ),
                )
            )
            if job.status == "queued"
            else None
        )
    value["title"] = " · ".join(
        str(part)
        for part in (
            {
                "backtest": "Fixed backtest",
                "optimize": "Parameter search",
                "research": "Later-period research",
                "sensitivity": "Sensitivity check",
                "prepare": "Public price preparation",
                "acquire": "Broker price download",
                "evidence_update": "Official evidence update",
                "portfolio_backtest": "Portfolio backtest",
                "portfolio_prepare": "Background price preparation",
                "portfolio_optimize": "Portfolio optimization",
            }.get(value["kind"], value["kind"]),
            source_summary.get("date_from"),
            source_summary.get("date_to"),
            value["config"].get("mode"),
        )
        if part
    )
    if include_result and job.status == "completed":
        from services.research_analysis import saved_overlay
        from services.research_result_presentation import present_result

        bundle = read_artifact(store, job.result_artifact)
        result = bundle["result"]
        if value.get("kind") in ("portfolio_backtest", "portfolio_optimize"):
            from research.report_contract import present_report
            from research.result_descriptor import recorded_result

            # The report is already loaded for this explicit opening. Old reports
            # gain truthful presentation without a hidden list backfill or rewrite.
            value["display"] = display_result(
                **descriptor_args,
                recorded=recorded_result(
                    result,
                    job_id=job.id,
                    result_artifact=job.result_artifact,
                    inputs_artifact=bundle.get("inputs_artifact"),
                ),
            )

            result = saved_overlay(store, job, result)
            result = present_report(
                result,
                job_id=job.id,
                result_artifact=job.result_artifact,
                inputs_artifact=bundle.get("inputs_artifact"),
            )
        value["result"] = present_result(result)
    return value


def resume(store, owner, job_id, *, timed_resume=None):
    from research.connectors.registry import policy_for_request, validate_capabilities
    from services.research_candidates import guard_resume
    from services.research_journey import deadline_elapsed, timed_root

    job = get_job(store, owner, job_id)
    evidence = source_for(store, owner, job.source_id)
    with store.sessions() as db:
        saved_experiment = db.get(ResearchExperiment, job_id)
    from services.research_recovery import assessment

    _, recovery = assessment(store, job, saved_experiment)
    if job.status not in ACTIVE and recovery["status"] != "available":
        raise ValueError(recovery["message"])
    saved_spec = json.loads(saved_experiment.specification) if saved_experiment else {}
    if saved_experiment and saved_experiment.kind in ("portfolio_backtest", "portfolio_optimize"):
        from services.research_portfolio import validate_submission

        validate_submission(evidence, saved_experiment.kind, saved_spec)
    elif saved_spec.get("execution"):
        validate_capabilities(
            saved_experiment.kind, saved_spec, json.loads(job.config), evidence["signals"]
        )
    policy = policy_for_request(evidence["snapshot"], saved_spec)
    with store.sessions.begin() as db:
        write_guard(db)
        guard_resume(db, owner, job_id)
        current = db.get(ResearchJob, job_id)
        experiment = db.get(ResearchExperiment, job_id)
        if current.status in ACTIVE:
            if timed_resume is not None:
                timed_resume(db)
            return job_receipt(store, current)
        if (
            current.status not in ("interrupted", "failed", "cancelled", "paused")
            or not experiment
            or not experiment.checkpoint
        ):
            raise ValueError("This run has no resumable checkpoint")
        # Recheck under the transition fence; a concurrent failure publication
        # cannot turn an incompatible stopped checkpoint into queued work.
        _, recovery = assessment(store, current, experiment)
        if recovery["status"] != "available":
            raise ValueError(recovery["message"])
        checkpoint = read_artifact(store, experiment.checkpoint)
        if (
            checkpoint["identity"] != experiment.identity
            or checkpoint.get("policy_version") != policy
        ):
            raise ValueError("Checkpoint identity does not match this experiment")
        count = db.scalar(
            select(func.count()).select_from(ResearchJob).where(ResearchJob.status.in_(ACTIVE))
        )
        if count >= 4:
            raise ValueError("Research queue is full")
        timed_journey, deadline = timed_root(db, current)
        if timed_journey and timed_resume is None and (
            timed_journey.phase == "time_paused" or deadline_elapsed(deadline)
        ):
            raise ValueError("Resume this timed study from its research plan")
        if timed_resume is not None:
            timed_resume(db)
        current.status, current.error, current.worker, current.updated_at = (
            "queued",
            None,
            None,
            time.time(),
        )
        counts = json.loads(experiment.counts)
        counts.pop("failure", None)
        experiment.counts = encoded(counts).decode()
    return job_receipt(store, get_job(store, owner, job_id))


def get_job(store, owner, job_id):
    with store.sessions() as db:
        job = db.get(ResearchJob, job_id)
        if job is None or job.owner != owner:
            raise LookupError("Run not found")
        return job


def cancel(store, owner, job_id):
    get_job(store, owner, job_id)
    with store.sessions.begin() as db:
        db.execute(
            update(ResearchJob)
            .where(ResearchJob.id == job_id, ResearchJob.status.in_(("queued", "paused")))
            .values(status="cancelled", updated_at=time.time())
        )
        db.execute(
            update(ResearchJob)
            .where(ResearchJob.id == job_id, ResearchJob.status.in_(("running", "pausing")))
            .values(status="cancelling", updated_at=time.time())
        )
    return job_receipt(store, get_job(store, owner, job_id))


def pause(store, owner, job_id):
    """Request a pause only after optimization has retained its calculation inputs.

    The worker finishes the admitted proposal and publishes its checkpoint before
    acknowledging a running pause. A queued resume already has a safe boundary.
    """
    with store.sessions.begin() as db:
        write_guard(db)
        job = db.get(ResearchJob, job_id)
        if job is None or job.owner != owner:
            raise LookupError("Run not found")
        experiment = db.get(ResearchExperiment, job_id)
        if experiment is None or experiment.kind != "portfolio_optimize":
            raise ValueError("Pause is available for optimization runs")
        if job.status not in ("queued", "running"):
            # Retried requests never restart a stopped/completed run or undo Stop.
            return job_receipt(store, job)
        if not _pausable(job, experiment):
            raise ValueError("This study cannot be paused at its current stage")
        saved = read_artifact(store, experiment.checkpoint)
        state = saved.get("state")
        if (
            saved.get("identity") != experiment.identity
            or not isinstance(state, dict)
            or state.get("phase") != "calculation"
            or not isinstance(state.get("inputs_artifact"), str)
        ):
            raise ValueError("Saved calculation inputs could not be verified")
        job.status = "paused" if job.status == "queued" else "pausing"
        job.error, job.updated_at = None, time.time()
    return job_receipt(store, get_job(store, owner, job_id))
