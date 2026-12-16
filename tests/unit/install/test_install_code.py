# --------------------------------------------------------------------------------
# Tests of sbx-install code: our own files from the checkout into the prefix
# --------------------------------------------------------------------------------
# Most tests place the real checkout into a prefix under tmp_path, in process as an
# injected root; the refusal tests place a small checkout of their own.
# --------------------------------------------------------------------------------

import io
import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from install_helpers import REPO_DIR, install_context, write_versions_file1
from sbx_core.cli import SbxError
from sbx_core.layout import AGENT_CONFIG_NAME_BY_AGENT_MAP, Layout
from sbx_install import install
from sbx_install.code import place_code
from sbx_install.code_list import AGENT_CODE_ENTRY_LIST, SHARED_CODE_ENTRY_LIST, CodeEntry

_SYSTEM_PATH = "/usr/bin:/bin"
_CHECKOUT_DIR_NAME_LIST = ["base", "sbx_core", "claude", "cursor"]
_GIT_MODE_BY_MODE_MAP = {0o644: "100644", 0o755: "100755"}

# The Dockerfiles are Docker's; the managed settings stay a Dockerfile copy until the
# installer generates them.
NOT_INSTALLED_LIST = ["base/Dockerfile", "claude/Dockerfile", "cursor/Dockerfile", "claude/managed-settings.json"]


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
    assert captured.out == (
        f"placed the shared code: {regular_file_count(prefix1) - 1} files\nwrote {prefix1 / 'etc' / 'tool-versions'}\n"
    )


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
    assert claude_out == f"placed the claude code: {claude_file_count} files\nwrote {prefix1 / 'etc' / 'tool-versions'}\n"
    assert cursor_out == f"placed the cursor code: {cursor_file_count} files\nwrote {prefix1 / 'etc' / 'tool-versions'}\n"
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

@pytest.mark.parametrize(
    "link_name, link_text, source_pattern",
    [
        ("pkg1/a2.py", "a1.py", "pkg1/*.py"),
        ("pkg2", "pkg1", "pkg2/*.py"),
    ],
)
def test_a_linked_source_or_source_dir_is_refused_by_name_and_nothing_is_placed(
    tmp_path, link_name, link_text, source_pattern
):
    checkout1 = tmp_path / "checkout1"
    write_source(checkout1 / "pkg1" / "a1.py", "value1 = 1\n")
    (checkout1 / link_name).symlink_to(link_text)
    entry_list = [CodeEntry(source_pattern, "core_package_dir", 0o644)]

    with pytest.raises(SbxError) as error1:
        place_small_checkout(tmp_path, checkout1, entry_list)

    assert str(error1.value) == f"{checkout1 / link_name} is a link; sbx-install copies regular files only"
    assert not (tmp_path / "prefix1").exists()


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "source_pattern, message_template",
    [
        ("pkg1/*", "{checkout}/pkg1/sub1 is not a regular file; sbx-install copies regular files only"),
        ("pkg2/*.py", "pkg2/*.py matches no file in {checkout}"),
    ],
)
def test_a_pattern_that_matches_a_directory_or_nothing_is_refused_and_nothing_is_placed(
    tmp_path, source_pattern, message_template
):
    checkout1 = tmp_path / "checkout1"
    write_source(checkout1 / "pkg1" / "a1.py", "value1 = 1\n")
    (checkout1 / "pkg1" / "sub1").mkdir()
    entry_list = [CodeEntry(source_pattern, "core_package_dir", 0o644)]

    with pytest.raises(SbxError) as error1:
        place_small_checkout(tmp_path, checkout1, entry_list)

    assert str(error1.value) == message_template.format(checkout=checkout1)
    assert not (tmp_path / "prefix1").exists()


# --------------------------------------------------------------------------------

