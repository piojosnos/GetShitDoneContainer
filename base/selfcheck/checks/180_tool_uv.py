# --------------------------------------------------------------------------------
# Check: uv is the pinned version
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

from pathlib import Path

from pins import pin_map_or_missing
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment
from tools import tool_result


# --------------------------------------------------------------------------------
# Tool uv
# --------------------------------------------------------------------------------

def tool_uv_result(versions_file: Path) -> CheckResult:
    pin_map, missing_result = pin_map_or_missing(["UV_VERSION"], versions_file)

    if missing_result:
        return missing_result

    return tool_result("uv", ["--version"], f"uv {pin_map['UV_VERSION']}")


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_tool_uv() -> CheckResult:
    return tool_uv_result(layout_from_environment().versions_file)


CHECK_LIST = [Check("tool-uv", _check_tool_uv)]
