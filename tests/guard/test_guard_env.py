# --------------------------------------------------------------------------------
# Guard rules on the image environment: three roots and BASH_ENV, nothing else
# --------------------------------------------------------------------------------
# Every other variable comes from sbx-env.sh, which sbx-install writes from
# sbx_core.layout. A variable set by hand in a Dockerfile would drift from it.
# --------------------------------------------------------------------------------

import re
from pathlib import Path

from guard_helpers import (
    _LINTER_IMAGE_BIN_DIR,
    REPO_DIR,
    dockerfile_list,
    final_stage_instruction_list,
    line_list,
    relative_name,
)
from sbx_core.layout import ROOT_NAME_LIST, Layout
from sbx_install import install
from sbx_install.bashrc import bashrc_line_list

_BASH_ENV_NAME = "BASH_ENV"
_IMAGE_ROOT_BY_NAME_MAP = {
    "SBX_PREFIX": "/opt/sbx",
    "SBX_STATE_DIR": "/home/sandbox/workspace/state",
    "SBX_BEST_PRACTICES_DIR": "/home/sandbox/workspace/best-practices",
}
_SHELL_INSTRUCTION = 'SHELL ["/bin/bash", "-o", "pipefail", "-c"]'
_SENTINEL_START = 'RUN : "${SBX_ENV_LOADED:?'
_BASHRC_LOAD_LINE = "[ \"${SBX_ENV_LOADED:-}\" = 1 ] || . \"$SBX_PREFIX/etc/sbx-env.sh\""
_BASH_BASHRC = "/etc/bash.bashrc"
_TOOLS_RUN_PATTERN = re.compile(r'sbx-install"? tools')


# --------------------------------------------------------------------------------
# Rule the_dockerfiles_set_only_the_three_roots_and_bash_env: the ENV allow-list
# --------------------------------------------------------------------------------
# The base sets the three roots and BASH_ENV; the agent images set no ENV at all.
# --------------------------------------------------------------------------------

def test_the_dockerfiles_set_only_the_three_roots_and_bash_env():
    problem_list = []

    for dockerfile_path in dockerfile_list():
        expected_name_list = []

        if dockerfile_path == REPO_DIR / "base" / "Dockerfile":
            expected_name_list = ROOT_NAME_LIST + [_BASH_ENV_NAME]

        name_list = _env_name_list(dockerfile_path)

        if sorted(name_list) != sorted(expected_name_list):
            problem_list.append(f"{relative_name(dockerfile_path)}: ENV sets {name_list}, expected {expected_name_list}")

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# Rule the_roots_are_written_once: one ENV line holds each root path
# --------------------------------------------------------------------------------
# Everything else in a Dockerfile, comments included, says $SBX_PREFIX, $SBX_STATE_DIR
# or $SBX_BEST_PRACTICES_DIR. The linter runner in the guard helpers names the prefix
# bin directory once; it must follow the base ENV. The prefix is the same path on both
# layouts, so the installer's default prefix must equal the base ENV one.
# --------------------------------------------------------------------------------

def test_the_roots_are_written_once():
    problem_list = []
    base_value_by_name_map = _env_value_by_name_map(REPO_DIR / "base" / "Dockerfile")

    for name, expected_value in _IMAGE_ROOT_BY_NAME_MAP.items():
        if base_value_by_name_map.get(name) != expected_value:
            problem_list.append(f"base/Dockerfile: ENV {name} is {base_value_by_name_map.get(name)}, expected {expected_value}")

    for dockerfile_path in dockerfile_list():
        for line_number, line in enumerate(line_list(dockerfile_path), start=1):
            if _is_root_assignment(line):
                continue

            for root_path in _IMAGE_ROOT_BY_NAME_MAP.values():
                if root_path in line:
                    problem_list.append(f"{relative_name(dockerfile_path)}:{line_number}: names {root_path}: {line}")

    if _LINTER_IMAGE_BIN_DIR != f"{_IMAGE_ROOT_BY_NAME_MAP['SBX_PREFIX']}/bin":
        problem_list.append(f"guard_helpers.py: _LINTER_IMAGE_BIN_DIR is {_LINTER_IMAGE_BIN_DIR}, not the prefix bin directory")

    if install.DEFAULT_PREFIX_DIR != Path(_IMAGE_ROOT_BY_NAME_MAP["SBX_PREFIX"]):
        problem_list.append(
            f"sbx_install/install.py: DEFAULT_PREFIX_DIR is {install.DEFAULT_PREFIX_DIR}, "
            f"not the image SBX_PREFIX {_IMAGE_ROOT_BY_NAME_MAP['SBX_PREFIX']}"
        )

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# Rule bash_env_names_the_layout_env_file_and_the_next_step_asserts_it
# --------------------------------------------------------------------------------
# BASH_ENV points at the file the layout names. The tools RUN that writes it comes
# first: the installer from the bind-mounted source, with the three roots and --image.
# The next RUN stops the build if the file did not load; bash skips it silently.
# --------------------------------------------------------------------------------

