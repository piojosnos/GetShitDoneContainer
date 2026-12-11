# --------------------------------------------------------------------------------
# Tests of the layout environment check
# --------------------------------------------------------------------------------
# Each test loads a real env file in a real bash and compares the resulting
# environment with the layout.
# --------------------------------------------------------------------------------

import subprocess
from pathlib import Path

from helpers import load_shared_check
from sbx_core.layout import Layout
from sbx_install.env_file import write_env_file

env_layout = load_shared_check("110_env_layout")


# --------------------------------------------------------------------------------
# The layout environment
# --------------------------------------------------------------------------------

def test_the_environment_of_a_shell_that_loaded_the_env_file_passes(tmp_path):
    layout1 = make_layout(tmp_path)
    environment1 = environment_after_loading(layout1)

    result = env_layout.env_layout_result(layout1, layout1.extra_ca_file.is_file(), environment1)

    assert result.passed
    assert f"GH_CONFIG_DIR={layout1.state_dir}/gh" in result.detail
    assert f"JAVA_HOME={layout1.prefix_dir}/tools/jdk" in result.detail


# --------------------------------------------------------------------------------

def test_one_changed_variable_fails_naming_it(tmp_path):
    layout1 = make_layout(tmp_path)
    environment1 = environment_after_loading(layout1)
    environment1["GH_CONFIG_DIR"] = "/elsewhere1"

    result = env_layout.env_layout_result(layout1, layout1.extra_ca_file.is_file(), environment1)

    assert not result.passed
    assert result.detail == f"GH_CONFIG_DIR is '/elsewhere1', expected '{layout1.state_dir}/gh'"


# --------------------------------------------------------------------------------

def test_a_path_without_the_bin_dir_fails(tmp_path):
    layout1 = make_layout(tmp_path)
    environment1 = environment_after_loading(layout1)
    environment1["PATH"] = "/usr/bin:/bin"

    result = env_layout.env_layout_result(layout1, layout1.extra_ca_file.is_file(), environment1)

    assert not result.passed
    assert result.detail == f"PATH does not hold {layout1.prefix_dir}/bin"


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def make_layout(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "best-practices1", tmp_path / "home1")


# --------------------------------------------------------------------------------

def environment_after_loading(layout: Layout) -> dict[str, str]:
    env_file = write_env_file(layout, {"BEST_PRACTICES_REPO_URL": "url1"}, True)
    result = subprocess.run(
        ["bash", "-c", '. "$1"; env -0', "_", str(env_file)],
        env={"PATH": "/usr/bin:/bin", "HOME": str(layout.home_dir)},
        capture_output=True,
        text=True,
        check=True,
    )
    environment_map = {}

    for entry in result.stdout.split("\0"):
        if "=" in entry:
            name, value = entry.split("=", 1)
            environment_map[name] = value

    return environment_map
