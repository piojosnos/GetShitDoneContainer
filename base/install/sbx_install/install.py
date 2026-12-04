# --------------------------------------------------------------------------------
# sbx-install: reads the arguments and runs the subcommand
# --------------------------------------------------------------------------------
# The launcher calls main; the work sits in tools.py. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import platform
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from sbx_install.cli import UsageError, run_command
from sbx_install.tool_specs import TOOL_SPEC_LIST
from sbx_install.tools import install_tools


# --------------------------------------------------------------------------------
# The arguments
# --------------------------------------------------------------------------------
# --prefix and --versions come in either order, once each, each with a value.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class ToolsRequest:
    prefix_dir: Path
    versions_file: Path


# --------------------------------------------------------------------------------

def parse_arguments(argument_list: list[str]) -> ToolsRequest:
    if not argument_list or argument_list[0] != "tools":
        raise UsageError()

    value_by_option_map: dict[str, str] = {}
    index = 1

    while index < len(argument_list):
        option = argument_list[index]

        if option not in ("--prefix", "--versions") or option in value_by_option_map:
            raise UsageError()

        if index + 1 >= len(argument_list):
            raise UsageError()

        value_by_option_map[option] = argument_list[index + 1]
        index += 2

    if len(value_by_option_map) != 2:
        raise UsageError()

    return ToolsRequest(Path(value_by_option_map["--prefix"]), Path(value_by_option_map["--versions"]))


# --------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------

def main(argument_list: list[str]) -> int:
    return run_command(partial(_install, argument_list))


# --------------------------------------------------------------------------------

def _install(argument_list: list[str]) -> None:
    request = parse_arguments(argument_list)
    install_tools(request.prefix_dir, request.versions_file, TOOL_SPEC_LIST, platform.machine(), sys.stdout)
