# --------------------------------------------------------------------------------
# sbx-install tools: every pinned tool into the prefix
# --------------------------------------------------------------------------------
# Per tool: download, check the sha256 pin, unpack into tools/<name>.new, move it
# into place, link it into bin/, run its version command. A tool already in
# tools/<name> is linked again and kept when its version command prints the pinned
# version. Every pin is read before the first download. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from sbx_install.archives import RETRY_WAIT_SECONDS_LIST, download_file, place_binary, unpack_archive
from sbx_install.cli import InstallError
from sbx_install.pins import read_pins, required_pin, required_sha256_pin
from sbx_install.tool_specs import ARCH_BY_MACHINE_MAP, ToolKind, ToolSpec


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

TOOLS_DIR_NAME = "tools"
BIN_DIR_NAME = "bin"
_DIR_MODE = 0o755
_INSTALL_UMASK = 0o022
_VERIFY_TIMEOUT_SECONDS = 60
_VERSION_EXTRA_CHARS = "._+-"


# --------------------------------------------------------------------------------
# What one tool needs from the pins
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class ToolPin:
    spec: ToolSpec
    version: str
    sha256: str
    sha256_pin_name: str


# --------------------------------------------------------------------------------
# The steps
# --------------------------------------------------------------------------------
# The data filter of tarfile leaves the mode of a directory to the umask, and a
# directory of mode 700 owned by root would lock the sandbox user out of a tool.
# --------------------------------------------------------------------------------

def install_tools(
    prefix_dir: Path,
    versions_file: Path,
    tool_spec_list: list[ToolSpec],
    machine: str,
    output: TextIO,
    retry_wait_seconds_list: list[float] = RETRY_WAIT_SECONDS_LIST,
) -> None:
    caller_umask = os.umask(_INSTALL_UMASK)

    try:
        _install_pinned_tools(
            prefix_dir, versions_file, tool_spec_list, machine, output, retry_wait_seconds_list
        )
    finally:
        os.umask(caller_umask)


# --------------------------------------------------------------------------------

def _install_pinned_tools(
    prefix_dir: Path,
    versions_file: Path,
    tool_spec_list: list[ToolSpec],
    machine: str,
    output: TextIO,
    retry_wait_seconds_list: list[float],
) -> None:
    arch = _arch_of(machine)
    tool_pin_list = _tool_pin_list(versions_file, tool_spec_list, arch)
    tools_dir = prefix_dir / TOOLS_DIR_NAME
    bin_dir = prefix_dir / BIN_DIR_NAME
    tools_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
    bin_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)

    for tool_pin in tool_pin_list:
        word = "kept"

        if not _is_in_place(tool_pin, tools_dir, bin_dir):
            _install_tool(tool_pin, arch, tools_dir, bin_dir, retry_wait_seconds_list)
            word = "installed"

        print(f"{word} {tool_pin.spec.name} {tool_pin.version}", file=output, flush=True)


# --------------------------------------------------------------------------------

def _arch_of(machine: str) -> str:
    arch = ARCH_BY_MACHINE_MAP.get(machine)

    if arch is None:
        raise InstallError(f"unsupported machine {machine}; sbx-install knows x86_64 and aarch64")

    return arch


# --------------------------------------------------------------------------------

def _tool_pin_list(versions_file: Path, tool_spec_list: list[ToolSpec], arch: str) -> list[ToolPin]:
    pin_map = read_pins(versions_file)
    tool_pin_list = []

    for spec in tool_spec_list:
        sha256_pin_name = spec.sha256_pin_name(arch)
        version = required_pin(pin_map, spec.version_pin_name(), versions_file)
        sha256 = required_sha256_pin(pin_map, sha256_pin_name, versions_file)
        tool_pin_list.append(ToolPin(spec, version, sha256, sha256_pin_name))

    return tool_pin_list


# --------------------------------------------------------------------------------
# Keeping or installing one tool
# --------------------------------------------------------------------------------
# The links come first, so a removed link or a link pattern added later never costs
# a download. A pattern with no match, a version command that does not run, or
# another version installs the tool again.
# --------------------------------------------------------------------------------

def _is_in_place(tool_pin: ToolPin, tools_dir: Path, bin_dir: Path) -> bool:
    if not (tools_dir / tool_pin.spec.name).is_dir():
        return False

    if _link_problem(tool_pin.spec, tools_dir, bin_dir) is not None:
        return False

    return _version_problem(tool_pin, bin_dir) is None


# --------------------------------------------------------------------------------

def _install_tool(
    tool_pin: ToolPin,
    arch: str,
    tools_dir: Path,
    bin_dir: Path,
    retry_wait_seconds_list: list[float],
) -> None:
    _stage_tool(tool_pin, arch, tools_dir, retry_wait_seconds_list)
    _swap_in_staged_tool(tool_pin.spec.name, tools_dir)
    problem = _link_problem(tool_pin.spec, tools_dir, bin_dir)

    if problem is not None:
        raise InstallError(problem)

    problem = _version_problem(tool_pin, bin_dir)

    if problem is not None:
        raise InstallError(problem)


