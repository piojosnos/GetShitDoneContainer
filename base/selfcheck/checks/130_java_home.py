# --------------------------------------------------------------------------------
# Check: JAVA_HOME points at the image's JDK
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

import os
from typing import Mapping

from environment_values import environment_values_result
from paths import TOOLS_DIR
from sbx_core.check_result import Check, CheckResult


# --------------------------------------------------------------------------------
# JAVA_HOME
# --------------------------------------------------------------------------------

def java_home_result(environment_map: Mapping[str, str] = os.environ) -> CheckResult:
    return environment_values_result({"JAVA_HOME": str(TOOLS_DIR / "jdk")}, environment_map)


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_java_home() -> CheckResult:
    return java_home_result()


CHECK_LIST = [Check("java-home", _check_java_home)]
