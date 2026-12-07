# --------------------------------------------------------------------------------
# Tests of the sbx-install command line
# --------------------------------------------------------------------------------
# The argument contract, and the launcher run as a real process: staged in the image
# layout in a temp directory, under the isolated interpreter the image uses.
# --------------------------------------------------------------------------------

import shutil
import subprocess
from pathlib import Path

import pytest

from install_helpers import REPO_DIR
from sbx_install import install
from sbx_install.install import InstallRequest

_USAGE_LINE = "Usage: sbx-install apt | sbx-install [tools] --prefix DIR --versions FILE\n"


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "argument_list",
    [
        [],
        ["tools"],
        ["tools", "--prefix", "p1", "--versions"],
        ["tools", "--prefix", "p1", "--prefix", "p2", "--versions", "f1"],
        ["unknown1"],
        ["apt", "--prefix", "p1"],
    ],
)
def test_a_wrong_argument_list_prints_one_usage_line_and_exits_2(argument_list, capsys):
    exit_code = install.main(argument_list)

    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.err == _USAGE_LINE
    assert captured.out == ""


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "argument_list, expected_request",
    [
        (["apt"], InstallRequest(run_apt=True, run_tools=False, prefix_dir=None, versions_file=None)),
        (
            ["tools", "--prefix", "p1", "--versions", "f1"],
            InstallRequest(False, True, Path("p1"), Path("f1")),
        ),
        (
            ["--versions", "f1", "--prefix", "p1"],
            InstallRequest(True, True, Path("p1"), Path("f1")),
        ),
    ],
)
def test_each_command_form_gives_its_request(argument_list, expected_request):
    assert install.parse_arguments(argument_list) == expected_request


# --------------------------------------------------------------------------------

def test_the_launcher_in_the_image_layout_imports_the_core_and_names_a_missing_pin(tmp_path):
    empty_file1 = tmp_path / "empty1.env"
    empty_file1.write_text("", encoding="utf-8")
    prefix1 = tmp_path / "prefix1"
    launcher_path = stage_installer_layout(tmp_path)

    result = subprocess.run(
        [
            "/usr/bin/python3",
            "-I",
            str(launcher_path),
            "tools",
            "--prefix",
            str(prefix1),
            "--versions",
            str(empty_file1),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stderr == f"sbx-install: NODE_VERSION is not in {empty_file1}\n"
    assert "Traceback" not in result.stderr
    assert not prefix1.exists()


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def stage_installer_layout(tmp_path: Path) -> Path:
    installer_dir = tmp_path / "lib1" / "sbx-install"
    package_dir = installer_dir / "sbx_install"
    core_dir = tmp_path / "lib1" / "sbx-core" / "sbx_core"
    package_dir.mkdir(parents=True)
    core_dir.mkdir(parents=True)
    shutil.copy(REPO_DIR / "base" / "install" / "sbx-install", installer_dir)

    for module_path in (REPO_DIR / "base" / "install" / "sbx_install").glob("*.py"):
        shutil.copy(module_path, package_dir / module_path.name)

    for data_path in (REPO_DIR / "base" / "install" / "sbx_install").glob("*.json"):
        shutil.copy(data_path, package_dir / data_path.name)

    for core_path in (REPO_DIR / "sbx_core").glob("*.py"):
        shutil.copy(core_path, core_dir / core_path.name)

    return installer_dir / "sbx-install"
