# --------------------------------------------------------------------------------
# sbx-install: reads the arguments and runs the subcommand
# --------------------------------------------------------------------------------
# The launcher calls main; apt.py, tools.py and env_file.py hold the work. The image puts this file
# in /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import platform
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from sbx_core.cli import UsageError, run_command
from sbx_core.layout import PIN_NAME_LIST, Layout, environment_path
from sbx_core.pins import read_pins
from sbx_install.apt import APT_PACKAGES_FILE, install_apt_packages
from sbx_install.env_file import write_env_file
from sbx_install.pins import required_pin
from sbx_install.tool_specs import TOOL_SPEC_LIST, ToolSpec
from sbx_install.tools import install_tools


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

COMMAND_NAME = "sbx-install"
_USAGE_TEXT = (
    "apt | sbx-install [tools] [--prefix DIR] [--state-dir DIR] [--best-practices-dir DIR] "
    "[--image] --versions FILE"
)
_VALUE_OPTION_LIST = ["--prefix", "--state-dir", "--best-practices-dir", "--versions"]
_IMAGE_OPTION = "--image"

# The only defaults of the layout: where a user install puts each root under HOME.
# The image names all three roots, so none of these applies there.
_USER_ROOT_NAME_BY_OPTION_MAP = {
    "--prefix": ".sbx",
    "--state-dir": ".sbx-state",
    "--best-practices-dir": "best-practices",
}


# --------------------------------------------------------------------------------
# The arguments
# --------------------------------------------------------------------------------
# Three forms: apt; tools with its options; the options alone for both. --versions is
# required; the three roots are optional; each option comes once, in any order, and
# --image is a flag that adds the settings only the image needs.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class InstallRequest:
    run_apt: bool
    run_tools: bool
    versions_file: Path | None
    prefix_dir: Path | None
    state_dir: Path | None
    best_practices_dir: Path | None
    image: bool


# --------------------------------------------------------------------------------

def parse_arguments(argument_list: list[str]) -> InstallRequest:
    if not argument_list:
        raise UsageError(_USAGE_TEXT)

    if argument_list[0] == "apt":
        return _parse_apt(argument_list)

    if argument_list[0] == "tools":
        return _parse_tools(argument_list[1:], False)

    if argument_list[0].startswith("--"):
        return _parse_tools(argument_list, True)

    raise UsageError(_USAGE_TEXT)


# --------------------------------------------------------------------------------

def _parse_apt(argument_list: list[str]) -> InstallRequest:
    if len(argument_list) != 1:
        raise UsageError(_USAGE_TEXT)

    return InstallRequest(True, False, None, None, None, None, False)


# --------------------------------------------------------------------------------

def _parse_tools(option_list: list[str], run_apt: bool) -> InstallRequest:
    value_by_option_map: dict[str, str] = {}
    image = False
    index = 0

    while index < len(option_list):
        option = option_list[index]

        if option == _IMAGE_OPTION and not image:
            image = True
            index += 1
            continue

        if option not in _VALUE_OPTION_LIST or option in value_by_option_map:
            raise UsageError(_USAGE_TEXT)

        if index + 1 >= len(option_list):
            raise UsageError(_USAGE_TEXT)

        value_by_option_map[option] = option_list[index + 1]
        index += 2

    if "--versions" not in value_by_option_map:
        raise UsageError(_USAGE_TEXT)

    return InstallRequest(
        run_apt,
        True,
        Path(value_by_option_map["--versions"]),
        _optional_path(value_by_option_map, "--prefix"),
        _optional_path(value_by_option_map, "--state-dir"),
        _optional_path(value_by_option_map, "--best-practices-dir"),
        image,
    )


# --------------------------------------------------------------------------------

def _optional_path(value_by_option_map: dict[str, str], option: str) -> Path | None:
    if option not in value_by_option_map:
        return None

    return Path(value_by_option_map[option])


# --------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------

def main(argument_list: list[str]) -> int:
    return run_command(COMMAND_NAME, partial(_install, argument_list, os.environ, TOOL_SPEC_LIST))


# --------------------------------------------------------------------------------

def _install(
    argument_list: list[str],
    environment_map: Mapping[str, str],
    tool_spec_list: list[ToolSpec],
) -> None:
    request = parse_arguments(argument_list)

    if request.run_apt:
        install_apt_packages(APT_PACKAGES_FILE, os.geteuid() == 0)

    if request.run_tools:
        layout = _layout_of(request, environment_map)
        install_tools(layout.prefix_dir, request.versions_file, tool_spec_list, platform.machine(), sys.stdout)
        _write_env_file(layout, request)


# --------------------------------------------------------------------------------
# The env file
# --------------------------------------------------------------------------------
# A root the request does not give falls back to its place under HOME: the user-install
# default.
# --------------------------------------------------------------------------------

def _layout_of(request: InstallRequest, environment_map: Mapping[str, str]) -> Layout:
    home_dir = environment_path(environment_map, "HOME")
    given_dir_by_option_map = {
        "--prefix": request.prefix_dir,
        "--state-dir": request.state_dir,
        "--best-practices-dir": request.best_practices_dir,
    }
    root_dir_list = []

    for option, user_name in _USER_ROOT_NAME_BY_OPTION_MAP.items():
        given_dir = given_dir_by_option_map[option]

        if given_dir is None:
            root_dir_list.append(home_dir / user_name)
        else:
            root_dir_list.append(given_dir.absolute())

    return Layout(root_dir_list[0], root_dir_list[1], root_dir_list[2], home_dir)


# --------------------------------------------------------------------------------

def _write_env_file(layout: Layout, request: InstallRequest) -> None:
    pin_map = read_pins(request.versions_file)
    pin_value_by_name_map = {}

    for pin_name in PIN_NAME_LIST:
        pin_value_by_name_map[pin_name] = required_pin(pin_map, pin_name, request.versions_file)

    env_file = write_env_file(layout, pin_value_by_name_map, request.image)
    print(f"wrote {env_file}")
