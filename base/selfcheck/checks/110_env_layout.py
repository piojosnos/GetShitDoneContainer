# --------------------------------------------------------------------------------
# Check: the environment equals the layout list
# --------------------------------------------------------------------------------
# The selfcheck runs in the image, so the image's shell settings are expected; a
# user install gets its own mode later. The image puts this file in
# /usr/local/lib/sbx-selfcheck/checks/.
# --------------------------------------------------------------------------------

import os
from typing import Mapping

from environment_values import environment_values_result
from sbx_core.check_result import Check, CheckResult, failed
from sbx_core.hints import rebuild_hint
from sbx_core.layout import Layout, layout_from_environment, layout_value_by_name_map


# --------------------------------------------------------------------------------
# The layout environment
# --------------------------------------------------------------------------------

def env_layout_result(
    layout: Layout,
    include_extra_ca: bool,
    environment_map: Mapping[str, str] = os.environ,
) -> CheckResult:
    path_entry_list = environment_map.get("PATH", "").split(":")

    if str(layout.bin_dir) not in path_entry_list:
        return failed(f"PATH does not hold {layout.bin_dir}", rebuild_hint(environment_map))

    return environment_values_result(layout_value_by_name_map(layout, True, include_extra_ca), environment_map)


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_env_layout() -> CheckResult:
    layout = layout_from_environment()

    return env_layout_result(layout, layout.extra_ca_file.is_file())


CHECK_LIST = [Check("env-layout", _check_env_layout)]
