"""Run an immutable historical fixture under its actual recorded SDK.

Only a child interpreter can select the old extension. The application SDK,
its version admission, and the ordinary modern tests remain pinned to 2.4.1.
"""

import os
import sys
from importlib import metadata
from pathlib import Path

VERSION = "2.0.5"


def main():
    sdk = Path(sys.argv[1]).resolve()
    nodeid = sys.argv[2]
    basetemp = sys.argv[3]
    sys.path[:0] = [str(sdk), str(Path(__file__).resolve().parents[2])]
    import openalgo

    distribution = metadata.distribution("openalgo")
    if (
        distribution.version != VERSION
        or not Path(openalgo.__file__).resolve().is_relative_to(sdk)
        or not Path(distribution.locate_file("")).resolve().is_relative_to(sdk)
    ):
        raise SystemExit("Historical fixture requires the isolated OpenAlgo SDK 2.0.5.")

    # The application guard must still verify the package, rather than reporting
    # the current runtime as a historical one. This child alone selects the
    # original tested contract while actually executing the original SDK.
    from research import stock_indicators

    stock_indicators.TESTED_SDK_VERSION = VERSION
    assert stock_indicators.runtime_version() == VERSION
    os.environ["RESEARCH_HISTORICAL_SDK_CHILD"] = VERSION

    import pytest

    return pytest.main(
        [nodeid, "-q", "-p", "no:cacheprovider", "--tb=short", "--basetemp", basetemp]
    )


if __name__ == "__main__":
    raise SystemExit(main())
