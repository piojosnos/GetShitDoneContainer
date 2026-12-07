# --------------------------------------------------------------------------------
# sbx-install: reads the arguments and runs the subcommand
# --------------------------------------------------------------------------------
# The launcher calls main; apt.py and tools.py hold the work. The image puts this file
# in /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import platform
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from sbx_core.cli import UsageError, run_command
from sbx_install.apt import APT_PACKAGES_FILE, install_apt_packages
from sbx_install.tool_specs import TOOL_SPEC_LIST
from sbx_install.tools import install_tools


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

COMMAND_NAME = "sbx-install"
_USAGE_TEXT = "apt | sbx-install [tools] --prefix DIR --versions FILE"


# --------------------------------------------------------------------------------
# The arguments
# --------------------------------------------------------------------------------
# Three forms: apt; tools with --prefix and --versions; --prefix and --versions alone
# for both. The two options come in either order, once each, each with a value.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class InstallRequest:
    run_apt: bool
    run_tools: bool
    prefix_dir: Path | None
    versions_file: Path | None


# --------------------------------------------------------------------------------

def parse_arguments(argument_list: list[str]) -> InstallRequest:
    if not argument_list:
        raise UsageError(_USAGE_TEXT)

    if argument_list[0] == "apt":
        return _parse_apt(argument_list)

    if argument_list[0] == "tools":
        prefix_dir, versions_file = _read_options(argument_list[1:])

        return InstallRequest(False, True, prefix_dir, versions_file)

    if argument_list[0].startswith("--"):
        prefix_dir, versions_file = _read_options(argument_list)

        return InstallRequest(True, True, prefix_dir, versions_file)

    raise UsageError(_USAGE_TEXT)


# --------------------------------------------------------------------------------

def _parse_apt(argument_list: list[str]) -> InstallRequest:
    if len(argument_list) != 1:
        raise UsageError(_USAGE_TEXT)

    return InstallRequest(True, False, None, None)


# --------------------------------------------------------------------------------

def _read_options(option_list: list[str]) -> tuple[Path, Path]:
    value_by_option_map: dict[str, str] = {}
    index = 0

    while index < len(option_list):
        option = option_list[index]

        if option not in ("--prefix", "--versions") or option in value_by_option_map:
            raise UsageError(_USAGE_TEXT)

        if index + 1 >= len(option_list):
            raise UsageError(_USAGE_TEXT)

        value_by_option_map[option] = option_list[index + 1]
        index += 2

    if len(value_by_option_map) != 2:
        raise UsageError(_USAGE_TEXT)

    return Path(value_by_option_map["--prefix"]), Path(value_by_option_map["--versions"])


# --------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------

def main(argument_list: list[str]) -> int:
    return run_command(COMMAND_NAME, partial(_install, argument_list))


# --------------------------------------------------------------------------------

def _install(argument_list: list[str]) -> None:
    request = parse_arguments(argument_list)

    if request.run_apt:
        install_apt_packages(APT_PACKAGES_FILE, os.geteuid() == 0)

    if request.run_tools:
        install_tools(request.prefix_dir, request.versions_file, TOOL_SPEC_LIST, platform.machine(), sys.stdout)
