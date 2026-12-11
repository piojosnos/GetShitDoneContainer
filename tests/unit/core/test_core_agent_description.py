# --------------------------------------------------------------------------------
# Tests of the agent descriptions
# --------------------------------------------------------------------------------
# The libraries reach sys.path through the pytest pythonpath setting in
# pyproject.toml, the way the launchers put the image's sbx-agents directory there.
# --------------------------------------------------------------------------------

from dataclasses import replace
from pathlib import Path

import pytest

import claude_shared
import cursor_shared
from sbx_core.layout import Layout, layout_value_by_name_map


# --------------------------------------------------------------------------------

def test_the_claude_description_builds_its_paths_from_the_layout(tmp_path):
    layout1 = tmp_path_layout(tmp_path)
    agent = claude_shared.AGENT

    assert agent.name == claude_shared.AGENT_NAME
    assert agent.config_dir(layout1) == layout1.state_dir / "claude"
    assert agent.home_link_list(layout1) == [layout1.home_dir / ".claude"]
    assert agent.login_file(layout1) == layout1.state_dir / "claude" / ".credentials.json"
    assert agent.environment_name_list == ["CLAUDE_CONFIG_DIR", "DISABLE_UPDATES"]
    assert agent.image_root_list == [Path("/etc/claude-code")]
    assert agent.versions_field_list == [("claude", "CLAUDE_CODE_VERSION"), ("ccusage", "CCUSAGE_VERSION")]
    assert agent.gsd_agent_option == "--claude"


# --------------------------------------------------------------------------------

def test_the_cursor_description_builds_its_paths_from_the_layout(tmp_path):
    layout1 = tmp_path_layout(tmp_path)
    agent = cursor_shared.AGENT

    assert agent.name == cursor_shared.AGENT_NAME
    assert agent.config_dir(layout1) == layout1.state_dir / "cursor"
    assert agent.home_link_list(layout1) == [layout1.home_dir / ".cursor", layout1.home_dir / ".config" / "cursor"]
    assert agent.login_file(layout1) == layout1.state_dir / "cursor" / "auth.json"
    assert cursor_shared.cli_config_file(layout1) == layout1.state_dir / "cursor" / "cli-config.json"
    assert agent.environment_name_list == ["CURSOR_CONFIG_DIR"]
    assert agent.image_root_list == [Path("/usr/local/lib/cursor-agent")]
    assert agent.versions_field_list == [("cursor-agent", "CURSOR_AGENT_VERSION")]
    assert agent.gsd_agent_option == "--cursor"


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("shared_module", [claude_shared, cursor_shared], ids=["claude", "cursor"])
def test_every_environment_name_of_a_description_is_a_variable_of_the_layout(tmp_path, shared_module):
    layout1 = tmp_path_layout(tmp_path)
    value_by_name_map = layout_value_by_name_map(layout1, False, False)

    for name in shared_module.AGENT.environment_name_list:
        assert name in value_by_name_map


# --------------------------------------------------------------------------------

def test_a_description_with_an_empty_list_fails_to_load():
    with pytest.raises(ValueError, match="agent claude: image_root_list is empty"):
        replace(claude_shared.AGENT, image_root_list=[])


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("login_file_name", ["/login1.json", "../login1.json"], ids=["absolute", "parent"])
def test_a_description_with_its_login_file_outside_its_config_dir_fails_to_load(login_file_name):
    with pytest.raises(ValueError, match="agent claude: login_file_name"):
        replace(claude_shared.AGENT, login_file_name=login_file_name)


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def tmp_path_layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "best-practices1", tmp_path / "home1")