# --------------------------------------------------------------------------------
# Downloading and moving a tool into place
# --------------------------------------------------------------------------------
# A rename onto a non-empty directory fails, so the old tool goes aside first.
# --------------------------------------------------------------------------------

def _stage_tool(
    tool_pin: ToolPin, arch: str, tools_dir: Path, retry_wait_seconds_list: list[float]
) -> None:
    spec = tool_pin.spec
    url = spec.url(tool_pin.version, arch)
    new_dir = tools_dir / f"{spec.name}.new"
    shutil.rmtree(new_dir, ignore_errors=True)
    shutil.rmtree(tools_dir / f"{spec.name}.old", ignore_errors=True)

    with tempfile.TemporaryDirectory(dir=tools_dir, prefix=".download-") as download_dir:
        archive_file = Path(download_dir) / url.rsplit("/", 1)[-1]
        actual_sha256 = download_file(url, archive_file, retry_wait_seconds_list)

        if actual_sha256 != tool_pin.sha256:
            raise InstallError(
                f"{url}: sha256 mismatch: pinned {tool_pin.sha256_pin_name}={tool_pin.sha256}, "
                f"downloaded {tool_pin.sha256_pin_name}={actual_sha256}"
            )

        new_dir.mkdir(mode=_DIR_MODE)

        if spec.kind is ToolKind.BINARY:
            place_binary(archive_file, new_dir, spec.name)
        else:
            unpack_archive(archive_file, new_dir, spec.strip_count)


# --------------------------------------------------------------------------------

def _swap_in_staged_tool(tool_name: str, tools_dir: Path) -> None:
    new_dir = tools_dir / f"{tool_name}.new"
    tool_dir = tools_dir / tool_name
    old_dir = tools_dir / f"{tool_name}.old"

    if tool_dir.exists():
        os.rename(tool_dir, old_dir)

    os.rename(new_dir, tool_dir)
    shutil.rmtree(old_dir, ignore_errors=True)


# --------------------------------------------------------------------------------
# Linking a tool into bin
# --------------------------------------------------------------------------------
# A link in bin points into tools/<name>, so it stays the same when the tool does.
# --------------------------------------------------------------------------------

def _link_problem(spec: ToolSpec, tools_dir: Path, bin_dir: Path) -> str | None:
    tool_dir = tools_dir / spec.name

    for pattern in spec.link_pattern_list:
        match_list = sorted(tool_dir.glob(pattern))

        if not match_list:
            return f"{spec.name}: {pattern} is not in the download"

        for match in match_list:
            _ensure_link(bin_dir / match.name, match)

    return None


# --------------------------------------------------------------------------------

def _ensure_link(link_file: Path, target_file: Path) -> None:
    link_text = os.path.relpath(target_file, link_file.parent)

    if link_file.is_symlink() and os.readlink(link_file) == link_text:
        return

    temp_link = link_file.with_name(f"{link_file.name}.tmp")
    temp_link.unlink(missing_ok=True)
    os.symlink(link_text, temp_link)
    os.replace(temp_link, link_file)


# --------------------------------------------------------------------------------
# Running the version command
# --------------------------------------------------------------------------------
# The command runs with the prefix's bin first on PATH and no JAVA_HOME, so a tool
# that needs another installed tool finds it there and not in the caller's setup.
# --------------------------------------------------------------------------------

def _version_problem(tool_pin: ToolPin, bin_dir: Path) -> str | None:
    spec = tool_pin.spec
    expected = spec.verify_text(tool_pin.version)
    command_text = " ".join(spec.verify_argument_list)
    environment_map = dict(os.environ)
    environment_map["PATH"] = f"{bin_dir}{os.pathsep}{environment_map.get('PATH', '')}"
    environment_map.pop("JAVA_HOME", None)

    try:
        result = subprocess.run(
            spec.verify_argument_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            timeout=_VERIFY_TIMEOUT_SECONDS,
            env=environment_map,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{spec.name}: {command_text} did not run: {e}"

    first_line = result.stdout.strip().split("\n")[0]

    if result.returncode != 0 or not _holds_whole_version(result.stdout, expected):
        return f"{spec.name}: {command_text} printed '{first_line}'; expected '{expected}'"

    return None


# --------------------------------------------------------------------------------
# The expected text ends in the pinned version or a delimiter after it. The output
# must not run on into more version characters, so 2.15.1 does not match 2.15.10.
# --------------------------------------------------------------------------------

def _holds_whole_version(output: str, expected: str) -> bool:
    start = output.find(expected)

    while start != -1:
        end = start + len(expected)

        if end == len(output) or not _is_version_char(output[end]):
            return True

        start = output.find(expected, start + 1)

    return False


# --------------------------------------------------------------------------------

def _is_version_char(char: str) -> bool:
    return char.isalnum() or char in _VERSION_EXTRA_CHARS
