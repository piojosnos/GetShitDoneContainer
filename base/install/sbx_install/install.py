# --------------------------------------------------------------------------------
# sbx-install: reads the arguments and runs the subcommand
# --------------------------------------------------------------------------------
# The launcher calls main; apt.py, tools.py, env_file.py, code.py, versions_files.py
# and bashrc.py hold the work. The image puts this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import platform
import pwd
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from sbx_core.cli import SbxError, UsageError, run_command
from sbx_core.layout import AGENT_CONFIG_NAME_BY_AGENT_MAP, PIN_NAME_LIST, Layout, environment_path
from sbx_core.pins import read_pins
from sbx_install.apt import APT_PACKAGES_FILE, install_apt_packages
from sbx_install.bashrc import add_bashrc_lines, bashrc_line_list
from sbx_install.code import place_code
from sbx_install.code_list import AGENT_CODE_ENTRY_LIST, SHARED_CODE_ENTRY_LIST, SHARED_EMPTY_DIR_NAME_LIST
from sbx_install.env_file import write_env_file
from sbx_install.pins import required_pin
from sbx_install.tool_specs import TOOL_SPEC_LIST, ToolSpec
from sbx_install.tools import install_tools
from sbx_install.versions_files import write_versions_line, write_versions_record


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

COMMAND_NAME = "sbx-install"
_USAGE_TEXT = (
    "apt | sbx-install [tools] [--prefix DIR] [--state-dir DIR] [--best-practices-dir DIR] "
    "[--image] --versions FILE | sbx-install code --from DIR [--agent NAME] [--prefix DIR] "
    "[--state-dir DIR] [--best-practices-dir DIR] --versions FILE"
)
_TOOLS_OPTION_LIST = ["--prefix", "--state-dir", "--best-practices-dir", "--versions"]
_CODE_OPTION_LIST = ["--from", "--agent", "--prefix", "--state-dir", "--best-practices-dir", "--versions"]
_IMAGE_OPTION = "--image"

# The prefix is the same path on every layout. The state directory and the clone default
# to a place under the home of the user who ran sudo, never under root's home.
DEFAULT_PREFIX_DIR = Path("/opt/sbx")
_HOME_ROOT_NAME_BY_OPTION_MAP = {
    "--state-dir": ".sbx-state",
    "--best-practices-dir": "best-practices",
}
_ROOT_ONLY_TEXT = "runs as root only; run it again with sudo"

# One umask for the whole run: tarfile's data filter and npm leave the mode of what they
# make to the umask. A root-owned directory of mode 700 locks the user out, and a umask
# of 000 would let anyone write.
_INSTALL_UMASK = 0o022


# --------------------------------------------------------------------------------
# The arguments
# --------------------------------------------------------------------------------
# Four forms: apt; tools with --versions, and --image for the image's own settings; the
# tools options alone for both; code with --from and --versions. Each option comes once.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class InstallRequest:
    run_apt: bool
    run_tools: bool
    run_code: bool
    versions_file: Path | None
    source_dir: Path | None
    agent_name: str | None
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

    if argument_list[0] == "code":
        return _parse_code(argument_list[1:])

    if argument_list[0].startswith("--"):
        return _parse_tools(argument_list, True)

    raise UsageError(_USAGE_TEXT)


# --------------------------------------------------------------------------------

def _parse_apt(argument_list: list[str]) -> InstallRequest:
    if len(argument_list) != 1:
        raise UsageError(_USAGE_TEXT)

    return InstallRequest(
        run_apt=True,
        run_tools=False,
        run_code=False,
        versions_file=None,
        source_dir=None,
        agent_name=None,
        prefix_dir=None,
        state_dir=None,
        best_practices_dir=None,
        image=False,
    )


# --------------------------------------------------------------------------------

def _parse_tools(option_list: list[str], run_apt: bool) -> InstallRequest:
    value_by_option_map, image = _read_options(option_list, _TOOLS_OPTION_LIST, True)

    if "--versions" not in value_by_option_map:
        raise UsageError(_USAGE_TEXT)

    return InstallRequest(
        run_apt=run_apt,
        run_tools=True,
        run_code=False,
        versions_file=Path(value_by_option_map["--versions"]),
        source_dir=None,
        agent_name=None,
        prefix_dir=_optional_path(value_by_option_map, "--prefix"),
        state_dir=_optional_path(value_by_option_map, "--state-dir"),
        best_practices_dir=_optional_path(value_by_option_map, "--best-practices-dir"),
        image=image,
    )


