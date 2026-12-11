# --------------------------------------------------------------------------------
# Check: gh is the pinned version
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

from pathlib import Path

from pins import pin_map_or_missing
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment
from tools import tool_result


# --------------------------------------------------------------------------------
# Tool gh
# --------------------------------------------------------------------------------

def tool_gh_result(versions_file: Path) -> CheckResult:
    pin_map, missing_result = pin_map_or_missing(["GH_VERSION"], versions_file)

    if missing_result:
        return missing_result

    return tool_result("gh", ["--version"], f"gh version {pin_map['GH_VERSION']}")


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_tool_gh() -> CheckResult:
    return tool_gh_result(layout_from_environment().versions_file)


CHECK_LIST = [Check("tool-gh", _check_tool_gh)]
