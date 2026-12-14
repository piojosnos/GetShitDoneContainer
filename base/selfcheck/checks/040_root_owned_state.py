# --------------------------------------------------------------------------------
# Check: no state path is owned by root
# --------------------------------------------------------------------------------
# A root-owned path breaks the agent's next write. The image puts this file in
# <prefix>/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

import os
from pathlib import Path
from typing import Mapping

from sbx_core.check_result import Check, CheckResult, capped_list_text, failed, passed
from sbx_core.layout import layout_from_environment
from sbx_core.root_owned_scan import SKIPPED_STATE_DIR_SET, owner_fix_hint, scan_owned_state


# --------------------------------------------------------------------------------
# Root-owned state result
# --------------------------------------------------------------------------------

def root_owned_state_result(
    state_dir: Path,
    owner_uid: int,
    environment_map: Mapping[str, str] = os.environ,
) -> CheckResult:
    reported_list = scan_owned_state(state_dir, owner_uid, SKIPPED_STATE_DIR_SET)

    if not reported_list:
        return passed("no root-owned path under state/")

    return failed(
        f"{len(reported_list)} paths under state/ are owned by uid {owner_uid} or unreadable: "
        + capped_list_text(reported_list, ", "),
        owner_fix_hint(state_dir, os.getuid(), os.getgid(), environment_map),
    )


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_no_root_owned_state() -> CheckResult:
    return root_owned_state_result(layout_from_environment().state_dir, 0)


CHECK_LIST = [Check("no-root-owned-state", _check_no_root_owned_state)]