# --------------------------------------------------------------------------------

def _parse_code(option_list: list[str]) -> InstallRequest:
    value_by_option_map, image = _read_options(option_list, _CODE_OPTION_LIST, False)

    if "--from" not in value_by_option_map or "--versions" not in value_by_option_map:
        raise UsageError(_USAGE_TEXT)

    return InstallRequest(
        run_apt=False,
        run_tools=False,
        run_code=True,
        versions_file=Path(value_by_option_map["--versions"]),
        source_dir=Path(value_by_option_map["--from"]),
        agent_name=value_by_option_map.get("--agent"),
        prefix_dir=_optional_path(value_by_option_map, "--prefix"),
        state_dir=_optional_path(value_by_option_map, "--state-dir"),
        best_practices_dir=_optional_path(value_by_option_map, "--best-practices-dir"),
        image=image,
    )


# --------------------------------------------------------------------------------

def _read_options(
    option_list: list[str],
    value_option_list: list[str],
    image_allowed: bool,
) -> tuple[dict[str, str], bool]:
    value_by_option_map: dict[str, str] = {}
    image = False
    index = 0

    while index < len(option_list):
        option = option_list[index]

        if option == _IMAGE_OPTION and image_allowed and not image:
            image = True
            index += 1
            continue

        if option not in value_option_list or option in value_by_option_map:
            raise UsageError(_USAGE_TEXT)

        if index + 1 >= len(option_list):
            raise UsageError(_USAGE_TEXT)

        value_by_option_map[option] = option_list[index + 1]
        index += 2

    return value_by_option_map, image


# --------------------------------------------------------------------------------

def _optional_path(value_by_option_map: dict[str, str], option: str) -> Path | None:
    if option not in value_by_option_map:
        return None

    return Path(value_by_option_map[option])


# --------------------------------------------------------------------------------
# What the installer reads from the machine it runs on
# --------------------------------------------------------------------------------
# main binds the real machine; a test passes its own, so the root check, the home
# lookup and the bash.bashrc file need neither root nor a real user.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class InstallContext:
    machine: str
    is_root: bool
    home_dir_of: Callable[[str], Path]
    bashrc_file: Path


# --------------------------------------------------------------------------------

def home_dir_of_user(user_name: str) -> Path:
    try:
        return Path(pwd.getpwnam(user_name).pw_dir)
    except KeyError as e:
        raise SbxError(f"SUDO_USER {user_name} is not in the password database") from e


# --------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------

def main(argument_list: list[str]) -> int:
    context = InstallContext(platform.machine(), os.geteuid() == 0, home_dir_of_user, Path("/etc/bash.bashrc"))

    return run_command(COMMAND_NAME, partial(_install, argument_list, os.environ, TOOL_SPEC_LIST, context))


# --------------------------------------------------------------------------------

def _install(
    argument_list: list[str],
    environment_map: Mapping[str, str],
    tool_spec_list: list[ToolSpec],
    context: InstallContext,
) -> None:
    request = parse_arguments(argument_list)

    if not context.is_root:
        raise SbxError(_ROOT_ONLY_TEXT)

    caller_umask = os.umask(_INSTALL_UMASK)

    try:
        _run_request(request, environment_map, tool_spec_list, context)
    finally:
        os.umask(caller_umask)


# --------------------------------------------------------------------------------

def _run_request(
    request: InstallRequest,
    environment_map: Mapping[str, str],
    tool_spec_list: list[ToolSpec],
    context: InstallContext,
) -> None:
    if request.run_apt:
        install_apt_packages(APT_PACKAGES_FILE)

    if request.run_tools:
        layout = _layout_of(request, environment_map, context.home_dir_of)
        install_tools(layout, request.versions_file, tool_spec_list, context.machine, environment_map, sys.stdout)
        _write_env_file(layout, request)
        print(f"wrote {write_versions_record(layout, request.versions_file)}")
        _write_shell_lines(layout, request, context.bashrc_file)

    if request.run_code:
        layout = _layout_of(request, environment_map, context.home_dir_of)
        _place_code(request, layout)
        _write_shell_lines(layout, request, context.bashrc_file)


