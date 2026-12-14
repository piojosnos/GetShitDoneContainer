# --------------------------------------------------------------------------------
# Checks: claude is the pinned version and stays off the PATH
# --------------------------------------------------------------------------------
# The agent lives in the agents directory, off the PATH; its agent wrapper puts the
# directory first. The image copies this file to <prefix>/etc/selfcheck.d/claude/; the
# runner loads it after the shared checks.
# --------------------------------------------------------------------------------

import os
from pathlib import Path
from typing import Mapping

from pins import pin_map_or_missing
from sbx_core.check_result import Check, CheckResult
from sbx_core.layout import layout_from_environment
from tools import agent_path_environment, off_path_result, tool_result


# --------------------------------------------------------------------------------
# Claude version and PATH
# --------------------------------------------------------------------------------

def claude_version_result(
    expected_version: str,
    agent_bin_dir: Path,
    environment_map: Mapping[str, str] = os.environ,
) -> CheckResult:
    return tool_result(
        "claude",
        ["--version"],
        f"{expected_version} (Claude Code)",
        environment_map=agent_path_environment(agent_bin_dir, environment_map),
    )


# --------------------------------------------------------------------------------

def claude_off_path_result(
    agent_bin_dir: Path,
    environment_map: Mapping[str, str] = os.environ,
) -> CheckResult:
    return off_path_result("claude", agent_bin_dir, environment_map)


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_tool_claude() -> CheckResult:
    pin_map, missing_result = pin_map_or_missing(["CLAUDE_CODE_VERSION"], layout_from_environment().versions_file)

    if missing_result:
        return missing_result

    return claude_version_result(pin_map["CLAUDE_CODE_VERSION"], layout_from_environment().agent_bin_dir)


# --------------------------------------------------------------------------------

def _check_claude_off_path() -> CheckResult:
    return claude_off_path_result(layout_from_environment().agent_bin_dir)


CHECK_LIST = [
    Check("tool-claude", _check_tool_claude),
    Check("claude-off-path", _check_claude_off_path),
]
