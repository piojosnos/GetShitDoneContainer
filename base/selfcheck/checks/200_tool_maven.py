# --------------------------------------------------------------------------------
# Check: mvn is the pinned version and runs on the pinned JDK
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
# Tool maven
# --------------------------------------------------------------------------------

def tool_maven_result(versions_file: Path) -> CheckResult:
    pin_map, missing_result = pin_map_or_missing(["MAVEN_VERSION", "TEMURIN_VERSION"], versions_file)

    if missing_result:
        return missing_result

    return tool_result(
        "mvn",
        ["-v"],
        f"Apache Maven {pin_map['MAVEN_VERSION']}",
        required_text=f"Java version: {jdk_version(pin_map['TEMURIN_VERSION'])},",
    )


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_tool_maven() -> CheckResult:
    return tool_maven_result(layout_from_environment().versions_file)


CHECK_LIST = [Check("tool-maven", _check_tool_maven)]
