# --------------------------------------------------------------------------------
# Check: the managed settings name the clone, deny skill edits and pin the tui
# --------------------------------------------------------------------------------
# The image copies this file to <prefix>/etc/selfcheck.d/claude/; the runner loads it
# after the shared checks.
# --------------------------------------------------------------------------------

import json
from pathlib import Path

from claude_shared import AGENT
from sbx_core.check_result import Check, CheckResult, failed, problem_list_result
from sbx_core.hints import rebuild_hint
from sbx_core.layout import layout_from_environment

_MANAGED_SETTINGS_FILE = Path("/etc/claude-code/managed-settings.json")


# --------------------------------------------------------------------------------
# Managed settings
# --------------------------------------------------------------------------------

def _sorted_text_list(value: object) -> list[str] | None:
    if not isinstance(value, list):
        return None

    text_list = []

    for item in value:
        if not isinstance(item, str):
            return None

        text_list.append(item)

    return sorted(text_list)


# --------------------------------------------------------------------------------

def managed_settings_result(
    settings_file: Path,
    config_dir: Path,
    best_practices_dir: Path,
) -> CheckResult:
    try:
        settings_map = json.loads(settings_file.read_text())
    except FileNotFoundError:
        return failed(f"{settings_file} is missing", rebuild_hint())
    except (OSError, ValueError):
        return failed(f"{settings_file} is not valid JSON", rebuild_hint())

    if not isinstance(settings_map, dict):
        settings_map = {}

    permissions_map = {}

    if isinstance(settings_map.get("permissions"), dict):
        permissions_map = settings_map["permissions"]

    expected_directory_list = [str(best_practices_dir)]
    expected_deny_list = [f"Edit(/{config_dir}/skills/**)"]
    expected_tui = "default"
    problem_list = []

    if _sorted_text_list(permissions_map.get("additionalDirectories")) != expected_directory_list:
        problem_list.append(
            f"additionalDirectories is {permissions_map.get('additionalDirectories')}, expected {expected_directory_list}"
        )

    if _sorted_text_list(permissions_map.get("deny")) != expected_deny_list:
        problem_list.append(f"deny is {permissions_map.get('deny')}, expected {expected_deny_list}")

    # With tui unset, Claude Code may move a sandbox to its fullscreen renderer,
    # which takes the mouse; selecting text then copies nothing in macOS Terminal.
    if settings_map.get("tui") != expected_tui:
        problem_list.append(f"tui is {settings_map.get('tui')}, expected {expected_tui}")

    return problem_list_result(
        problem_list,
        rebuild_hint(),
        f"{settings_file} names {best_practices_dir}, denies edits of the skills and pins tui to default",
    )


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_claude_managed_settings() -> CheckResult:
    layout = layout_from_environment()

    return managed_settings_result(_MANAGED_SETTINGS_FILE, AGENT.config_dir(layout), layout.best_practices_dir)


CHECK_LIST = [Check("claude-managed-settings", _check_claude_managed_settings)]
