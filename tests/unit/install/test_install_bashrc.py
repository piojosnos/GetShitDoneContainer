# --------------------------------------------------------------------------------
# Tests of the bash.bashrc lines the installer adds
# --------------------------------------------------------------------------------
# Each test writes its bash.bashrc file under tmp_path; the load test sources it in a
# real bash with an explicit, minimal environment.
# --------------------------------------------------------------------------------

import stat
import subprocess
from pathlib import Path

import pytest

from install_helpers import REPO_DIR, install_context, write_versions_file1
from sbx_core.layout import Layout
from sbx_install import install
from sbx_install.bashrc import add_bashrc_lines, bashrc_line_list
from sbx_install.env_file import write_env_file

_SYSTEM_PATH = "/usr/bin:/bin"
LOAD_LINE1 = '[ "${SBX_ENV_LOADED:-}" = 1 ] || . "$SBX_PREFIX/etc/sbx-env.sh"'
VERSIONS_LINE1 = 'cat "$SBX_PREFIX/etc/tool-versions"'


@pytest.mark.parametrize("prefix_name", ["/opt/sbx", "/p1/sub1"])
def test_the_lines_load_the_env_file_then_print_the_versions_line_for_any_prefix(prefix_name):
    layout1 = Layout(Path(prefix_name), Path("/s1"), Path("/b1"), Path("/h1"))

    line_list = bashrc_line_list(layout1)

    assert line_list == [LOAD_LINE1, VERSIONS_LINE1]

    for line in line_list:
        assert "export" not in line


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "start_text, expected_text",
    [
        (None, f"{LOAD_LINE1}\n{VERSIONS_LINE1}\n"),
        (f"other1\n{LOAD_LINE1}\n", f"other1\n{LOAD_LINE1}\n{VERSIONS_LINE1}\n"),
        ("other1", f"other1\n{LOAD_LINE1}\n{VERSIONS_LINE1}\n"),
    ],
)
def test_only_the_missing_lines_are_appended_after_what_is_there(tmp_path, start_text, expected_text):
    bashrc1 = tmp_path / "bash.bashrc1"

    if start_text is not None:
        bashrc1.write_text(start_text, encoding="utf-8")

    add_bashrc_lines(bashrc1, [LOAD_LINE1, VERSIONS_LINE1])

    assert bashrc1.read_text(encoding="utf-8") == expected_text


# --------------------------------------------------------------------------------

def test_a_new_file_has_mode_644_and_a_second_call_leaves_its_bytes(tmp_path):
    bashrc1 = tmp_path / "bash.bashrc1"
    add_bashrc_lines(bashrc1, [LOAD_LINE1, VERSIONS_LINE1])
    first_bytes = bashrc1.read_bytes()

    add_bashrc_lines(bashrc1, [LOAD_LINE1, VERSIONS_LINE1])

    assert bashrc1.read_bytes() == first_bytes
    assert stat.S_IMODE(bashrc1.stat().st_mode) == 0o644


# --------------------------------------------------------------------------------

def test_a_bash_that_sources_the_file_loads_the_env_file_and_prints_the_line_once(tmp_path):
    layout1 = Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "practices1", tmp_path / "home1")
    write_env_file(layout1, {"BEST_PRACTICES_REPO_URL": "https://example.invalid/practices1.git"}, False)
    layout1.tool_versions_file.write_text("tool1 1.0.0 | gsd 1.15.0\n", encoding="utf-8")
    bashrc1 = tmp_path / "bash.bashrc1"
    add_bashrc_lines(bashrc1, bashrc_line_list(layout1))

    result = subprocess.run(
        ["bash", "-c", '. "$1"; echo "loaded=$SBX_ENV_LOADED"', "_", str(bashrc1)],
        env={"PATH": _SYSTEM_PATH, "HOME": str(tmp_path / "home1"), "SBX_PREFIX": str(layout1.prefix_dir)},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == "tool1 1.0.0 | gsd 1.15.0\nloaded=1\n"
    assert result.stderr == ""


# --------------------------------------------------------------------------------

def test_a_tools_run_then_a_code_run_leave_each_line_once(tmp_path):
    versions1 = write_versions_file1(tmp_path / "versions1.env")
    home1 = tmp_path / "home1"
    root_argument_list = [
        "--prefix",
        str(tmp_path / "prefix1"),
        "--state-dir",
        str(tmp_path / "state1"),
        "--best-practices-dir",
        str(tmp_path / "practices1"),
        "--versions",
        str(versions1),
    ]
    context1 = install_context(home1)

    install._install(["tools"] + root_argument_list, {"HOME": str(home1)}, [], context1)
    install._install(["code", "--from", str(REPO_DIR)] + root_argument_list, {"HOME": str(home1)}, [], context1)

    assert context1.bashrc_file.read_text(encoding="utf-8") == f"{LOAD_LINE1}\n{VERSIONS_LINE1}\n"
    assert not home1.exists()
