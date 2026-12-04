# --------------------------------------------------------------------------------
# Tests of sbx-install apt
# --------------------------------------------------------------------------------
# The runner and the sudo lookup are parameters, so no test runs apt-get or sudo.
# --------------------------------------------------------------------------------

import json

import pytest

from sbx_install.apt import APT_PACKAGES_FILE, install_apt_packages, read_package_list
from sbx_install.cli import InstallError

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

def test_root_runs_apt_get_directly_with_the_packages_of_the_file(tmp_path):
    packages1 = write_packages_file(tmp_path / "packages1.json", ["package1", "package2"])
    recorder = RecordingRunner()

    install_apt_packages(packages1, is_root=True, run_function=recorder)

    assert recorder.command_list == [_UPDATE_LINE, _INSTALL_LINE]


# --------------------------------------------------------------------------------

def test_a_non_root_user_runs_apt_get_through_sudo(tmp_path):
    packages1 = write_packages_file(tmp_path / "packages1.json", ["package1", "package2"])
    recorder = RecordingRunner()

    install_apt_packages(packages1, is_root=False, run_function=recorder, which_function=lambda name: "/bin/sudo")

    assert recorder.command_list == [["sudo"] + _UPDATE_LINE, ["sudo"] + _INSTALL_LINE]


# --------------------------------------------------------------------------------

def test_a_non_root_user_without_sudo_is_refused_before_apt_runs(tmp_path):
    packages1 = write_packages_file(tmp_path / "packages1.json", ["package1", "package2"])
    recorder = RecordingRunner()

    with pytest.raises(InstallError, match="sudo"):
        install_apt_packages(packages1, is_root=False, run_function=recorder, which_function=lambda name: None)

    assert recorder.command_list == []


# --------------------------------------------------------------------------------

def test_a_failing_apt_get_stops_and_names_its_step(tmp_path):
    packages1 = write_packages_file(tmp_path / "packages1.json", ["package1", "package2"])
    recorder = RecordingRunner(exit_code_by_action_map={"update": 100})

    with pytest.raises(InstallError, match="apt-get update exited 100"):
        install_apt_packages(packages1, is_root=True, run_function=recorder)

    assert recorder.command_list == [_UPDATE_LINE]


# --------------------------------------------------------------------------------

def test_the_data_file_lists_the_bootstrap_packages():
    package_list = read_package_list(APT_PACKAGES_FILE)

    assert "python3" in package_list
    assert "ca-certificates" in package_list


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
