"""Keep inherited host logging settings out of isolated research tests."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

os.environ["LOG_FORMAT"] = "%(levelname)s %(name)s %(message)s"


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "historical_sdk: execute an immutable identity fixture on SDK 2.0.5"
    )


@pytest.hookimpl(tryfirst=True)
def pytest_pyfunc_call(pyfuncitem):
    if pyfuncitem.get_closest_marker("historical_sdk") is None:
        return None
    if os.environ.get("RESEARCH_HISTORICAL_SDK_CHILD") == "2.0.5":
        return None

    root = Path(__file__).resolve().parents[2]
    sdk = Path(
        os.environ.get(
            "RESEARCH_HISTORICAL_SDK", str(root / ".agent-native/research-historical-sdk-2.0.5")
        )
    ).resolve()
    if not (sdk / "openalgo-2.0.5.dist-info" / "METADATA").is_file():
        pytest.fail(
            "Historical SDK fixture is missing. From the research checkout run: "
            "uv --no-config pip install --no-deps --only-binary=:all: --require-hashes "
            "--target .agent-native/research-historical-sdk-2.0.5 "
            "-r test/research/historical-sdk-requirements.txt"
        )
    runner = Path(__file__).with_name("historical_sdk_runner.py")
    with tempfile.TemporaryDirectory(prefix="research-historical-test-") as temporary:
        result = subprocess.run(
            [sys.executable, "-B", str(runner), str(sdk), pyfuncitem.nodeid,
             str(Path(temporary) / "pytest")],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    if result.returncode:
        pytest.fail(result.stdout + "\n" + result.stderr, pytrace=False)
    return True