def test_a_syntax_error_is_refused_with_its_file_and_line_and_nothing_is_placed(tmp_path):
    checkout1 = tmp_path / "checkout1"
    write_source(checkout1 / "pkg1" / "a1.py", "value1 = 1\n")
    write_source(checkout1 / "pkg1" / "a3.py", "value3 = 3\ndef broken(:\n")
    entry_list = [CodeEntry("pkg1/*.py", "core_package_dir", 0o644)]

    with pytest.raises(SbxError) as error1:
        place_small_checkout(tmp_path, checkout1, entry_list)

    assert str(error1.value).startswith(f"{checkout1 / 'pkg1' / 'a3.py'}:2: ")
    assert not (tmp_path / "prefix1").exists()


# --------------------------------------------------------------------------------

def test_the_list_places_every_tracked_file_of_our_code_and_no_other_file():
    tracked_name_set = set(tracked_mode_by_name_map())
    listed_name_set = set(listed_mode_by_name_map())

    assert set(NOT_INSTALLED_LIST) <= tracked_name_set
    assert sorted(tracked_name_set - set(NOT_INSTALLED_LIST) - listed_name_set) == []
    assert sorted(listed_name_set - tracked_name_set) == []
    assert sorted(listed_name_set & set(NOT_INSTALLED_LIST)) == []


# --------------------------------------------------------------------------------

def test_an_entry_has_mode_755_exactly_when_git_tracks_its_files_as_executable():
    git_mode_by_name_map = tracked_mode_by_name_map()
    listed_map = listed_mode_by_name_map()
    wrong_mode_list = []

    for name, mode in listed_map.items():
        git_mode = git_mode_by_name_map.get(name, "not tracked by git")

        if git_mode != _GIT_MODE_BY_MODE_MAP[mode]:
            wrong_mode_list.append(f"{name}: the list gives {mode:o}, git has {git_mode}")

    assert listed_map
    assert wrong_mode_list == []


# --------------------------------------------------------------------------------

def test_a_rerun_gives_the_same_tree_and_the_same_line(tmp_path, capsys):
    prefix1 = place_part(tmp_path, [])
    first_out = capsys.readouterr().out
    first_map = placed_tree_map(prefix1)

    place_part(tmp_path, [])

    assert capsys.readouterr().out == first_out
    assert placed_tree_map(prefix1) == first_map


# --------------------------------------------------------------------------------

def test_a_rerun_removes_a_step_the_checkout_dropped_and_keeps_other_files_in_bin(tmp_path):
    checkout1 = copy_checkout(tmp_path)
    prefix1 = place_part(tmp_path, [], checkout1)
    (checkout1 / "base" / "init" / "steps" / "020_home_links.py").unlink()
    (prefix1 / "bin" / "extra1").write_text("extra1\n", encoding="utf-8")

    place_part(tmp_path, [], checkout1)

    assert (prefix1 / "lib" / "sbx-init" / "steps" / "010_state_dirs.py").is_file()
    assert not (prefix1 / "lib" / "sbx-init" / "steps" / "020_home_links.py").exists()
    assert (prefix1 / "bin" / "extra1").read_text(encoding="utf-8") == "extra1\n"


# --------------------------------------------------------------------------------

def test_placing_one_agent_again_keeps_the_other_agents_files(tmp_path):
    prefix1 = place_part(tmp_path, ["--agent", "claude"])
    place_part(tmp_path, ["--agent", "cursor"])
    cursor_steps_map = placed_tree_map(prefix1 / "etc" / "init.d" / "cursor")

    place_part(tmp_path, ["--agent", "claude"])

    assert (prefix1 / "lib" / "sbx-agents" / "cursor_shared.py").is_file()
    assert (prefix1 / "bin" / "sbx-cursor").is_file()
    assert cursor_steps_map
    assert placed_tree_map(prefix1 / "etc" / "init.d" / "cursor") == cursor_steps_map


# --------------------------------------------------------------------------------

