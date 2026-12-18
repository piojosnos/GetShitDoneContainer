# --------------------------------------------------------------------------------
# npm packages: one package into its own tool directory
# --------------------------------------------------------------------------------
# npm's --prefix moves its default global config to etc/npmrc under the new directory,
# so the run names the sbx prefix's npmrc itself and a proxy's extra CA keeps working.
# Its home and cache stay inside the tools directory, so a root run never writes into a
# user's home. The image puts this file in <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path

from sbx_core.cli import SbxError
from sbx_core.layout import Layout
from sbx_install.tool_specs import ToolSpec


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_NPM_TIMEOUT_SECONDS = 600
_SCRATCH_PREFIX = ".npm-"
_DROPPED_NAME_LIST = ["NPM_CONFIG_PREFIX", "npm_config_prefix", "NPM_CONFIG_USERCONFIG"]
_OFF_NAME_LIST = ["NPM_CONFIG_UPDATE_NOTIFIER", "NPM_CONFIG_AUDIT", "NPM_CONFIG_FUND"]


# --------------------------------------------------------------------------------
# The environment of the npm run
# --------------------------------------------------------------------------------
# The caller's map is the start; a prefix or user config it holds is dropped, so the
# package lands where the run says and no .npmrc of the caller is read.
# --------------------------------------------------------------------------------

def npm_environment(layout: Layout, caller_environment_map: Mapping[str, str], scratch_dir: Path) -> dict[str, str]:
    environment_map = dict(caller_environment_map)
    caller_path = environment_map.get("PATH", "")
    environment_map["PATH"] = f"{layout.bin_dir}{os.pathsep}{caller_path}" if caller_path else str(layout.bin_dir)
    environment_map["HOME"] = str(scratch_dir)
    environment_map["NPM_CONFIG_CACHE"] = str(scratch_dir / "cache")
    environment_map["NPM_CONFIG_GLOBALCONFIG"] = str(layout.npmrc_file)

    for name in _OFF_NAME_LIST:
        environment_map[name] = "false"

    for name in _DROPPED_NAME_LIST:
        environment_map.pop(name, None)

    return environment_map


# --------------------------------------------------------------------------------
# Installing one package
# --------------------------------------------------------------------------------
# The global form with a prefix gives the package's own commands as relative links in
# new_dir/bin, and leaves no package.json or lockfile next to it.
# --------------------------------------------------------------------------------

def install_npm_package(
    spec: ToolSpec,
    version: str,
    new_dir: Path,
    layout: Layout,
    environment_map: Mapping[str, str],
) -> None:
    package_text = f"{spec.package_name}@{version}"
    command_list = [str(layout.bin_dir / "npm"), "install", "-g", "--prefix", str(new_dir), package_text]

    with tempfile.TemporaryDirectory(dir=layout.tools_dir, prefix=_SCRATCH_PREFIX) as scratch_name:
        run_environment_map = npm_environment(layout, environment_map, Path(scratch_name))

        try:
            result = subprocess.run(
                command_list,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                timeout=_NPM_TIMEOUT_SECONDS,
                env=run_environment_map,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise SbxError(f"{spec.name}: npm install {package_text} did not run: {e}") from e

    if result.returncode != 0:
        raise SbxError(
            f"{spec.name}: npm install {package_text} failed with exit code {result.returncode}: "
            f"{_last_line(result.stdout)}"
        )


# --------------------------------------------------------------------------------

def _last_line(output: str) -> str:
    line_list = output.strip().split("\n")

    return line_list[-1]
