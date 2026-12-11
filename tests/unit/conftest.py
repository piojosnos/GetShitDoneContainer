# --------------------------------------------------------------------------------
# Fixtures the unit suites share
# --------------------------------------------------------------------------------
# The selfcheck and core suites both lower a file mode and restore it after the test.
# --------------------------------------------------------------------------------

from pathlib import Path

import pytest


@pytest.fixture
def restorable_mode():
    restore_list = []

    def lower_mode(path: Path, mode: int) -> None:
        restore_list.append((path, path.stat().st_mode))
        path.chmod(mode)

    yield lower_mode

    for path, mode in reversed(restore_list):
        path.chmod(mode)
