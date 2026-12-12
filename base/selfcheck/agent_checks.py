# --------------------------------------------------------------------------------
# The checks every agent has, built from its agent description
# --------------------------------------------------------------------------------
# Each agent image loads them through one thin check file. The image puts this
# file in /usr/local/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

import os
from collections.abc import Mapping

from agent_config import gsd_synced_result, login_file_result
from environment_values import environment_values_result
from home_links import home_links_result
from image_ownership import image_ownership_result, image_rules_for
from pins import pin_map_or_missing
from protected_paths import protected_paths_result
from sbx_core.agent_description import AgentDescription
from sbx_core.best_practices_links import best_practices_links_result
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment, layout_value_by_name_map
from versions_text import versions_line_result


# --------------------------------------------------------------------------------
# The check list
# --------------------------------------------------------------------------------

def agent_check_list(
    agent: AgentDescription,
    environment_map: Mapping[str, str] = os.environ,
) -> list[Check]:
    return [
        _env_check(agent, environment_map),
        _home_links_check(agent, environment_map),
        _credentials_check(agent, environment_map),
        _gsd_synced_check(agent, environment_map),
        _best_practices_links_check(agent, environment_map),
        _image_root_owned_check(agent, environment_map),
        _image_paths_protected_check(agent),
        _versions_line_check(agent, environment_map),
    ]


# --------------------------------------------------------------------------------
# One check per concern
# --------------------------------------------------------------------------------

def _env_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_env() -> CheckResult:
        layout = layout_from_environment(environment_map)
        layout_value_by_name = layout_value_by_name_map(layout, False, False)
        expected_value_by_name_map = {}

        for name in agent.environment_name_list:
            expected_value_by_name_map[name] = layout_value_by_name[name]

        return environment_values_result(expected_value_by_name_map, environment_map)

    return Check(f"{agent.name}-env", check_env)


# --------------------------------------------------------------------------------

def _home_links_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_home_links() -> CheckResult:
        layout = layout_from_environment(environment_map)
        link_target_list = []

        for home_link in agent.home_link_list(layout):
            link_target_list.append((home_link, agent.config_dir(layout)))

        return home_links_result(link_target_list)

    return Check(f"{agent.name}-home-links", check_home_links)


# --------------------------------------------------------------------------------

def _credentials_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_credentials() -> CheckResult:
        layout = layout_from_environment(environment_map)

        return login_file_result(agent.login_file(layout), agent.login_hint)

    return Check(f"{agent.name}-credentials", check_credentials)


# --------------------------------------------------------------------------------

def _gsd_synced_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_gsd_synced() -> CheckResult:
        layout = layout_from_environment(environment_map)

        return gsd_synced_result(agent.config_dir(layout), layout.versions_file)

    return Check(f"{agent.name}-gsd-synced", check_gsd_synced)


# --------------------------------------------------------------------------------

def _best_practices_links_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_best_practices_links() -> CheckResult:
        layout = layout_from_environment(environment_map)

        return best_practices_links_result(agent.config_dir(layout), layout.best_practices_dir, agent.name)

    return Check(f"{agent.name}-best-practices-links", check_best_practices_links)


# --------------------------------------------------------------------------------

def _image_root_owned_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_image_root_owned() -> CheckResult:
        return image_ownership_result(agent.image_root_list, image_rules_for(layout_from_environment(environment_map)))

    return Check(f"{agent.name}-image-root-owned", check_image_root_owned)


# --------------------------------------------------------------------------------

def _image_paths_protected_check(agent: AgentDescription) -> Check:
    def check_image_paths_protected() -> CheckResult:
        return protected_paths_result(agent.image_root_list)

    return Check(f"{agent.name}-image-paths-protected", check_image_paths_protected)


# --------------------------------------------------------------------------------

def _versions_line_check(agent: AgentDescription, environment_map: Mapping[str, str]) -> Check:
    def check_versions_line() -> CheckResult:
        pin_name_list = []

        for _, pin_name in agent.versions_field_list:
            pin_name_list.append(pin_name)

        layout = layout_from_environment(environment_map)
        pin_map, missing_result = pin_map_or_missing(pin_name_list, layout.versions_file)

        if missing_result:
            return missing_result

        return versions_line_result(_versions_prefix_text(agent, pin_map), layout.tool_versions_file, layout.versions_file)

    return Check(f"{agent.name}-versions-line", check_versions_line)


# --------------------------------------------------------------------------------

def _versions_prefix_text(agent: AgentDescription, pin_map: dict[str, str]) -> str:
    prefix_text = ""

    for label, pin_name in agent.versions_field_list:
        prefix_text += f"{label} {pin_map[pin_name]} | "

    return prefix_text
