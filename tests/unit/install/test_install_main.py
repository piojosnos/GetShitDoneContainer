# --------------------------------------------------------------------------------
# Tests of the sbx-install command line
# --------------------------------------------------------------------------------
# The argument contract, the root gate and the defaults, and the launcher run as a real
# process: staged in the image layout in a temp directory, under the isolated interpreter
# the image uses. The root check is a parameter, so these run as a normal user.
# --------------------------------------------------------------------------------

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from install_helpers import (
    MACHINE1,
    REPO_DIR,
    VERSIONS_LINE_LIST1,
    HomeLookup,
    install_context,
    layout_of,
    link_real_node_and_npm,
    npm_spec1,
    request_of,
    sha256_of,
    tool_spec1,
    write_npm_package,
    write_tool_archive,
    write_versions_file1,
)
from sbx_core.cli import SbxError
from sbx_core.layout import Layout
from sbx_install import install
from sbx_install.tool_specs import TOOL_SPEC_LIST

_USAGE_LINE = (
    "Usage: sbx-install apt | sbx-install [tools] [--prefix DIR] [--state-dir DIR] "
    "[--best-practices-dir DIR] [--image] --versions FILE | sbx-install code --from DIR "
    "[--agent NAME] [--prefix DIR] [--state-dir DIR] [--best-practices-dir DIR] --versions FILE\n"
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
        ["code"],
        ["code", "--from", "c1", "--from", "c2"],
        ["code", "--from", "c1", "--image"],
        ["code", "--from", "c1"],
        ["code", "--versions", "f1"],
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
        (["apt"], request_of(run_apt=True)),
        (
            ["tools", "--versions", "f1"],
            request_of(run_tools=True, versions_file=Path("f1")),
        ),
        (
            ["tools", "--prefix", "p1", "--versions", "f1"],
            request_of(run_tools=True, versions_file=Path("f1"), prefix_dir=Path("p1")),
        ),
        (
            ["--versions", "f1", "--best-practices-dir", "b1", "--state-dir", "s1", "--prefix", "p1", "--image"],
            request_of(
                run_apt=True,
                run_tools=True,
                versions_file=Path("f1"),
                prefix_dir=Path("p1"),
                state_dir=Path("s1"),
                best_practices_dir=Path("b1"),
                image=True,
            ),
        ),
        (
            ["code", "--from", "c1", "--versions", "f1"],
            request_of(run_code=True, versions_file=Path("f1"), source_dir=Path("c1")),
        ),
        (
            ["code", "--versions", "f1", "--from", "c1", "--agent", "claude", "--prefix", "p1"],
            request_of(
                run_code=True,
                versions_file=Path("f1"),
                source_dir=Path("c1"),
                agent_name="claude",
                prefix_dir=Path("p1"),
            ),
        ),
    ],
)
def test_each_command_form_gives_its_request(argument_list, expected_request):
    assert install.parse_arguments(argument_list) == expected_request


# --------------------------------------------------------------------------------

def test_a_user_other_than_root_is_refused_and_nothing_is_made(tmp_path):
    versions1 = write_versions(tmp_path, f"BEST_PRACTICES_REPO_URL={_URL1}\n")
    home1 = tmp_path / "home1"
    prefix1 = tmp_path / "prefix1"
    state1 = tmp_path / "state1"
    practices1 = tmp_path / "practices1"

    with pytest.raises(SbxError) as error1:
        install._install(
            [
                "tools",
                "--prefix",
                str(prefix1),
                "--state-dir",
                str(state1),
                "--best-practices-dir",
                str(practices1),
                "--versions",
                str(versions1),
            ],
            {"HOME": str(home1)},
            [],
            install_context(home1, is_root=False),
        )

    assert str(error1.value) == "runs as root only; run it again with sudo"

    for path1 in [home1, prefix1, state1, practices1]:
        assert not path1.exists(), path1


# --------------------------------------------------------------------------------

