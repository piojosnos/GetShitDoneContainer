# --------------------------------------------------------------------------------
# Checks: the state directories exist and can be written
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

import os
import tempfile
from pathlib import Path

from sbx_core.check_result import Check, CheckResult, failed, passed
from sbx_core.hints import init_hint, state_writable_hint
from sbx_core.layout import STATE_DIR_NAME_LIST, layout_from_environment

_STATE_WRITE_PROBE_PREFIX = ".sbx-selfcheck-"


# --------------------------------------------------------------------------------
# State directories
# --------------------------------------------------------------------------------

def state_dirs_result(state_dir: Path) -> CheckResult:
    missing_list = []

    for dir_name in STATE_DIR_NAME_LIST:
        if not (state_dir / dir_name).is_dir():
            missing_list.append(dir_name)

    if missing_list:
        return failed(
            f"missing under {state_dir}: {', '.join(missing_list)}",
            init_hint(),
        )

    return passed(f"{', '.join(STATE_DIR_NAME_LIST)} exist under {state_dir}")


# --------------------------------------------------------------------------------
# State writable
# --------------------------------------------------------------------------------

def state_writable_result(state_dir: Path) -> CheckResult:
    try:
        probe_descriptor, probe_name = tempfile.mkstemp(dir=state_dir, prefix=_STATE_WRITE_PROBE_PREFIX)
    except OSError as e:
        return failed(
            f"cannot make a file in {state_dir}: {e}",
            state_writable_hint(),
        )

    try:
        os.close(probe_descriptor)
    finally:
        Path(probe_name).unlink()

    return passed(f"{state_dir} is writable")


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_state_dirs() -> CheckResult:
    return state_dirs_result(layout_from_environment().state_dir)


# --------------------------------------------------------------------------------

def _check_state_writable() -> CheckResult:
    return state_writable_result(layout_from_environment().state_dir)


CHECK_LIST = [
    Check("state-dirs", _check_state_dirs),
    Check("state-writable", _check_state_writable),
]
