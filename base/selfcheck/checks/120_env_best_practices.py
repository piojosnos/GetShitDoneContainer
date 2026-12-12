# --------------------------------------------------------------------------------
# Check: the pin variables match the versions record
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

import os
from pathlib import Path
from typing import Mapping

from environment_values import environment_values_result
from pins import pin_map_or_missing
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import PIN_NAME_LIST, layout_from_environment


# --------------------------------------------------------------------------------
# Pin variables
# --------------------------------------------------------------------------------

def best_practices_env_result(
    versions_file: Path,
    environment_map: Mapping[str, str] = os.environ,
) -> CheckResult:
    pin_map, missing_result = pin_map_or_missing(PIN_NAME_LIST, versions_file)

    if missing_result:
        return missing_result

    return environment_values_result(pin_map, environment_map)


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_env_best_practices() -> CheckResult:
    return best_practices_env_result(layout_from_environment().versions_file)


CHECK_LIST = [Check("env-best-practices", _check_env_best_practices)]