def test_a_missing_state_dir_and_clone_go_under_the_home_of_the_sudo_user():
    lookup1 = HomeLookup(Path("/home1"))
    request1 = install.parse_arguments(["tools", "--versions", "f1"])

    layout1 = install._layout_of(request1, {"SUDO_USER": "user1", "HOME": "/root1"}, lookup1.home_dir_of)

    assert layout1 == Layout(
        Path("/opt/sbx"),
        Path("/home1/.sbx-state"),
        Path("/home1/best-practices"),
        Path("/home1"),
    )
    assert lookup1.user_name_list == ["user1"]


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "environment_map",
    [{"HOME": "/root1"}, {"SUDO_USER": "", "HOME": "/root1"}, {"SUDO_USER": "root", "HOME": "/root1"}],
    ids=["unset", "empty", "root"],
)
def test_a_missing_state_dir_without_a_sudo_user_is_refused_and_names_the_option(environment_map):
    lookup1 = HomeLookup(Path("/home1"))
    request1 = install.parse_arguments(["tools", "--versions", "f1"])

    with pytest.raises(SbxError) as error1:
        install._layout_of(request1, environment_map, lookup1.home_dir_of)

    assert "--state-dir" in str(error1.value)
    assert "sudo" in str(error1.value)
    assert lookup1.user_name_list == []


# --------------------------------------------------------------------------------

def test_the_two_given_dirs_without_a_sudo_user_ask_no_home_lookup():
    lookup1 = HomeLookup(Path("/home1"))
    request1 = install.parse_arguments(
        ["tools", "--state-dir", "/state1", "--best-practices-dir", "/practices1", "--versions", "f1"]
    )

    layout1 = install._layout_of(request1, {"HOME": "/root1"}, lookup1.home_dir_of)

    assert layout1 == Layout(Path("/opt/sbx"), Path("/state1"), Path("/practices1"), Path("/root1"))
    assert lookup1.user_name_list == []


# --------------------------------------------------------------------------------

def test_a_sudo_user_missing_from_the_password_database_is_refused_by_name():
    with pytest.raises(SbxError) as error1:
        install.home_dir_of_user("sbx-no-such-user1")

    assert "sbx-no-such-user1" in str(error1.value)
    assert "password database" in str(error1.value)


# --------------------------------------------------------------------------------

def test_install_with_the_three_roots_and_image_writes_under_the_given_prefix_with_the_shell_settings(tmp_path):
    versions1 = write_versions_file1(tmp_path / "versions1.env")
    home1 = tmp_path / "home1"
    prefix1 = tmp_path / "prefix1"
    state1 = tmp_path / "state1"
    practices1 = tmp_path / "practices1"

    install._install(
        [
            "tools",
            "--prefix",
            str(prefix1),
            "--state-dir",
            str(state1),
            "--best-practices-dir",
            str(practices1),
            "--image",
            "--versions",
            str(versions1),
        ],
        {"HOME": str(home1)},
        [],
        install_context(home1),
    )

    text = (prefix1 / "etc" / "sbx-env.sh").read_text(encoding="utf-8")

    assert f"export SBX_STATE_DIR={state1}\n" in text
    assert "export LANG=C.UTF-8\n" in text

    for path1 in [home1, state1, practices1]:
        assert not path1.exists(), path1


# --------------------------------------------------------------------------------

def test_a_versions_file_without_the_node_pin_refuses_and_writes_nothing(tmp_path):
    versions1 = write_versions(tmp_path, "")
    home1 = tmp_path / "home1"
    prefix1 = tmp_path / "prefix1"

    with pytest.raises(SbxError) as error1:
        install._install(
            [
                "tools",
                "--prefix",
                str(prefix1),
                "--state-dir",
                str(tmp_path / "state1"),
                "--best-practices-dir",
                str(tmp_path / "practices1"),
                "--versions",
                str(versions1),
            ],
            {"HOME": str(home1)},
            TOOL_SPEC_LIST,
            install_context(home1),
        )

    assert str(error1.value) == f"NODE_VERSION is not in {versions1}"
    assert not prefix1.exists()


# --------------------------------------------------------------------------------

def test_a_tight_umask_still_gives_directories_mode_755_and_comes_back(tmp_path, file_server):
    versions1, prefix1, argument_list = stage_tool_run(tmp_path, file_server)
    home1 = tmp_path / "home1"
    original_umask = os.umask(0o077)

    try:
        install._install(argument_list, {"HOME": str(home1)}, [tool_spec1(file_server.base_url)], install_context(home1))
        umask_after_call = os.umask(0o077)
    finally:
        os.umask(original_umask)

    assert umask_after_call == 0o077

    for dir_path in [
        prefix1 / "bin",
        prefix1 / "tools",
        prefix1 / "tools" / "tool1",
        prefix1 / "tools" / "tool1" / "bin",
        prefix1 / "etc",
    ]:
        assert stat.S_IMODE(dir_path.stat().st_mode) == 0o755, dir_path


# --------------------------------------------------------------------------------