def test_a_rerun_of_one_agent_removes_its_dropped_step_and_leaves_the_other_agent(tmp_path):
    checkout1 = copy_checkout(tmp_path)
    prefix1 = place_part(tmp_path, ["--agent", "claude"], checkout1)
    place_part(tmp_path, ["--agent", "cursor"], checkout1)
    cursor_steps_map = placed_tree_map(prefix1 / "etc" / "init.d" / "cursor")
    (checkout1 / "claude" / "init" / "050_gsd_sync.py").unlink()

    place_part(tmp_path, ["--agent", "claude"], checkout1)

    assert (prefix1 / "etc" / "init.d" / "claude" / "030_home_links.py").is_file()
    assert not (prefix1 / "etc" / "init.d" / "claude" / "050_gsd_sync.py").exists()
    assert placed_tree_map(prefix1 / "etc" / "init.d" / "cursor") == cursor_steps_map


# --------------------------------------------------------------------------------

def test_a_loose_umask_leaves_no_placed_code_writable_by_group_or_others(tmp_path):
    original_umask = os.umask(0o000)

    try:
        prefix1 = place_part(tmp_path, [])
    finally:
        os.umask(original_umask)

    path_list = [prefix1] + list(prefix1.rglob("*"))
    wrong_mode_list = []

    for path1 in path_list:
        if path1.is_symlink():
            continue

        mode = stat.S_IMODE(path1.stat().st_mode)

        if mode & 0o022 or (path1.is_dir() and mode != 0o755):
            wrong_mode_list.append(f"{path1}: {mode:o}")

    assert len(path_list) > 5
    assert wrong_mode_list == []


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def place_part(tmp_path: Path, agent_argument_list: list[str], checkout_dir: Path = REPO_DIR) -> Path:
    home1 = tmp_path / "home1"
    prefix1 = tmp_path / "prefix1"
    versions1 = write_versions_file1(tmp_path / "versions1.env")
    argument_list = [
        "code",
        "--from",
        str(checkout_dir),
        "--versions",
        str(versions1),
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


# --------------------------------------------------------------------------------

def write_source(source_file: Path, text: str) -> None:
    source_file.parent.mkdir(parents=True, exist_ok=True)
    source_file.write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------------

def place_small_checkout(tmp_path: Path, checkout_dir: Path, entry_list: list[CodeEntry]) -> None:
    layout1 = Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "practices1", tmp_path / "home1")

    place_code(checkout_dir, layout1, entry_list, [], "", io.StringIO())


# --------------------------------------------------------------------------------

def tracked_mode_by_name_map() -> dict[str, str]:
    completed = subprocess.run(
        ["git", "ls-files", "-s", "-z"] + _CHECKOUT_DIR_NAME_LIST,
        cwd=REPO_DIR,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr

    mode_by_name_map = {}

    for record in completed.stdout.split("\0"):
        if not record:
            continue

        info, name = record.split("\t", 1)
        mode_by_name_map[name] = info.split()[0]

    assert mode_by_name_map, "git lists no file"

    return mode_by_name_map


# --------------------------------------------------------------------------------

def listed_mode_by_name_map() -> dict[str, int]:
    mode_by_name_map = {}
    part_list = [(SHARED_CODE_ENTRY_LIST, "")]

    for agent_name in AGENT_CONFIG_NAME_BY_AGENT_MAP:
        part_list.append((AGENT_CODE_ENTRY_LIST, agent_name))

    for entry_list, agent_name in part_list:
        for entry in entry_list:
            for source_file in REPO_DIR.glob(entry.source_pattern.format(agent=agent_name)):
                mode_by_name_map[source_file.relative_to(REPO_DIR).as_posix()] = entry.mode

    return mode_by_name_map


# --------------------------------------------------------------------------------

def copy_checkout(tmp_path: Path) -> Path:
    checkout1 = tmp_path / "checkout1"

    for dir_name in _CHECKOUT_DIR_NAME_LIST:
        shutil.copytree(REPO_DIR / dir_name, checkout1 / dir_name, ignore=shutil.ignore_patterns("__pycache__"))

    return checkout1
