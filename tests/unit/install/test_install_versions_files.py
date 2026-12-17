# --------------------------------------------------------------------------------
# Tests of the pin record and the versions line the installer writes
# --------------------------------------------------------------------------------
# Each test runs the installer in process as an injected root, into a prefix under
# tmp_path, with the real checkout as the code source.
# --------------------------------------------------------------------------------

import platform
import stat
from pathlib import Path

import pytest

import versions_text
from claude_shared import AGENT as CLAUDE_AGENT
from install_helpers import REPO_DIR, VERSIONS_LINE_LIST1, install_context, write_versions, write_versions_file1
from sbx_core.cli import SbxError
from sbx_install import install

BASE_TEXT1 = f"gsd 1.15.0 | node 24.21.0 | jdk 21.0.12 | mvn 3.9.11 | python {platform.python_version()}"
CLAUDE_TEXT1 = "claude 2.1.0 | ccusage 20.0.0"
CURSOR_TEXT1 = "cursor-agent 2026.01.01-abc1234"


def test_a_tools_run_writes_the_pin_record_and_the_base_line_under_the_prefix_only(tmp_path):
    versions1 = write_versions_file1(tmp_path / "versions1.env")

    prefix1 = run_install(tmp_path, ["tools", "--versions", str(versions1)])

    assert (prefix1 / "etc" / "versions.env").read_bytes() == versions1.read_bytes()
    assert (prefix1 / "etc" / "tool-versions").read_text(encoding="utf-8") == BASE_TEXT1 + "\n"
    assert file_mode(prefix1 / "etc" / "versions.env") == 0o644
    assert file_mode(prefix1 / "etc" / "tool-versions") == 0o644
    assert not (tmp_path / "home1").exists()


# --------------------------------------------------------------------------------

def test_each_code_run_writes_the_whole_line_with_every_agent_under_the_prefix(tmp_path):
    versions1 = write_versions_file1(tmp_path / "versions1.env")
    tool_versions1 = tmp_path / "prefix1" / "etc" / "tool-versions"

    run_code(tmp_path, versions1, [])
    shared_text = tool_versions1.read_text(encoding="utf-8")
    run_code(tmp_path, versions1, ["--agent", "claude"])
    claude_text = tool_versions1.read_text(encoding="utf-8")
    run_code(tmp_path, versions1, ["--agent", "cursor"])
    both_text = tool_versions1.read_text(encoding="utf-8")
    run_code(tmp_path, versions1, ["--agent", "claude"])

    assert shared_text == BASE_TEXT1 + "\n"
    assert claude_text == f"{CLAUDE_TEXT1} | {BASE_TEXT1}\n"
    assert both_text == f"{CLAUDE_TEXT1} | {CURSOR_TEXT1} | {BASE_TEXT1}\n"
    assert tool_versions1.read_text(encoding="utf-8") == both_text


# --------------------------------------------------------------------------------

def test_a_missing_agent_pin_is_refused_by_name_and_the_old_line_stays(tmp_path):
    versions1 = write_versions_file1(tmp_path / "versions1.env")
    line_list2 = []

    for line in VERSIONS_LINE_LIST1:
        if not line.startswith("CLAUDE_CODE_VERSION="):
            line_list2.append(line)

    versions2 = write_versions(tmp_path / "versions2.env", line_list2)
    run_code(tmp_path, versions1, [])
    tool_versions1 = tmp_path / "prefix1" / "etc" / "tool-versions"

    with pytest.raises(SbxError) as error1:
        run_code(tmp_path, versions2, ["--agent", "claude"])

    assert str(error1.value) == f"CLAUDE_CODE_VERSION is not in {versions2}"
    assert tool_versions1.read_text(encoding="utf-8") == BASE_TEXT1 + "\n"


# --------------------------------------------------------------------------------

def test_the_line_after_the_claude_part_passes_the_selfcheck_of_claude(tmp_path):
    versions1 = write_versions_file1(tmp_path / "versions1.env")
    run_code(tmp_path, versions1, [])
    prefix1 = run_code(tmp_path, versions1, ["--agent", "claude"])

    result = versions_text.versions_line_result(
        CLAUDE_AGENT.versions_field_list,
        prefix1 / "etc" / "tool-versions",
        versions1,
    )

    assert result.passed, result.detail


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def run_install(tmp_path: Path, argument_list: list[str]) -> Path:
    home1 = tmp_path / "home1"
    prefix1 = tmp_path / "prefix1"
    root_argument_list = [
        "--prefix",
        str(prefix1),
        "--state-dir",
        str(tmp_path / "state1"),
        "--best-practices-dir",
        str(tmp_path / "practices1"),
    ]
    install._install(argument_list + root_argument_list, {"HOME": str(home1)}, [], install_context(home1))

    return prefix1


# --------------------------------------------------------------------------------

def run_code(tmp_path: Path, versions_file: Path, agent_argument_list: list[str]) -> Path:
    argument_list = ["code", "--from", str(REPO_DIR), "--versions", str(versions_file)]

    return run_install(tmp_path, argument_list + agent_argument_list)


# --------------------------------------------------------------------------------

def file_mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)