def test_a_loose_umask_leaves_nothing_writable_by_group_or_others(tmp_path, file_server):
    versions1, prefix1, argument_list = stage_tool_run(tmp_path, file_server)
    home1 = tmp_path / "home1"
    original_umask = os.umask(0o000)

    try:
        install._install(argument_list, {"HOME": str(home1)}, [tool_spec1(file_server.base_url)], install_context(home1))
    finally:
        os.umask(original_umask)

    path_list = [prefix1] + list(prefix1.rglob("*"))
    loose_path_list = []

    for path1 in path_list:
        if path1.is_symlink():
            continue

        if stat.S_IMODE(path1.stat().st_mode) & 0o022:
            loose_path_list.append(path1)

    assert len(path_list) > 5
    assert loose_path_list == []


# --------------------------------------------------------------------------------

def test_a_loose_umask_leaves_no_npm_file_writable_by_group_or_others(tmp_path, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    prefix1 = tmp_path / "prefix1"
    link_real_node_and_npm(prefix1 / "bin")
    home1 = tmp_path / "home1"
    versions1 = write_versions(tmp_path, "\n".join(VERSIONS_LINE_LIST1) + "\nPKG1_VERSION=1.0.0\n")
    argument_list = [
        "tools",
        "--prefix",
        str(prefix1),
        "--state-dir",
        str(tmp_path / "state1"),
        "--best-practices-dir",
        str(tmp_path / "practices1"),
        "--versions",
        str(versions1),
    ]
    environment_map1 = {"HOME": str(home1), "NPM_CONFIG_REGISTRY": file_server.base_url + "/"}
    original_umask = os.umask(0o000)

    try:
        install._install(argument_list, environment_map1, [npm_spec1()], install_context(home1))
    finally:
        os.umask(original_umask)

    package_dir1 = layout_of(prefix1).tools_dir / "pkg1"
    path_list = [package_dir1] + list(package_dir1.rglob("*"))
    loose_path_list = []

    for path1 in path_list:
        if path1.is_symlink():
            continue

        if stat.S_IMODE(path1.stat().st_mode) & 0o022:
            loose_path_list.append(path1)

    assert len(path_list) > 3
    assert loose_path_list == []


# --------------------------------------------------------------------------------

@pytest.mark.skipif(os.geteuid() == 0, reason="the launcher is refused only for a user other than root")
def test_the_launcher_in_the_image_layout_refuses_a_user_other_than_root_with_one_line(tmp_path):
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
        env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path / "home1")},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stderr == "sbx-install: runs as root only; run it again with sudo\n"
    assert "Traceback" not in result.stderr
    assert not prefix1.exists()


# --------------------------------------------------------------------------------

@pytest.mark.skipif(os.geteuid() == 0, reason="the launcher is refused only for a user other than root")
def test_the_launcher_in_a_checkout_finds_sbx_core_and_refuses_a_user_other_than_root(tmp_path):
    launcher_path = stage_checkout_layout(tmp_path)

    result = subprocess.run(
        ["/usr/bin/python3", "-I", str(launcher_path), "apt"],
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin", "HOME": str(tmp_path / "home1")},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert result.stderr == "sbx-install: runs as root only; run it again with sudo\n"
    assert "ModuleNotFoundError" not in result.stderr


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

# --------------------------------------------------------------------------------

def stage_tool_run(tmp_path: Path, file_server) -> tuple[Path, Path, list[str]]:
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    versions1 = write_versions(
        tmp_path,
        "\n".join(VERSIONS_LINE_LIST1) + f"\nTOOL1_VERSION=1.0.0\nTOOL1_SHA256_ARM64={sha256_of(archive1)}\n",
    )
    prefix1 = tmp_path / "prefix1"
    argument_list = [
        "tools",
        "--prefix",
        str(prefix1),
        "--state-dir",
        str(tmp_path / "state1"),
        "--best-practices-dir",
        str(tmp_path / "practices1"),
        "--versions",
        str(versions1),
    ]

    return versions1, prefix1, argument_list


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


# --------------------------------------------------------------------------------

def stage_checkout_layout(tmp_path: Path) -> Path:
    checkout_dir = tmp_path / "checkout1"
    install_dir = checkout_dir / "base" / "install"
    install_dir.mkdir(parents=True)
    shutil.copy(REPO_DIR / "base" / "install" / "sbx-install", install_dir)
    shutil.copytree(
        REPO_DIR / "base" / "install" / "sbx_install",
        install_dir / "sbx_install",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    shutil.copytree(REPO_DIR / "sbx_core", checkout_dir / "sbx_core", ignore=shutil.ignore_patterns("__pycache__"))

    return install_dir / "sbx-install"
