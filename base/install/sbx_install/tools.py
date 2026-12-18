# --------------------------------------------------------------------------------
# sbx-install tools: every pinned tool into the prefix
# --------------------------------------------------------------------------------
# Per tool: download, check the sha256 pin, unpack into tools/<name>.new, move it
# into place, link it into bin/, run its version command. An npm package is installed
# into tools/<name>.new by npm instead of downloaded. A tool already in tools/<name> is
# linked again and kept when its version command prints the pinned version. Every pin
# is read before the first download. The image puts this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import shutil
import subprocess
import tempfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from sbx_core.cli import SbxError
from sbx_core.layout import Layout
from sbx_core.pins import read_pins
from sbx_install.archives import download_file, place_binary, unpack_archive
from sbx_install.npm_install import install_npm_package
from sbx_install.pins import required_pin, required_sha256_pin
from sbx_install.tool_specs import ARCH_BY_MACHINE_MAP, ToolKind, ToolSpec


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_DIR_MODE = 0o755
_VERIFY_TIMEOUT_SECONDS = 60
_HOME_SCRATCH_PREFIX = ".home-"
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

def install_tools(
    layout: Layout,
    versions_file: Path,
    tool_spec_list: list[ToolSpec],
    machine: str,
    environment_map: Mapping[str, str],
    output: TextIO,
) -> None:
    arch = _arch_of(machine)
    tool_pin_list = _tool_pin_list(versions_file, tool_spec_list, arch)
    layout.tools_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
    layout.bin_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)

    for tool_pin in tool_pin_list:
        word = "kept"

        if not _is_in_place(tool_pin, layout, environment_map):
            _install_tool(tool_pin, arch, layout, environment_map)
            word = "installed"

        print(f"{word} {tool_pin.spec.name} {tool_pin.version}", file=output, flush=True)


# --------------------------------------------------------------------------------

def _arch_of(machine: str) -> str:
    arch = ARCH_BY_MACHINE_MAP.get(machine)

    if arch is None:
        raise SbxError(f"unsupported machine {machine}; sbx-install knows x86_64 and aarch64")

    return arch


# --------------------------------------------------------------------------------

def _tool_pin_list(versions_file: Path, tool_spec_list: list[ToolSpec], arch: str) -> list[ToolPin]:
    pin_map = read_pins(versions_file)
    tool_pin_list = []

    for spec in tool_spec_list:
        version = required_pin(pin_map, spec.version_pin_name(), versions_file)

        if spec.kind is ToolKind.NPM:
            tool_pin_list.append(ToolPin(spec, version, "", ""))

            continue

        sha256_pin_name = spec.sha256_pin_name(arch)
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

def _is_in_place(tool_pin: ToolPin, layout: Layout, environment_map: Mapping[str, str]) -> bool:
    if not (layout.tools_dir / tool_pin.spec.name).is_dir():
        return False

    if _link_problem(tool_pin.spec, layout.tools_dir, layout.bin_dir) is not None:
        return False

    return _version_problem(tool_pin, layout, environment_map) is None


# --------------------------------------------------------------------------------

def _install_tool(tool_pin: ToolPin, arch: str, layout: Layout, environment_map: Mapping[str, str]) -> None:
    _stage_tool(tool_pin, arch, layout, environment_map)
    _swap_in_staged_tool(tool_pin.spec.name, layout.tools_dir)
    problem = _link_problem(tool_pin.spec, layout.tools_dir, layout.bin_dir)

    if problem is not None:
        raise SbxError(problem)

    problem = _version_problem(tool_pin, layout, environment_map)

    if problem is not None:
        raise SbxError(problem)


# --------------------------------------------------------------------------------
# Downloading and moving a tool into place
# --------------------------------------------------------------------------------
# A rename onto a non-empty directory fails, so the old tool goes aside first.
# --------------------------------------------------------------------------------

def _stage_tool(tool_pin: ToolPin, arch: str, layout: Layout, environment_map: Mapping[str, str]) -> None:
    spec = tool_pin.spec
    tools_dir = layout.tools_dir
    new_dir = tools_dir / f"{spec.name}.new"
    shutil.rmtree(new_dir, ignore_errors=True)
    shutil.rmtree(tools_dir / f"{spec.name}.old", ignore_errors=True)

    if spec.kind is ToolKind.NPM:
        new_dir.mkdir(mode=_DIR_MODE)
        install_npm_package(spec, tool_pin.version, new_dir, layout, environment_map)

        return

    url = spec.url(tool_pin.version, arch)

    with tempfile.TemporaryDirectory(dir=tools_dir, prefix=".download-") as download_dir:
        archive_file = Path(download_dir) / url.rsplit("/", 1)[-1]
        actual_sha256 = download_file(url, archive_file)

        if actual_sha256 != tool_pin.sha256:
            raise SbxError(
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
            ensure_link(bin_dir / match.name, match)

    return None


# --------------------------------------------------------------------------------

def ensure_link(link_file: Path, target_file: Path) -> None:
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
# The command runs with the prefix's bin first on PATH, no JAVA_HOME and a throwaway
# HOME inside the tools directory, so a tool that needs another installed tool finds it
# there and not in the caller's setup, and a root run under sudo never leaves root-owned
# files in the caller's home.
# --------------------------------------------------------------------------------

def _version_problem(tool_pin: ToolPin, layout: Layout, environment_map: Mapping[str, str]) -> str | None:
    spec = tool_pin.spec
    expected = spec.verify_text(tool_pin.version)
    command_text = " ".join(spec.verify_argument_list)
    run_environment_map = dict(environment_map)
    caller_path = run_environment_map.get("PATH", "")
    run_environment_map["PATH"] = f"{layout.bin_dir}{os.pathsep}{caller_path}" if caller_path else str(layout.bin_dir)
    run_environment_map.pop("JAVA_HOME", None)

    try:
        with tempfile.TemporaryDirectory(dir=layout.tools_dir, prefix=_HOME_SCRATCH_PREFIX) as home_name:
            run_environment_map["HOME"] = home_name
            result = subprocess.run(
                spec.verify_argument_list,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                timeout=_VERIFY_TIMEOUT_SECONDS,
                env=run_environment_map,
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
