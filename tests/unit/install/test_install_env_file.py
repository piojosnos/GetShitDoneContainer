# --------------------------------------------------------------------------------
# Tests of sbx-env.sh: the layout as a shell file every bash loads
# --------------------------------------------------------------------------------
# Each test writes the file into a temp directory and loads it in a real bash with
# an explicit, minimal environment.
# --------------------------------------------------------------------------------

import os
import subprocess
from pathlib import Path

from sbx_core.layout import Layout, layout_value_by_name_map
from sbx_install.env_file import write_env_file

_SYSTEM_PATH = "/usr/bin:/bin"
_URL1 = "https://example.invalid/practices1.git"


# --------------------------------------------------------------------------------

def test_a_bare_bash_exports_exactly_the_value_map_and_the_pins_with_quoted_roots(tmp_path):
    layout1 = quoted_layout(tmp_path)
    env_file1 = write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": _URL1}, True)
    baseline_map = environment_after(layout1.home_dir, None)

    loaded_map = environment_after(layout1.home_dir, env_file1)

    expected_map = layout_value_by_name_map(layout1, True, layout1.extra_ca_file.is_file())
    expected_map["BEST_PRACTICES_REPO_URL"] = _URL1

    for name, value in expected_map.items():
        assert loaded_map[name] == value, name

    added_name_set = set(loaded_map) - set(baseline_map)

    assert added_name_set == set(expected_map)
    assert loaded_map["PATH"] == f"{layout1.bin_dir}:{_SYSTEM_PATH}"


# --------------------------------------------------------------------------------

def test_sourcing_the_file_again_in_a_nested_bash_keeps_one_bin_entry(tmp_path):
    layout1 = quoted_layout(tmp_path)
    env_file1 = write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": _URL1}, False)

    result = run_bash(
        layout1.home_dir,
        '. "$1"; bash -c \'. "$1"; printf %s "$PATH"\' _ "$1"',
        env_file1,
    )

    assert result.stdout == f"{layout1.bin_dir}:{_SYSTEM_PATH}"


# --------------------------------------------------------------------------------

def test_a_pin_set_by_the_caller_is_kept_and_a_layout_path_is_not(tmp_path):
    layout1 = quoted_layout(tmp_path)
    env_file1 = write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": "url 1'x"}, False)

    result = run_bash(
        layout1.home_dir,
        'bash -c \'. "$1"; printf "%s|" "$BEST_PRACTICES_REPO_URL"\' _ "$1"; '
        'export BEST_PRACTICES_REPO_URL=url2 GH_CONFIG_DIR=/elsewhere1; . "$1"; '
        'printf "%s|%s" "$BEST_PRACTICES_REPO_URL" "$GH_CONFIG_DIR"',
        env_file1,
    )

    assert result.stdout == f"url 1'x|url2|{layout1.state_dir / 'gh'}"


# --------------------------------------------------------------------------------

def test_sourcing_under_strict_mode_prints_nothing(tmp_path):
    layout1 = quoted_layout(tmp_path)
    env_file1 = write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": _URL1}, True)

    result = run_bash(layout1.home_dir, '. "$1"', env_file1, strict=True)

    assert result.returncode == 0
    assert result.stdout == ""
    assert result.stderr == ""


# --------------------------------------------------------------------------------

def test_the_init_marker_follows_the_home_of_the_loading_shell(tmp_path):
    layout1 = quoted_layout(tmp_path)
    env_file1 = write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": _URL1}, False)
    home2 = tmp_path / "home2"

    loaded_map = environment_after(home2, env_file1)

    assert loaded_map["SBX_INIT_MARKER"] == str(home2 / ".sbx-init-done")


# --------------------------------------------------------------------------------

def test_a_rerun_replaces_the_file_whole_with_mode_644_and_leaves_no_temp_file(tmp_path):
    layout1 = quoted_layout(tmp_path)
    write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": _URL1}, True)

    env_file1 = write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": "url2"}, False)

    text = env_file1.read_text(encoding="utf-8")

    assert "url2" in text
    assert _URL1 not in text
    assert "LANG" not in text
    assert env_file1.stat().st_mode & 0o777 == 0o644
    assert os.listdir(env_file1.parent) == ["sbx-env.sh"]


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def quoted_layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "p 1" / "it's", tmp_path / "state1", tmp_path / "practices1", tmp_path / "home1")


# --------------------------------------------------------------------------------

def run_bash(home_dir: Path, script: str, env_file: Path | None, strict: bool = False) -> subprocess.CompletedProcess:
    command_list = ["bash"]

    if strict:
        command_list.append("-eu")

    command_list += ["-c", script, "_"]

    if env_file is not None:
        command_list.append(str(env_file))

    return subprocess.run(
        command_list,
        env={"PATH": _SYSTEM_PATH, "HOME": str(home_dir)},
        capture_output=True,
        text=True,
        check=False,
    )


# --------------------------------------------------------------------------------

def environment_after(home_dir: Path, env_file: Path | None) -> dict[str, str]:
    script = '. "$1"; env -0' if env_file is not None else "env -0"
    result = run_bash(home_dir, script, env_file)
    environment_map = {}

    for entry in result.stdout.split("\0"):
        if "=" in entry:
            name, value = entry.split("=", 1)
            environment_map[name] = value

    return environment_map
