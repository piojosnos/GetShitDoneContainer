# --------------------------------------------------------------------------------
# Check: java is the pinned Temurin JDK
# --------------------------------------------------------------------------------
# The image puts this file in <prefix>/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

from pathlib import Path

from pins import pin_map_or_missing
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment
from sbx_core.versions_text import jdk_version
from tools import tool_result


# --------------------------------------------------------------------------------
# Tool java
# --------------------------------------------------------------------------------

def tool_java_result(versions_file: Path) -> CheckResult:
    pin_map, missing_result = pin_map_or_missing(["TEMURIN_VERSION"], versions_file)

    if missing_result:
        return missing_result

    return tool_result(
        "java", ["-version"], f'openjdk version "{jdk_version(pin_map["TEMURIN_VERSION"])}"', required_text="Temurin"
    )


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_tool_java() -> CheckResult:
    return tool_java_result(layout_from_environment().versions_file)


CHECK_LIST = [Check("tool-java", _check_tool_java)]
