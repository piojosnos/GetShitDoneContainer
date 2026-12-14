# --------------------------------------------------------------------------------
# Step: the home links every agent shares
# --------------------------------------------------------------------------------
# The image puts this file in <prefix>/lib/sbx-init/steps/.
# --------------------------------------------------------------------------------

from home_linker import link_home_result
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import SHARED_HOME_LINK_BY_NAME_MAP, Layout, layout_from_environment


# --------------------------------------------------------------------------------
# Home links
# --------------------------------------------------------------------------------

def home_links_result(layout: Layout) -> CheckResult:
    link_target_list = []

    for home_name, state_name in SHARED_HOME_LINK_BY_NAME_MAP.items():
        link_target_list.append((layout.home_dir / home_name, layout.state_dir / state_name))

    return link_home_result(link_target_list)


# --------------------------------------------------------------------------------
# Step entries
# --------------------------------------------------------------------------------

def _step_home_links() -> CheckResult:
    return home_links_result(layout_from_environment())


STEP_LIST = [Check("home-links", _step_home_links)]