def test_bash_env_names_the_layout_env_file_and_the_next_step_asserts_it():
    problem_list = []
    instruction_list = final_stage_instruction_list(REPO_DIR / "base" / "Dockerfile")
    layout = Layout(Path("/p1"), Path("/s1"), Path("/b1"), Path("/h1"))
    expected_value = "${SBX_PREFIX}/" + str(layout.env_file.relative_to(layout.prefix_dir))
    env_index = _bash_env_index(instruction_list)

    if env_index is None:
        problem_list.append("base/Dockerfile: no ENV BASH_ENV")
    else:
        if _env_value_by_name_map(REPO_DIR / "base" / "Dockerfile").get(_BASH_ENV_NAME) != expected_value:
            problem_list.append(f"base/Dockerfile: BASH_ENV is not {expected_value}")

        if not _tools_run_before(instruction_list, env_index):
            problem_list.append("base/Dockerfile: no sbx-install tools RUN with the three roots and --image before BASH_ENV")

        if env_index + 1 >= len(instruction_list) or not instruction_list[env_index + 1][1].startswith(_SENTINEL_START):
            problem_list.append(f"base/Dockerfile: the instruction after BASH_ENV is not a RUN starting {_SENTINEL_START}")

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# Rule every_dockerfile_runs_bash_with_pipefail_before_its_first_run
# --------------------------------------------------------------------------------
# An agent image does not rely on the base SHELL line, so each file states it.
# --------------------------------------------------------------------------------

def test_every_dockerfile_runs_bash_with_pipefail_before_its_first_run():
    problem_list = []

    for dockerfile_path in dockerfile_list():
        shell_seen = False

        for line_number, instruction in final_stage_instruction_list(dockerfile_path):
            if instruction == _SHELL_INSTRUCTION:
                shell_seen = True
            elif instruction.startswith("RUN ") and not shell_seen:
                problem_list.append(f"{relative_name(dockerfile_path)}:{line_number}: RUN before the SHELL line")
                break

        if not shell_seen:
            problem_list.append(f"{relative_name(dockerfile_path)}: no {_SHELL_INSTRUCTION}")

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# Rule only_the_installer_writes_bash_bashrc
# --------------------------------------------------------------------------------
# Interactive shells read bash.bashrc, not BASH_ENV; the installer writes its lines. A
# line there that exports a value would be a second source of the layout.
# --------------------------------------------------------------------------------

def test_only_the_installer_writes_bash_bashrc():
    problem_list = []

    for dockerfile_path in dockerfile_list():
        for line_number, instruction in final_stage_instruction_list(dockerfile_path):
            if _BASH_BASHRC in instruction:
                problem_list.append(f"{relative_name(dockerfile_path)}:{line_number}: names {_BASH_BASHRC}")

    bashrc_line_list1 = bashrc_line_list(Layout(Path("/p1"), Path("/s1"), Path("/b1"), Path("/h1")))

    if bashrc_line_list1[0] != _BASHRC_LOAD_LINE:
        problem_list.append(f"the installer's first {_BASH_BASHRC} line is not {_BASHRC_LOAD_LINE}")

    for line in bashrc_line_list1:
        if "export " in line:
            problem_list.append(f"the installer's {_BASH_BASHRC} line exports: {line}")

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def _env_assignment_list(path: Path) -> list[str]:
    assignment_list = []

    for _, instruction in final_stage_instruction_list(path):
        if instruction.startswith("ENV "):
            assignment_list += instruction.split()[1:]

    return assignment_list


# --------------------------------------------------------------------------------

def _env_name_list(path: Path) -> list[str]:
    name_list = []

    for assignment in _env_assignment_list(path):
        name_list.append(assignment.split("=", 1)[0])

    return name_list


# --------------------------------------------------------------------------------

def _env_value_by_name_map(path: Path) -> dict[str, str]:
    value_by_name_map = {}

    for assignment in _env_assignment_list(path):
        name, value = assignment.split("=", 1)
        value_by_name_map[name] = value

    return value_by_name_map


# --------------------------------------------------------------------------------

def _is_root_assignment(line: str) -> bool:
    stripped = line.strip()

    if stripped.startswith("ENV "):
        stripped = stripped[len("ENV "):]

    for name in ROOT_NAME_LIST:
        if stripped.startswith(f"{name}="):
            return True

    return False


# --------------------------------------------------------------------------------

def _bash_env_index(instruction_list: list[tuple[int, str]]) -> int | None:
    index = 0

    for _, instruction in instruction_list:
        if instruction.startswith(f"ENV {_BASH_ENV_NAME}="):
            return index

        index += 1

    return None


# --------------------------------------------------------------------------------

def _tools_run_before(instruction_list: list[tuple[int, str]], env_index: int) -> bool:
    for _, instruction in instruction_list[:env_index]:
        if not instruction.startswith("RUN ") or not _TOOLS_RUN_PATTERN.search(instruction):
            continue

        has_all_options = True

        for option in ("--prefix", "--state-dir", "--best-practices-dir", "--image"):
            if option not in instruction:
                has_all_options = False

        if has_all_options:
            return True

    return False
