# --------------------------------------------------------------------------------
# Tests of sbx-install apt
# --------------------------------------------------------------------------------
# The runner is a parameter, so no test runs apt-get.
# --------------------------------------------------------------------------------

import json

import pytest

from sbx_core.cli import SbxError
from sbx_install.apt import install_apt_packages

_UPDATE_LINE = ["apt-get", "update"]
_INSTALL_LINE = [
    "env",
    "DEBIAN_FRONTEND=noninteractive",
    "apt-get",
    "install",
    "-y",
    "--no-install-recommends",
    "package1",
    "package2",
]


# --------------------------------------------------------------------------------

def test_apt_get_runs_directly_with_the_packages_of_the_file(tmp_path):
    packages1 = write_packages_file(tmp_path / "packages1.json", ["package1", "package2"])
    recorder = RecordingRunner()

    install_apt_packages(packages1, run_function=recorder)

    assert recorder.command_list == [_UPDATE_LINE, _INSTALL_LINE]


# --------------------------------------------------------------------------------

def test_a_failing_apt_get_stops_and_names_its_step(tmp_path):
    packages1 = write_packages_file(tmp_path / "packages1.json", ["package1", "package2"])
    recorder = RecordingRunner(exit_code_by_action_map={"update": 100})

    with pytest.raises(SbxError, match="apt-get update exited 100"):
        install_apt_packages(packages1, run_function=recorder)

    assert recorder.command_list == [_UPDATE_LINE]


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

class RecordingRunner:
    def __init__(self, exit_code_by_action_map: dict[str, int] | None = None):
        self.command_list: list[list[str]] = []
        self._exit_code_by_action_map = exit_code_by_action_map or {}

    def __call__(self, command: list[str]) -> int:
        self.command_list.append(command)

        for action, exit_code in self._exit_code_by_action_map.items():
            if action in command:
                return exit_code

        return 0


# --------------------------------------------------------------------------------

def write_packages_file(packages_file, package_list):
    packages_file.write_text(json.dumps({"package_list": package_list}), encoding="utf-8")

    return packages_file
