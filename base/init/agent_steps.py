# --------------------------------------------------------------------------------
# The init steps every agent has, built from its agent description
# --------------------------------------------------------------------------------
# Each agent image loads them through thin step files, so the shared steps run
# between them. The image puts this file in <prefix>/lib/sbx-init/.
# --------------------------------------------------------------------------------

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Callable

from best_practices_linker import link_best_practices
from gsd_sync import gsd_sync_result
from home_linker import link_home_result
from sbx_core.agent_description import AgentDescription
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment


# --------------------------------------------------------------------------------
# The home links step
# --------------------------------------------------------------------------------
# Each home link of the agent points at its config directory in the state directory.
# --------------------------------------------------------------------------------

def home_links_step_list(
    agent: AgentDescription,
    environment_map: Mapping[str, str] = os.environ,
) -> list[Check]:
    def step_home_links() -> CheckResult:
        layout = layout_from_environment(environment_map)
        link_target_list = []

        for home_link in agent.home_link_list(layout):
            link_target_list.append((home_link, agent.config_dir(layout)))

        return link_home_result(link_target_list)

    return [Check(f"{agent.name}-home-links", step_home_links)]


# --------------------------------------------------------------------------------
# The GSD sync step
# --------------------------------------------------------------------------------
# The sync makes the agent config directory itself; the state-dirs step does not.
# --------------------------------------------------------------------------------

def gsd_sync_step_list(
    agent: AgentDescription,
    sync_function: Callable[[Path, str], CheckResult] = gsd_sync_result,
    environment_map: Mapping[str, str] = os.environ,
) -> list[Check]:
    def step_gsd_sync() -> CheckResult:
        layout = layout_from_environment(environment_map)

        return sync_function(agent.config_dir(layout), agent.gsd_agent_option)

    return [Check(f"{agent.name}-gsd-sync", step_gsd_sync)]


# --------------------------------------------------------------------------------
# The best-practices links step
# --------------------------------------------------------------------------------

def best_practices_links_step_list(
    agent: AgentDescription,
    environment_map: Mapping[str, str] = os.environ,
) -> list[Check]:
    def step_best_practices_links() -> CheckResult:
        layout = layout_from_environment(environment_map)

        return link_best_practices(agent.config_dir(layout), layout.best_practices_dir, agent.name)

    return [Check(f"{agent.name}-best-practices-links", step_best_practices_links)]