# --------------------------------------------------------------------------------
# The layout
# --------------------------------------------------------------------------------
# The prefix defaults to /opt/sbx. A missing state directory or clone goes under the home
# of the user who ran sudo; with no such user it is refused, never put under root's home.
# --------------------------------------------------------------------------------

def _layout_of(
    request: InstallRequest,
    environment_map: Mapping[str, str],
    home_dir_of: Callable[[str], Path],
) -> Layout:
    sudo_home_dir = _sudo_home_dir(environment_map, home_dir_of)
    given_dir_by_option_map = {
        "--state-dir": request.state_dir,
        "--best-practices-dir": request.best_practices_dir,
    }
    root_dir_list = [_absolute_or(request.prefix_dir, DEFAULT_PREFIX_DIR)]

    for option, home_name in _HOME_ROOT_NAME_BY_OPTION_MAP.items():
        given_dir = given_dir_by_option_map[option]

        if given_dir is not None:
            root_dir_list.append(given_dir.absolute())
        elif sudo_home_dir is not None:
            root_dir_list.append(sudo_home_dir / home_name)
        else:
            raise SbxError(
                f"{option} is not given and there is no sudo user; "
                f"give {option} or run sbx-install through sudo from your own user"
            )

    home_dir = sudo_home_dir or environment_path(environment_map, "HOME")

    return Layout(root_dir_list[0], root_dir_list[1], root_dir_list[2], home_dir)


# --------------------------------------------------------------------------------

def _absolute_or(given_dir: Path | None, default_dir: Path) -> Path:
    if given_dir is None:
        return default_dir

    return given_dir.absolute()


# --------------------------------------------------------------------------------

def _sudo_home_dir(environment_map: Mapping[str, str], home_dir_of: Callable[[str], Path]) -> Path | None:
    user_name = environment_map.get("SUDO_USER", "")

    if user_name in ("", "root"):
        return None

    return home_dir_of(user_name)


# --------------------------------------------------------------------------------
# The env file
# --------------------------------------------------------------------------------

def _write_env_file(layout: Layout, request: InstallRequest) -> None:
    pin_map = read_pins(request.versions_file)
    pin_value_by_name_map = {}

    for pin_name in PIN_NAME_LIST:
        pin_value_by_name_map[pin_name] = required_pin(pin_map, pin_name, request.versions_file)

    env_file = write_env_file(layout, pin_value_by_name_map, request.image)
    print(f"wrote {env_file}")


# --------------------------------------------------------------------------------
# The versions line and the bash.bashrc lines
# --------------------------------------------------------------------------------
# Every tools run and every code run writes the line whole, so it names the agents
# placed so far and the pins of this run, then adds the bash.bashrc lines it lacks.
# --------------------------------------------------------------------------------

def _write_shell_lines(layout: Layout, request: InstallRequest, bashrc_file: Path) -> None:
    tool_versions_file = write_versions_line(layout, request.versions_file, platform.python_version())
    print(f"wrote {tool_versions_file}")
    add_bashrc_lines(bashrc_file, bashrc_line_list(layout))


# --------------------------------------------------------------------------------
# Our code
# --------------------------------------------------------------------------------
# No agent name places the shared part; a known agent name places that agent's part.
# --------------------------------------------------------------------------------

def _place_code(request: InstallRequest, layout: Layout) -> None:
    if request.agent_name is None:
        place_code(request.source_dir, layout, SHARED_CODE_ENTRY_LIST, SHARED_EMPTY_DIR_NAME_LIST, "", sys.stdout)

        return

    if request.agent_name not in AGENT_CONFIG_NAME_BY_AGENT_MAP:
        known_text = " and ".join(AGENT_CONFIG_NAME_BY_AGENT_MAP)

        raise SbxError(f"unknown agent {request.agent_name}; sbx-install knows {known_text}")

    place_code(request.source_dir, layout, AGENT_CODE_ENTRY_LIST, [], request.agent_name, sys.stdout)
