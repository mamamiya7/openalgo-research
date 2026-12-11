"""Build one versioned OpenAlgo Research source distribution. Does not publish or deploy.

Run with Python 3.12, Git, Node and npm installed. npm ci runs only in the staged
source tree, using its lockfile. No live application or broker service is started.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
import uuid
import zipfile
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

try:
    from tools.research_check import REQUIRED_RESEARCH_FILES, check, distribution
    from tools.research_install_smoke import validate_archive
except ModuleNotFoundError:  # Direct `python tools/research_release.py` invocation.
    from research_check import REQUIRED_RESEARCH_FILES, check, distribution
    from research_install_smoke import validate_archive

ROOT_FILES = set(
    """__init__.py .dockerignore .gitattributes .gitignore .sample.env app.py
benchmark_api.py Caddyfile CONTRIBUTING.md cors.py csp.py DOCKER_README.md
docker-build.bat docker-build.sh docker-compose.yaml Dockerfile extensions.py
INSTALL.md License.md limiter.py pyproject.toml README.md requirements-nginx.txt
requirements.txt SECURITY.md start.sh utils.py uv.lock CLAUDE.md AGENTS.md""".split()
)
ROOT_FILES.add(".github/workflows/research-distribution.yml")
AUTH_AUDIT_SOURCE = ".claude/skills/security-audit/audit.py"
ROOT_FILES.add(AUTH_AUDIT_SOURCE)
ROOT_FILES.update(
    {"Setup.cmd", "Start.cmd", "setup-research.sh", "start-research.sh", "START_HERE.html"}
)
SOURCE_DIRS = set(
    """blueprints broker database docs events examples frontend install
