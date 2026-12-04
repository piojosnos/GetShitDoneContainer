# --------------------------------------------------------------------------------
# sbx-install apt: the system packages from the installer's own list
# --------------------------------------------------------------------------------
# The image and a user install read the same list. apt-get runs directly as root and
# through sudo otherwise. The caller deletes the apt lists when it wants to. The image
# puts apt-packages.json next to this file in /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import json
import shutil
import subprocess
from pathlib import Path
from typing import Callable

from sbx_install.cli import InstallError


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
        raise InstallError(problem) from e

    if not isinstance(data, dict):
        raise InstallError(problem)

    package_list = data.get("package_list")

    if not isinstance(package_list, list) or not package_list:
        raise InstallError(problem)

    for package in package_list:
        if not isinstance(package, str) or not package:
            raise InstallError(problem)

    return package_list


# --------------------------------------------------------------------------------

def apt_command_list(package_list: list[str], is_root: bool) -> list[list[str]]:
    prefix_list = [] if is_root else ["sudo"]
    update_line = prefix_list + ["apt-get", "update"]
    install_line = prefix_list + [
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
    is_root: bool,
    run_function: Callable[[list[str]], int] = _run_visible,
    which_function: Callable[[str], str | None] = shutil.which,
) -> None:
    package_list = read_package_list(packages_file)

    if not is_root and which_function("sudo") is None:
        raise InstallError("sudo is not installed; run sbx-install apt as root")

    action_list = ["update", "install"]
    command_list = apt_command_list(package_list, is_root)

    for action, command in zip(action_list, command_list):
        exit_code = run_function(command)

        if exit_code != 0:
            raise InstallError(f"apt-get {action} exited {exit_code}")

