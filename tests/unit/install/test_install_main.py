# --------------------------------------------------------------------------------
# Tests of the sbx-install command line
# --------------------------------------------------------------------------------
# The argument contract, and the launcher run as a real process under the isolated
# interpreter the image uses.
# --------------------------------------------------------------------------------

import subprocess
from pathlib import Path

import pytest

from install_helpers import REPO_DIR
from sbx_install import install
from sbx_install.install import ToolsRequest

_USAGE_LINE = "Usage: sbx-install tools --prefix DIR --versions FILE\n"


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "argument_list",
    [
        [],
        ["tools"],
        ["tools", "--prefix", "p1", "--versions"],
        ["tools", "--prefix", "p1", "--prefix", "p2", "--versions", "f1"],
        ["tools", "--prefix", "p1", "--versions", "f1", "extra1"],
        ["unknown1"],
    ],
)
def test_a_wrong_argument_list_prints_one_usage_line_and_exits_2(argument_list, capsys):
    exit_code = install.main(argument_list)

    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.err == _USAGE_LINE
    assert captured.out == ""


# --------------------------------------------------------------------------------

def test_the_options_of_tools_come_in_either_order():
    request = install.parse_arguments(["tools", "--versions", "f1", "--prefix", "p1"])

    assert request == ToolsRequest(Path("p1"), Path("f1"))


# --------------------------------------------------------------------------------

def test_the_launcher_imports_its_package_and_names_a_missing_pin(tmp_path):
    empty_file1 = tmp_path / "empty1.env"
    empty_file1.write_text("", encoding="utf-8")
    prefix1 = tmp_path / "prefix1"

    result = subprocess.run(
        [
            "/usr/bin/python3",
            "-I",
            str(REPO_DIR / "base" / "install" / "sbx-install"),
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
