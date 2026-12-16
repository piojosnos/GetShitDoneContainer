# --------------------------------------------------------------------------------
# sbx-install apt: the system packages from the installer's own list
# --------------------------------------------------------------------------------
# The image and a user install read the same list. apt-get runs directly because
# sbx-install runs as root on every layout. The caller deletes the apt lists when it
# wants to. The image puts apt-packages.json next to this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import json
import subprocess
from pathlib import Path
from typing import Callable

from sbx_core.cli import SbxError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

APT_PACKAGES_FILE = Path(__file__).resolve().parent / "apt-packages.json"


# --------------------------------------------------------------------------------
# The package list
# --------------------------------------------------------------------------------

def read_package_list(packages_file: Path) -> list[str]:
    problem = f"{packages_file} holds no package_list of package names"

    try:
        data = json.loads(packages_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SbxError(problem) from e

    if not isinstance(data, dict):
        raise SbxError(problem)

    package_list = data.get("package_list")

    if not isinstance(package_list, list) or not package_list:
        raise SbxError(problem)

    for package in package_list:
        if not isinstance(package, str) or not package:
            raise SbxError(problem)

    return package_list


# --------------------------------------------------------------------------------

def apt_command_list(package_list: list[str]) -> list[list[str]]:
    update_line = ["apt-get", "update"]
    install_line = [
        "env",
        "DEBIAN_FRONTEND=noninteractive",
        "apt-get",
        "install",
        "-y",
        "--no-install-recommends",
    ] + package_list

    return [update_line, install_line]


# --------------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------------

def _run_visible(command: list[str]) -> int:
    return subprocess.run(command, check=False).returncode


# --------------------------------------------------------------------------------

def install_apt_packages(
    packages_file: Path,
    run_function: Callable[[list[str]], int] = _run_visible,
) -> None:
    package_list = read_package_list(packages_file)
    action_list = ["update", "install"]
    command_list = apt_command_list(package_list)

    for action, command in zip(action_list, command_list):
        exit_code = run_function(command)

        if exit_code != 0:
            raise SbxError(f"apt-get {action} exited {exit_code}")

