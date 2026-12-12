# --------------------------------------------------------------------------------
# Step: the state directories
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-init/steps/.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.check_result import Check, CheckResult, make_state_dir, passed
from sbx_core.layout import STATE_DIR_NAME_LIST, layout_from_environment


# --------------------------------------------------------------------------------
# State directories
# --------------------------------------------------------------------------------

def make_state_dirs_result(state_dir: Path) -> CheckResult:
    for name in STATE_DIR_NAME_LIST:
        dir_failure = make_state_dir(state_dir / name)

        if dir_failure is not None:
            return dir_failure

    return passed(f"{', '.join(STATE_DIR_NAME_LIST)} exist under {state_dir}")


# --------------------------------------------------------------------------------
# Step entries
# --------------------------------------------------------------------------------

def _step_state_dirs() -> CheckResult:
    return make_state_dirs_result(layout_from_environment().state_dir)


STEP_LIST = [Check("state-dirs", _step_state_dirs)]
