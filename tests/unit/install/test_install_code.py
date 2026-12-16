# --------------------------------------------------------------------------------
# Tests of sbx-install code: our own files from the checkout into the prefix
# --------------------------------------------------------------------------------
# Each test places the real checkout into a prefix under tmp_path, in process as an
# injected root; the placed launchers then run as real processes.
# --------------------------------------------------------------------------------

import os
import stat
import subprocess
from pathlib import Path

import pytest

from install_helpers import REPO_DIR, install_context
from sbx_core.cli import SbxError
from sbx_core.layout import Layout
from sbx_install import install
from sbx_install.code_list import AGENT_CODE_ENTRY_LIST, SHARED_CODE_ENTRY_LIST

_SYSTEM_PATH = "/usr/bin:/bin"


# --------------------------------------------------------------------------------

def test_every_entry_names_a_layout_property_under_the_prefix(tmp_path):
    layout1 = Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "practices1", tmp_path / "home1")

    for entry in SHARED_CODE_ENTRY_LIST + AGENT_CODE_ENTRY_LIST:
        target_dir = getattr(layout1, entry.target_name)

        assert target_dir.is_relative_to(layout1.prefix_dir), entry

    assert len(SHARED_CODE_ENTRY_LIST) == 11
    assert len(AGENT_CODE_ENTRY_LIST) == 4


# --------------------------------------------------------------------------------

def test_the_shared_part_lands_with_its_modes_its_launcher_links_and_no_bytecode(tmp_path, capsys):
    prefix1 = place_part(tmp_path, [])

    captured = capsys.readouterr()
    placed_map = placed_tree_map(prefix1)

    assert placed_map["lib/sbx-core/sbx_core/layout.py"] == (0o644, "")
    assert placed_map["lib/sbx-install/sbx-install"] == (0o755, "")
    assert placed_map["lib/sbx-install/sbx_install/apt-packages.json"] == (0o644, "")
    assert placed_map["bin/sbx-run-agent"] == (0o755, "")
    assert placed_map["bin/sbx-install"] == (None, "../lib/sbx-install/sbx-install")
    assert placed_map["bin/sbx-init"] == (None, "../lib/sbx-init/sbx-init")
    assert placed_map["bin/sbx-selfcheck"] == (None, "../lib/sbx-selfcheck/sbx-selfcheck")

    for empty_dir_name in ["etc/init.d", "etc/selfcheck.d", "lib/sbx-agents", "agents/bin"]:
        assert placed_map[empty_dir_name] == (0o755, ""), empty_dir_name
        assert list((prefix1 / empty_dir_name).iterdir()) == [], empty_dir_name

    assert list(prefix1.rglob("__pycache__")) == []
    assert captured.out == f"placed the shared code: {regular_file_count(prefix1)} files\n"


# --------------------------------------------------------------------------------

def test_each_agent_part_lands_next_to_the_shared_part(tmp_path, capsys):
    prefix1 = place_part(tmp_path, [])
    shared_file_count = regular_file_count(prefix1)
    capsys.readouterr()

    place_part(tmp_path, ["--agent", "claude"])
    claude_out = capsys.readouterr().out
    claude_file_count = regular_file_count(prefix1) - shared_file_count
    place_part(tmp_path, ["--agent", "cursor"])
    cursor_out = capsys.readouterr().out
    cursor_file_count = regular_file_count(prefix1) - shared_file_count - claude_file_count

    placed_map = placed_tree_map(prefix1)

    assert placed_map["lib/sbx-agents/claude_shared.py"] == (0o644, "")
    assert placed_map["lib/sbx-agents/cursor_shared.py"] == (0o644, "")
    assert placed_map["etc/init.d/claude/050_gsd_sync.py"] == (0o644, "")
    assert placed_map["etc/selfcheck.d/cursor/030_agent_checks.py"] == (0o644, "")
    assert placed_map["bin/sbx-claude"] == (0o755, "")
    assert placed_map["bin/sbx-cursor"] == (0o755, "")
    assert claude_out == f"placed the claude code: {claude_file_count} files\n"
    assert cursor_out == f"placed the cursor code: {cursor_file_count} files\n"
    assert list(prefix1.rglob("__pycache__")) == []


# --------------------------------------------------------------------------------

def test_an_unknown_agent_is_refused_by_name_and_nothing_is_placed(tmp_path):
    with pytest.raises(SbxError) as error1:
        place_part(tmp_path, ["--agent", "agent1"])

    assert str(error1.value) == "unknown agent agent1; sbx-install knows claude and cursor"
    assert not (tmp_path / "prefix1").exists()


# --------------------------------------------------------------------------------

@pytest.mark.skipif(os.geteuid() == 0, reason="the launcher is refused only for a user other than root")
def test_the_placed_launchers_run_from_the_prefix(tmp_path):
    prefix1 = place_part(tmp_path, [])

    install_result = run_placed(prefix1 / "bin" / "sbx-install", ["apt"], tmp_path)
    init_result = run_placed(prefix1 / "bin" / "sbx-init", [], tmp_path)

    assert install_result.returncode == 1
    assert install_result.stderr == "sbx-install: runs as root only; run it again with sudo\n"
    assert init_result.returncode == 1
    assert init_result.stdout.startswith("FAIL: layout: SBX_PREFIX is not set")

    for result in [install_result, init_result]:
        assert "Traceback" not in result.stdout + result.stderr

    assert list(prefix1.rglob("__pycache__")) == []


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def place_part(tmp_path: Path, agent_argument_list: list[str]) -> Path:
    home1 = tmp_path / "home1"
    prefix1 = tmp_path / "prefix1"
    argument_list = [
        "code",
        "--from",
        str(REPO_DIR),
        "--prefix",
        str(prefix1),
        "--state-dir",
        str(tmp_path / "state1"),
        "--best-practices-dir",
        str(tmp_path / "practices1"),
    ]
    install._install(argument_list + agent_argument_list, {"HOME": str(home1)}, [], install_context(home1))

    return prefix1


# --------------------------------------------------------------------------------

def placed_tree_map(prefix_dir: Path) -> dict[str, tuple[int | None, str]]:
    placed_map = {}

    for path in sorted(prefix_dir.rglob("*")):
        relative_name = path.relative_to(prefix_dir).as_posix()

        if path.is_symlink():
            placed_map[relative_name] = (None, os.readlink(path))
        else:
            placed_map[relative_name] = (stat.S_IMODE(path.stat().st_mode), "")

    return placed_map


# --------------------------------------------------------------------------------

def regular_file_count(prefix_dir: Path) -> int:
    count = 0

    for path in prefix_dir.rglob("*"):
        if path.is_file() and not path.is_symlink():
            count += 1

    return count


# --------------------------------------------------------------------------------

def run_placed(launcher_file: Path, argument_list: list[str], tmp_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(launcher_file)] + argument_list,
        cwd=tmp_path,
        env={"PATH": _SYSTEM_PATH, "HOME": str(tmp_path / "home1")},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
