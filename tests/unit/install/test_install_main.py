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
from sbx_core.cli import SbxError
from sbx_install import install
from sbx_install.install import InstallRequest

_USAGE_LINE = (
    "Usage: sbx-install apt | sbx-install [tools] [--prefix DIR] [--state-dir DIR] "
    "[--best-practices-dir DIR] [--image] --versions FILE\n"
)
_URL1 = "https://example.invalid/practices1.git"


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "argument_list",
    [
        [],
        ["tools"],
        ["tools", "--prefix", "p1", "--versions"],
        ["tools", "--prefix", "p1"],
        ["tools", "--prefix", "p1", "--prefix", "p2", "--versions", "f1"],
        ["tools", "--image", "--image", "--versions", "f1"],
        ["--image"],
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
        (["apt"], InstallRequest(True, False, None, None, None, None, False)),
        (
            ["tools", "--versions", "f1"],
            InstallRequest(False, True, Path("f1"), None, None, None, False),
        ),
        (
            ["tools", "--prefix", "p1", "--versions", "f1"],
            InstallRequest(False, True, Path("f1"), Path("p1"), None, None, False),
        ),
        (
            ["--versions", "f1", "--best-practices-dir", "b1", "--state-dir", "s1", "--prefix", "p1", "--image"],
            InstallRequest(True, True, Path("f1"), Path("p1"), Path("s1"), Path("b1"), True),
        ),
    ],
)
def test_each_command_form_gives_its_request(argument_list, expected_request):
    assert install.parse_arguments(argument_list) == expected_request


# --------------------------------------------------------------------------------

def test_install_without_roots_writes_the_env_file_under_the_user_install_defaults(tmp_path, capsys):
    home1 = tmp_path / "home1"
    versions1 = write_versions(tmp_path, f"BEST_PRACTICES_REPO_URL={_URL1}\n")

    install._install(["tools", "--versions", str(versions1)], {"HOME": str(home1)}, [])

    env_file1 = home1 / ".sbx" / "etc" / "sbx-env.sh"
    text = env_file1.read_text(encoding="utf-8")

    assert capsys.readouterr().out == f"wrote {env_file1}\n"
    assert f"export SBX_PREFIX={home1}/.sbx\n" in text
    assert f"export SBX_STATE_DIR={home1}/.sbx-state\n" in text
    assert f"export SBX_BEST_PRACTICES_DIR={home1}/best-practices\n" in text
    assert f"export BEST_PRACTICES_REPO_URL={_URL1}\n" in text
    assert "LANG" not in text


# --------------------------------------------------------------------------------

def test_install_with_the_three_roots_and_image_writes_under_the_given_prefix_with_the_shell_settings(tmp_path):
    versions1 = write_versions(tmp_path, f"BEST_PRACTICES_REPO_URL={_URL1}\n")
    prefix1 = tmp_path / "prefix1"

    install._install(
        [
            "tools",
            "--prefix",
            str(prefix1),
            "--state-dir",
            str(tmp_path / "state1"),
            "--best-practices-dir",
            str(tmp_path / "practices1"),
            "--image",
            "--versions",
            str(versions1),
        ],
        {"HOME": str(tmp_path / "home1")},
        [],
    )

    text = (prefix1 / "etc" / "sbx-env.sh").read_text(encoding="utf-8")

    assert f"export SBX_STATE_DIR={tmp_path}/state1\n" in text
    assert "export LANG=C.UTF-8\n" in text
    assert not (tmp_path / "home1" / ".sbx").exists()


# --------------------------------------------------------------------------------

def test_a_versions_file_without_the_practices_url_refuses_and_writes_no_env_file(tmp_path):
    versions1 = write_versions(tmp_path, "")

    with pytest.raises(SbxError) as error1:
        install._install(["tools", "--versions", str(versions1)], {"HOME": str(tmp_path / "home1")}, [])

    assert str(error1.value) == f"BEST_PRACTICES_REPO_URL is not in {versions1}"
    assert not (tmp_path / "home1" / ".sbx" / "etc").exists()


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

def write_versions(tmp_path: Path, text: str) -> Path:
    versions1 = tmp_path / "versions1.env"
    versions1.write_text(text, encoding="utf-8")

    return versions1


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