mcp okf openscript_host portfolio research restx_api sandbox scripts services sip strategies
subscribers test tools upgrade utils websocket_proxy""".split()
)
BUILTIN_MCP_CONNECTOR_FILES = {
    "mcp_connectors/nse/README.md",
    "mcp_connectors/nse/connector.json",
    "mcp_connectors/nse/fixtures/examples.json",
    "mcp_connectors/nse/fixtures/tools_list.json",
}
NEW_PREFIXES = (
    "openscript_host/",
    "research/",
    "docs/research/",
    "test/research/",
    "frontend/src/",
    "extensions/chartink/",
)
NEW_FILES = {
    AUTH_AUDIT_SOURCE,
    ".github/workflows/research-distribution.yml",
    "tools/research_release.py",
    "test/test_agent_research_toolkit.py",
    "tools/research_worker.py",
    "tools/research_dev.py",
    "blueprints/scanner_research.py",
    "database/research_db.py",
    "services/research_acquisition.py",
    "services/research_sources.py",
    "services/research_storage.py",
    "services/scanner_research_service.py",
    "services/scanner_research_worker.py",
    "tools/benchmark_scanner_research.py",
    "tools/research_evidence.py",
    "tools/research_storage.py",
    "upgrade/migrate_scanner_research.py",
} | REQUIRED_RESEARCH_FILES | BUILTIN_MCP_CONNECTOR_FILES
BLOCK_PARTS = {
    "node_modules",
    "__pycache__",
    ".git",
    ".venv",
    ".agent-native",
    ".research-runtime",
    "research_data",
    "workspace",
    "keys",
    "db",
    "log",
    "tmp",
    "data",
    "test-results",
    "playwright-report",
    "coverage",
    ".vite",
}
BLOCK_SUFFIXES = {
    ".db",
    ".sqlite",
    ".sqlite3",
    ".duckdb",
    ".log",
    ".key",
    ".pem",
    ".p12",
    ".pfx",
    ".pyc",
    ".parquet",
    ".feather",
    ".csv",
    ".zip",
    ".gz",
    ".tsbuildinfo",
}
FRONTEND_COMMANDS = ["npm ci --no-audit --no-fund", "npm run build"]
MAX_REUSE_ARCHIVE_BYTES = 2 * 1024**3
MAX_FRONTEND_ASSETS = 10000
MAX_FRONTEND_ASSET_BYTES = 64 * 1024**2
MAX_FRONTEND_TOTAL_BYTES = 512 * 1024**2


def frontend_inputs(files):
    """Include the entire staged frontend, not a guessed list of source extensions."""
    return {
        name: receipt
        for name, receipt in files.items()
        if name.startswith("frontend/") and not name.startswith("frontend/dist/")
    }


def validate_frontend_entrypoints(bundle, assets):
    """An internally consistent manifest must still contain its browser entrypoints."""

    class Entrypoints(HTMLParser):
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if tag == "script":
                reference = attrs.get("src")
            elif tag == "link" and attrs.get("rel") in ("stylesheet", "modulepreload"):
                reference = attrs.get("href")
            else:
                return
            if not reference:
                return
            parsed = urlsplit(reference)
            if parsed.scheme or parsed.netloc:
                return  # Existing external references are not local dist files.
            path = unquote(parsed.path).lstrip("/")
            if ".." in PurePosixPath(path).parts or "frontend/dist/" + path not in assets:
                raise ValueError("Frontend reuse browser entrypoint is missing")

    # index.html is tiny in this application; avoid decoding a large opaque asset.
    if bundle.getinfo("frontend/dist/index.html").file_size > 1024**2:
        raise ValueError("Frontend reuse index exceeds limits")
    parser = Entrypoints(convert_charrefs=True)
    parser.feed(bundle.read("frontend/dist/index.html").decode("utf-8"))
    parser.close()


def reuse_frontend(stage, source_hashes, archive):
    """Validate an immutable local release before copying only its bounded dist files."""
    archive = Path(archive).absolute()
    for ancestor in (archive, *archive.parents):
        if ancestor.is_symlink() or (hasattr(ancestor, "is_junction") and ancestor.is_junction()):
            raise ValueError("Frontend reuse archive must not contain links or junctions")
    if not archive.is_file() or archive.stat().st_size > MAX_REUSE_ARCHIVE_BYTES:
        raise ValueError("Frontend reuse requires a bounded regular release archive")
    with archive.open("rb") as raw:
        archive_hash = hashlib.file_digest(raw, "sha256").hexdigest()
        raw.seek(0)
        with zipfile.ZipFile(raw) as bundle:
            manifest = validate_archive(bundle)
            files = manifest["files"]
            assets = sorted(name for name in files if name.startswith("frontend/dist/"))
            for name in files:
                # Never extract source, credentials or arbitrary prior build output.
                check_name = (
                    "frontend/" + name.removeprefix("frontend/dist/")
                    if name.startswith("frontend/dist/")
                    else name
                )
                if not permitted(check_name):
                    raise ValueError(f"Unsafe source or asset in frontend reuse archive: {name}")
            previous_inputs = {
                name: value["sha256"] for name, value in frontend_inputs(files).items()
            }
            current_inputs = frontend_inputs(source_hashes)
            if not current_inputs or previous_inputs != current_inputs:
                raise ValueError("Frontend reuse inputs differ; rebuild the frontend")
            if not manifest.get("compatibility_check", {}).get("ok"):
                raise ValueError("Frontend reuse requires a qualified source build")
            prior = manifest.get("frontend_build", {})
            if not isinstance(prior, dict):
                raise ValueError("Frontend reuse build provenance is incomplete")
            if prior.get("mode") == "verified-reuse":
                original = prior.get("original_build", {})
            else:
                original = {
                    "commands": manifest.get("build"),
                    "toolchain": manifest.get("toolchain"),
                    "dependency_locks": manifest.get("dependency_locks"),
                    "base_commit": manifest.get("base_commit"),
                    "archive_sha256": archive_hash,
                }
            if not isinstance(original, dict):
                raise ValueError("Frontend reuse build provenance is incomplete")
            toolchain = original.get("toolchain")
            locks = original.get("dependency_locks")
            if (
                original.get("commands") != FRONTEND_COMMANDS
                or not isinstance(toolchain, dict)
                or any(
                    not isinstance(toolchain.get(name), str) or not toolchain[name]
                    for name in ("node", "npm")
                )
                or not isinstance(locks, dict)
                or locks.get("frontend/package-lock.json")
                != current_inputs.get("frontend/package-lock.json")
            ):
                raise ValueError("Frontend reuse build provenance is incomplete")
            if (
                not assets
                or len(assets) > MAX_FRONTEND_ASSETS
                or any(files[name]["bytes"] > MAX_FRONTEND_ASSET_BYTES for name in assets)
                or sum(files[name]["bytes"] for name in assets) > MAX_FRONTEND_TOTAL_BYTES
                or not any(name.endswith(".js") for name in assets)
            ):
                raise ValueError("Frontend reuse assets are incomplete or exceed limits")
            validate_frontend_entrypoints(bundle, set(assets))
            # All path, source, provenance, byte and hash validation precedes writes.
            for name in assets:
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                received, checksum = 0, hashlib.sha256()
                with bundle.open(name) as source, target.open("xb") as destination:
                    while chunk := source.read(1024 * 1024):
                        received += len(chunk)
                        if received > files[name]["bytes"]:
                            raise ValueError("Frontend reuse asset grew during copying")
                        checksum.update(chunk)
                        destination.write(chunk)
                if (
                    received != files[name]["bytes"]
                    or checksum.hexdigest() != files[name]["sha256"]
                ):
                    raise ValueError("Frontend reuse asset changed during copying")
        raw.seek(0)
        if hashlib.file_digest(raw, "sha256").hexdigest() != archive_hash:
            raise ValueError("Frontend reuse archive changed during validation")
    return {
        "mode": "verified-reuse",
        "source_archive_sha256": archive_hash,
        "source_release_version": manifest["release_version"],
        "source_base_commit": manifest.get("base_commit"),
        "input_hashes": current_inputs,
        "original_build": original,
    }


def run(command, cwd, log, timeout=1200):
    """Drain output to disk, bound runtime, and reap the process tree on failure."""
    with Path(log).open("wb") as output:
        options = (
            {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
            if os.name == "nt"
            else {"start_new_session": True}
        )
        with subprocess.Popen(
            command,
            cwd=cwd,
            stdout=output,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            **options,
        ) as child:
            try:
                code = child.wait(timeout=timeout)
            except BaseException:
                try:
                    if os.name == "nt":
                        subprocess.run(
                            ["taskkill", "/PID", str(child.pid), "/T", "/F"],
                            stdout=output,
                            stderr=output,
                            timeout=30,
                            check=False,
                        )
                    else:
                        os.killpg(child.pid, signal.SIGKILL)
                finally:
                    if child.poll() is None:
                        child.kill()
                    child.wait()
                raise
            if code:
                raise RuntimeError(f"Command failed ({code}); inspect {log}")


def git(root, *args):
    with tempfile.TemporaryDirectory(prefix="research-git-") as temp:
        output = Path(temp) / "git-output"
        run(["git", *args], root, output, timeout=60)
        if output.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("Git inventory exceeds review limit")
        return output.read_bytes()


def permitted(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name:
        return False
    # These exact source paths contain exchange metadata and Python code respectively.
    if name in {"data/qtyfreeze.csv", "utils/chart_sync/credentials.py"} or name in BUILTIN_MCP_CONNECTOR_FILES:
        return True
    if any(part.lower() in BLOCK_PARTS for part in path.parts):
        return False
    if name.startswith("frontend/dist/") or path.suffix.lower() in BLOCK_SUFFIXES:
        return False
    if any(part.lower().startswith((".env", "secrets", "credentials")) for part in path.parts):
        return False
    return (
        name in ROOT_FILES
        or (len(path.parts) > 1 and path.parts[0] in SOURCE_DIRS)
        or name.startswith("extensions/chartink/")
    )


def safe_file(root, name):
    path = root / name
    for ancestor in (path, *path.parents):
        if ancestor == root:
            break
        if ancestor.is_symlink() or (hasattr(ancestor, "is_junction") and ancestor.is_junction()):
            raise ValueError(f"Links cannot be packaged: {name}")
    if not path.resolve().is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Not a regular source file: {name}")
    return path


def inventory(root):
    tracked = set(git(root, "ls-files", "-z").decode().split("\0")) - {""}
    new = set(
        git(root, "ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
    ) - {""}
    selected = sorted(
        name
        for name in tracked | new
        if permitted(name)
        and (name in tracked or name.startswith(NEW_PREFIXES) or name in NEW_FILES)
        and (root / name).exists()
    )
    # --no-index applies ignore policy even to accidentally tracked runtime data.
    ignored = set(
        git(root, "ls-files", "--cached", "--ignored", "--exclude-standard", "-z")
        .decode()
        .split("\0")
    )
    return [name for name in selected if name not in ignored], tracked, new


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def build_frontend(stage, output):
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise RuntimeError("npm is required for the locked frontend build")
    run([npm, "ci", "--no-audit", "--no-fund"], stage / "frontend", output / "npm-ci.log")
    run([npm, "run", "build"], stage / "frontend", output / "frontend-build.log")
    node = shutil.which("node")
    versions = {}
    for name, command in (("npm", npm), ("node", node)):
        if not command:
            raise RuntimeError(f"{name} is required")
        log = output / f"{name}-version.log"
        run([command, "--version"], stage, log, timeout=30)
        versions[name] = log.read_text(encoding="utf-8").strip()
    return versions


def extended_windows_path(path):
    """Keep deep dependency paths addressable without changing the scoped target."""
    path = str(Path(path).absolute())
    if os.name != "nt" or path.startswith("\\\\?\\"):
        return path
    if path.startswith("\\\\"):
        return "\\\\?\\UNC\\" + path[2:]
    return "\\\\?\\" + path


def cleanup_staging(stage, output, *, cleanup=None):
    """Remove only this output's direct staging child, with bounded lock retries."""
    stage, output = Path(stage).absolute(), Path(output).resolve()
    delays = (0.25, 0.5, 1.0, 2.0)
    for attempt in range(len(delays) + 1):
        # Check again before every recursive attempt: a path may have been replaced.
        if (
            not stage.name.startswith("staging-")
            or stage.parent.resolve() != output
            or stage.resolve().parent != output
            or stage.is_symlink()
            or (hasattr(stage, "is_junction") and stage.is_junction())
        ):
            raise ValueError(f"Refusing cleanup outside the release staging directory: {stage}")
        try:
            if cleanup is None:
                shutil.rmtree(extended_windows_path(stage))
            else:
                cleanup()
            return
        except OSError as error:
            if not stage.exists():
                return
            if attempt == len(delays):
                raise RuntimeError(
                    f"Release staging cleanup failed after {attempt + 1} attempts; "
                    f"temporary files remain at {stage}"
                ) from error
            time.sleep(delays[attempt])


