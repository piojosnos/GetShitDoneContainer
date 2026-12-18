# --------------------------------------------------------------------------------
# Tests of the npm kind of sbx-install tools
# --------------------------------------------------------------------------------
# Every case runs the real node and npm of the dev sandbox against a static registry
# served from a temp directory on 127.0.0.1; no package comes from the network.
# --------------------------------------------------------------------------------

import io
import os
import subprocess

import pytest

from install_helpers import (
    MACHINE1,
    FileServer,
    layout_of,
    link_real_node_and_npm,
    npm_spec1,
    sha256_of,
    tool_spec1,
    write_npm_package,
    write_tool_archive,
    write_versions,
)
from sbx_core.cli import SbxError
from sbx_install.tools import install_tools


# --------------------------------------------------------------------------------

def test_an_npm_package_lands_in_its_tool_dir_with_its_own_commands_linked(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.0"])
    output1 = io.StringIO()

    install_tools(
        layout_of(prefix1),
        versions1,
        [npm_spec1()],
        MACHINE1,
        {"NPM_CONFIG_REGISTRY": file_server.base_url + "/"},
        output1,
    )

    tool_dir1 = prefix1 / "tools" / "pkg1"
    result = subprocess.run([str(prefix1 / "bin" / "pkg1")], capture_output=True, text=True, check=True)

    assert output1.getvalue() == "installed pkg1 1.0.0\n"
    assert (tool_dir1 / "lib" / "node_modules" / "pkg1" / "package.json").is_file()
    assert (tool_dir1 / "bin" / "pkg1").is_symlink()
    assert not os.path.isabs(os.readlink(tool_dir1 / "bin" / "pkg1"))
    assert os.readlink(prefix1 / "bin" / "pkg1") == "../tools/pkg1/bin/pkg1"
    assert result.stdout == "pkg1 1.0.0\n"
    assert sorted(os.listdir(tool_dir1)) == ["bin", "lib"]
    assert sorted(os.listdir(prefix1 / "tools")) == ["pkg1"]


# --------------------------------------------------------------------------------

def test_a_rerun_at_the_same_pin_keeps_the_package_and_asks_the_registry_nothing(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.0"])
    environment_map1 = registry_environment(file_server)
    install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, environment_map1, io.StringIO())
    file_server.request_path_list.clear()
    output1 = io.StringIO()

    install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, environment_map1, output1)

    assert output1.getvalue() == "kept pkg1 1.0.0\n"
    assert file_server.request_path_list == []


# --------------------------------------------------------------------------------

def test_a_new_pin_replaces_the_package_in_place(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0", "2.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.0"])
    versions2 = write_versions(tmp_path / "versions2.env", ["PKG1_VERSION=2.0.0"])
    environment_map1 = registry_environment(file_server)
    install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, environment_map1, io.StringIO())
    output1 = io.StringIO()

    install_tools(layout_of(prefix1), versions2, [npm_spec1()], MACHINE1, environment_map1, output1)

    package_json = prefix1 / "tools" / "pkg1" / "lib" / "node_modules" / "pkg1" / "package.json"

    assert output1.getvalue() == "installed pkg1 2.0.0\n"
    assert '"version": "2.0.0"' in package_json.read_text(encoding="utf-8")
    assert not (prefix1 / "tools" / "pkg1.new").exists()
    assert not (prefix1 / "tools" / "pkg1.old").exists()


# --------------------------------------------------------------------------------

def test_a_package_that_prints_a_longer_version_than_the_pin_fails_and_is_not_kept(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.1"], {"1.0.1": "1.0.10"})
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.1"])
    environment_map1 = registry_environment(file_server)

    with pytest.raises(SbxError) as error1:
        install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, environment_map1, io.StringIO())

    assert "printed 'pkg1 1.0.10'" in str(error1.value)
    file_server.request_path_list.clear()

    with pytest.raises(SbxError):
        install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, environment_map1, io.StringIO())

    assert "/pkg1/-/pkg1-1.0.1.tgz" in file_server.request_path_list


# --------------------------------------------------------------------------------

def test_npm_reads_the_npmrc_of_the_prefix_and_not_the_one_in_the_callers_home(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    (prefix1 / "etc").mkdir()
    (prefix1 / "etc" / "npmrc").write_text(f"registry={file_server.base_url}/\n", encoding="ascii")
    home1 = tmp_path / "home1"
    home1.mkdir()
    (home1 / ".npmrc").write_text("registry=http://127.0.0.1:9/\n", encoding="ascii")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.0"])

    install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, {"HOME": str(home1)}, io.StringIO())

    assert (prefix1 / "tools" / "pkg1" / "bin" / "pkg1").is_symlink()
    assert os.listdir(home1) == [".npmrc"]


# --------------------------------------------------------------------------------

def test_an_npm_prefix_in_the_callers_environment_changes_nothing(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.0"])
    environment_map1 = registry_environment(file_server)
    environment_map1["NPM_CONFIG_PREFIX"] = str(tmp_path / "elsewhere1")

    install_tools(layout_of(prefix1), versions1, [npm_spec1()], MACHINE1, environment_map1, io.StringIO())

    assert (prefix1 / "tools" / "pkg1" / "lib" / "node_modules" / "pkg1").is_dir()
    assert not (tmp_path / "elsewhere1").exists()


# --------------------------------------------------------------------------------

def test_a_run_never_touches_the_callers_home_and_leaves_no_scratch_dir(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}", "PKG1_VERSION=1.0.0"],
    )
    environment_map1 = registry_environment(file_server)
    environment_map1["HOME"] = str(tmp_path / "home1")

    install_tools(
        layout_of(prefix1),
        versions1,
        [tool_spec1(file_server.base_url), npm_spec1()],
        MACHINE1,
        environment_map1,
        io.StringIO(),
    )

    assert not (tmp_path / "home1").exists()
    assert sorted(os.listdir(prefix1 / "tools")) == ["pkg1", "tool1"]


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def registry_environment(file_server: FileServer) -> dict[str, str]:
    return {"NPM_CONFIG_REGISTRY": file_server.base_url + "/"}
