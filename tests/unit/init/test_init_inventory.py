# --------------------------------------------------------------------------------
# Tests of the init step inventory
# --------------------------------------------------------------------------------
# They pin the merged step order of each image, the file and step name rules and
# where the installer's code list puts sbx-init and the steps. The steps load
# through the runner's own collector.
# --------------------------------------------------------------------------------

import re
import shutil
import stat
from pathlib import Path

import pytest

import init_runner
from agent_specs import AGENT_SPEC_BY_NAME_MAP
from init_helpers import REPO_DIR, place_all_code

NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_FILE_PATTERN = re.compile(r"^[0-9]{3}_[a-z0-9_]+\.py$")
SHARED_STEPS_DIR = REPO_DIR / "base" / "init" / "steps"
STEP_ORDER_BY_AGENT_MAP = {
    "claude": [
        "state-dirs",
        "home-links",
        "claude-home-links",
        "claude-gsd-sync",
        "state-owner",
        "claude-best-practices-links",
    ],
    "cursor": [
        "state-dirs",
        "home-links",
        "cursor-home-links",
        "cursor-gsd-sync",
        "cursor-self-update-off",
        "state-owner",
        "cursor-best-practices-links",
    ],
}


# --------------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------------

def agent_step_file_list(agent_name: str) -> list[Path]:
    return sorted((REPO_DIR / agent_name / "init").glob("*.py"))


# --------------------------------------------------------------------------------

def all_step_file_list() -> list[Path]:
    step_file_list = sorted(SHARED_STEPS_DIR.glob("*.py"))

    for agent_name in STEP_ORDER_BY_AGENT_MAP:
        step_file_list.extend(agent_step_file_list(agent_name))

    return step_file_list


# --------------------------------------------------------------------------------

def collected_name_list(tmp_path: Path, agent_name: str) -> list[str]:
    agents1 = tmp_path / "agents1"
    shutil.copytree(REPO_DIR / agent_name / "init", agents1 / agent_name)

    return [step.name for step in init_runner.collect_steps(SHARED_STEPS_DIR, agents1)]


# --------------------------------------------------------------------------------

def python_file_name_list(dir_path: Path) -> list[str]:
    name_list = []

    for python_file in sorted(dir_path.glob("*.py")):
        name_list.append(python_file.name)

    return name_list


# --------------------------------------------------------------------------------
# Order and names
# --------------------------------------------------------------------------------

@pytest.mark.parametrize("agent_name", ["claude", "cursor"])
def test_the_merged_steps_of_an_image_run_in_the_fixed_order(tmp_path, agent_name):
    assert collected_name_list(tmp_path, agent_name) == STEP_ORDER_BY_AGENT_MAP[agent_name]


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("agent_name", ["claude", "cursor"])
def test_each_image_runs_the_step_count_the_host_run_expects(tmp_path, agent_name):
    assert len(collected_name_list(tmp_path, agent_name)) == AGENT_SPEC_BY_NAME_MAP[agent_name].init_step_count


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("agent_name", ["claude", "cursor"])
def test_no_step_of_an_image_is_a_load_failure(tmp_path, agent_name):
    for name in collected_name_list(tmp_path, agent_name):
        assert not name.startswith("load-")


# --------------------------------------------------------------------------------

def test_every_step_file_name_has_a_three_digit_order_prefix():
    for step_file in all_step_file_list():
        assert NAME_FILE_PATTERN.match(step_file.name), step_file


# --------------------------------------------------------------------------------

def test_every_step_file_defines_a_step_list():
    for step_file in all_step_file_list():
        line_list = step_file.read_text().splitlines()
        has_step_list = False

        for line in line_list:
            if line.startswith("STEP_LIST"):
                has_step_list = True

        assert has_step_list, step_file


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("agent_name", ["claude", "cursor"])
def test_no_three_digit_prefix_repeats_within_one_image(agent_name):
    prefix_list = []

    for step_file in sorted(SHARED_STEPS_DIR.glob("*.py")) + agent_step_file_list(agent_name):
        prefix_list.append(step_file.name[:3])

    assert len(prefix_list) == len(set(prefix_list))


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("agent_name", ["claude", "cursor"])
def test_every_step_name_is_well_formed(tmp_path, agent_name):
    for name in collected_name_list(tmp_path, agent_name):
        assert NAME_PATTERN.match(name), name


# --------------------------------------------------------------------------------
# Where the installer puts the steps
# --------------------------------------------------------------------------------

def test_the_installer_places_sbx_init_its_libraries_and_its_steps(tmp_path):
    layout = place_all_code(tmp_path)
    launcher = layout.init_lib_dir / "sbx-init"
    core_name_list = python_file_name_list(layout.core_package_dir)

    assert stat.S_IMODE(launcher.stat().st_mode) == 0o755
    assert (layout.bin_dir / "sbx-init").is_symlink()
    assert (layout.bin_dir / "sbx-init").resolve() == launcher.resolve()
    assert python_file_name_list(layout.init_lib_dir) == python_file_name_list(REPO_DIR / "base" / "init")
    assert python_file_name_list(layout.init_steps_dir) == python_file_name_list(SHARED_STEPS_DIR)
    assert core_name_list == python_file_name_list(REPO_DIR / "sbx_core")
    assert "step_files.py" in core_name_list


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("agent_name", ["claude", "cursor"])
def test_each_agent_part_places_its_own_steps(tmp_path, agent_name):
    layout = place_all_code(tmp_path)

    assert python_file_name_list(layout.agent_steps_dir / agent_name) == python_file_name_list(
        REPO_DIR / agent_name / "init"
    )


# --------------------------------------------------------------------------------

def test_the_base_dockerfile_has_no_entrypoint():
    assert "ENTRYPOINT" not in (REPO_DIR / "base" / "Dockerfile").read_text()


# --------------------------------------------------------------------------------

def test_compose_keeps_the_container_running_with_tini_and_no_entrypoint():
    text = (REPO_DIR / "compose.yml").read_text()
    code_line_list = []

    for line in text.splitlines():
        code_line_list.append(line.split("#")[0].strip())

    assert "init: true" in code_line_list
    assert 'command: ["sleep", "infinity"]' in code_line_list

    for code_line in code_line_list:
        assert not code_line.startswith("entrypoint:")