@contextmanager
def staging_directory(output):
    # Own cleanup explicitly: TemporaryDirectory's one-shot exit can fail while
    # Windows is releasing files in a large, just-built node_modules tree.
    # Disable implicit deletion so every attempt passes our path check. Explicit
    # cleanup retains the standard library's handling of read-only Windows files.
    output = Path(output).resolve()
    temporary = tempfile.TemporaryDirectory(
        prefix="staging-", dir=extended_windows_path(output), delete=False
    )
    # The owner retains the extended name for native read-only cleanup. Builders
    # and boundary validation use the ordinary absolute path to the same child.
    stage = output / Path(temporary.name).name
    try:
        yield stage
    except BaseException as original:
        try:
            cleanup_staging(stage, output, cleanup=temporary.cleanup)
        except Exception as cleanup_error:
            original.add_note(f"Release staging cleanup also failed: {cleanup_error}")
        raise
    else:
        cleanup_staging(stage, output, cleanup=temporary.cleanup)


def package(root, output, builder=build_frontend, *, reuse_frontend_from=None):
    root, output = Path(root).resolve(), Path(output).absolute()
    if output.exists():
        raise FileExistsError("Release output already exists; choose a fresh directory")
    if not output.resolve().is_relative_to(root / ".agent-native" / "release"):
        raise ValueError("Release output must be inside .agent-native/release")
    output.mkdir(parents=True, exist_ok=False)
    source_names, tracked, new = inventory(root)
    required = {
        "app.py",
        "License.md",
        "pyproject.toml",
        "uv.lock",
        "start.sh",
        "Dockerfile",
        "frontend/package.json",
        "frontend/package-lock.json",
        "docker-compose.yaml",
    } | REQUIRED_RESEARCH_FILES
    if not required.issubset(source_names):
        raise ValueError(f"Required native source missing: {sorted(required - set(source_names))}")
    base = git(root, "rev-parse", "HEAD").decode().strip()
    changed = set(git(root, "diff", "HEAD", "--name-only", "-z").decode().split("\0")) - {""}
    with staging_directory(output) as stage:
        source_hashes = {}
        for name in source_names:
            source = safe_file(root, name)
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
            source_hashes[name] = digest(dest)
        compatibility = check(stage, source_only=True)
        if not compatibility["ok"]:
            failed = [item["name"] for item in compatibility["checks"] if not item["ok"]]
            raise ValueError(f"Distribution compatibility checks failed: {', '.join(failed)}")
        release = distribution(stage)
        if reuse_frontend_from is None:
            toolchain = builder(stage, output)
            build_commands = FRONTEND_COMMANDS
            frontend_build = {"mode": "fresh", "input_hashes": frontend_inputs(source_hashes)}
        else:
            frontend_build = reuse_frontend(stage, source_hashes, reuse_frontend_from)
            toolchain = frontend_build["original_build"]["toolchain"]
            build_commands = []
        dist = stage / "frontend" / "dist"
        if not (dist / "index.html").is_file():
            raise ValueError("Frontend build did not produce index.html")
        # Only the audited source inventory and newly built assets enter the archive.
        assets = sorted(p.relative_to(stage).as_posix() for p in dist.rglob("*") if p.is_file())
        names = sorted(source_names + assets)
        for name in source_names:
            if digest(safe_file(stage, name)) != source_hashes[name]:
                raise ValueError(f"Build modified staged source: {name}")
        files = {
            name: {"sha256": digest(safe_file(stage, name)), "bytes": (stage / name).stat().st_size}
            for name in names
        }
        manifest = {
            "format": "openalgo-native-source-build-v1",
            "base_commit": base,
            "release_version": release["version"],
            "distribution": release,
            "compatibility_check": compatibility,
            "dirty": bool(changed or new),
            "included_changes": sorted((changed | new) & set(source_names)),
            "omitted_change_count": len((changed | new) - set(source_names)),
            "build": build_commands,
            "frontend_build": frontend_build,
            "toolchain": toolchain,
            "reproducibility": "Sorted archive paths, fixed timestamps and modes; frontend bytes depend on the recorded source and toolchain.",
            "dependency_locks": {
                name: files[name]["sha256"] for name in ("uv.lock", "frontend/package-lock.json")
            },
            "host_contract_hashes": {name: files[name]["sha256"] for name in release["host_calls"]},
            "files": files,
        }
        content = json.dumps(manifest, indent=2, sort_keys=True).encode() + b"\n"
        (output / "manifest.json").write_bytes(content)
        archive = output / f"openalgo-research-{release['version']}.zip"
        pending_archive = archive.with_suffix(".partial")
        with zipfile.ZipFile(
            pending_archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9
        ) as bundle:
            for name in [*names, "RELEASE_MANIFEST.json"]:
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
                if name == "RELEASE_MANIFEST.json":
                    bundle.writestr(info, content)
                else:
                    with safe_file(stage, name).open("rb") as src, bundle.open(info, "w") as dest:
                        shutil.copyfileobj(src, dest, 1024 * 1024)
        pending_archive.rename(archive)
        (output / "SHA256SUMS").write_text(f"{digest(archive)}  {archive.name}\n", encoding="utf-8")
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--reuse-frontend-from",
        type=Path,
        help="Reuse validated assets only when every staged frontend input matches this prior release ZIP",
    )
    args = parser.parse_args()
    output = args.output or args.root / ".agent-native" / "release" / uuid.uuid4().hex
    print(package(args.root, output, reuse_frontend_from=args.reuse_frontend_from))


if __name__ == "__main__":
    main()
