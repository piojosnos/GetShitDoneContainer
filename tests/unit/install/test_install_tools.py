# --------------------------------------------------------------------------------
# Tests of sbx-install tools
# --------------------------------------------------------------------------------
# Every case installs from a real HTTP server on 127.0.0.1 into a temp prefix; the
# tools are shell scripts made at run time.
# --------------------------------------------------------------------------------

import hashlib
import io
import json
import os
import stat
import subprocess

import pytest

from install_helpers import (
    MACHINE1,
    sha256_of,
    tool_spec1,
    tool_spec2,
    tool_spec3,
    write_stand_in_file,
    write_tool_archive,
    write_versions,
)
from sbx_install.cli import InstallError
from sbx_install.tools import install_tools


# --------------------------------------------------------------------------------

def test_a_tool_lands_in_its_tool_dir_with_relative_links_and_a_manifest_entry(
    tmp_path, prefix1, file_server
):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    archive_hash1 = sha256_of(archive1)
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={archive_hash1}"],
    )
    agent_file1 = prefix1 / "agents" / "bin" / "agent1"
    agent_file1.parent.mkdir(parents=True)
    agent_file1.write_text("agent1\n", encoding="utf-8")
    output1 = io.StringIO()

    install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], MACHINE1, output1)

    tool_dir1 = prefix1 / "tools" / "tool1"
    tool_file1 = tool_dir1 / "bin" / "tool1"
    alias_file1 = tool_dir1 / "bin" / "tool1-alias"

    assert os.access(tool_file1, os.X_OK)
    assert alias_file1.is_symlink()
    assert os.readlink(alias_file1) == "tool1"
    assert (tool_dir1 / "lib" / "data1.txt").read_text(encoding="utf-8") == "data1\n"
    assert os.readlink(prefix1 / "bin" / "tool1") == "../tools/tool1/bin/tool1"

    result = subprocess.run(
        [str(prefix1 / "bin" / "tool1-alias")], capture_output=True, text=True, check=True
    )

    assert result.stdout == "tool1 1.0.0\n"
    assert json.loads((prefix1 / "manifest.json").read_text(encoding="utf-8")) == {
        "tool_map": {"tool1": {"sha256": archive_hash1, "version": "1.0.0"}}
    }
    assert not (prefix1 / "tools" / "tool1.new").exists()
    assert agent_file1.read_text(encoding="utf-8") == "agent1\n"
    assert file_server.request_path_list == ["/tool1-1.0.0-arm64.tar.gz"]
    assert output1.getvalue() == "installed tool1 1.0.0\n"


# --------------------------------------------------------------------------------

def test_a_rerun_with_the_same_pins_downloads_nothing_and_puts_back_a_removed_link(
    tmp_path, prefix1, file_server
):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    spec_list1 = [tool_spec1(file_server.base_url)]
    install_tools(prefix1, versions1, spec_list1, MACHINE1, io.StringIO())
    (prefix1 / "bin" / "tool1").unlink()
    output1 = io.StringIO()

    install_tools(prefix1, versions1, spec_list1, MACHINE1, output1)

    assert file_server.request_path_list == ["/tool1-1.0.0-arm64.tar.gz"]
    assert output1.getvalue() == "kept tool1 1.0.0\n"
    assert os.readlink(prefix1 / "bin" / "tool1") == "../tools/tool1/bin/tool1"


# --------------------------------------------------------------------------------

def test_a_new_version_pin_replaces_the_tool_in_place(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(
        file_server.www_dir / "tool1-1.0.0-arm64.tar.gz",
        "tool1-1.0.0",
        "1.0.0",
        {"lib/old1.txt": "old1\n"},
    )
    archive2 = write_tool_archive(
        file_server.www_dir / "tool1-1.1.0-arm64.tar.gz",
        "tool1-1.1.0",
        "1.1.0",
        {"lib/new1.txt": "new1\n"},
    )
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    versions2 = write_versions(
        tmp_path / "versions2.env",
        ["TOOL1_VERSION=1.1.0", f"TOOL1_SHA256_ARM64={sha256_of(archive2)}"],
    )
    spec_list1 = [tool_spec1(file_server.base_url)]
    install_tools(prefix1, versions1, spec_list1, MACHINE1, io.StringIO())

    install_tools(prefix1, versions2, spec_list1, MACHINE1, io.StringIO())

    tool_dir1 = prefix1 / "tools" / "tool1"
    result = subprocess.run(
        [str(prefix1 / "bin" / "tool1")], capture_output=True, text=True, check=True
    )

    assert (tool_dir1 / "lib" / "new1.txt").is_file()
    assert not (tool_dir1 / "lib" / "old1.txt").exists()
    assert result.stdout == "tool1 1.1.0\n"
    assert json.loads((prefix1 / "manifest.json").read_text(encoding="utf-8")) == {
        "tool_map": {"tool1": {"sha256": sha256_of(archive2), "version": "1.1.0"}}
    }
    assert not (prefix1 / "tools" / "tool1.new").exists()
    assert not (prefix1 / "tools" / "tool1.old").exists()


# --------------------------------------------------------------------------------

def test_a_cut_run_is_redone_by_the_next_run(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    archive_hash1 = sha256_of(archive1)
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={archive_hash1}"],
    )
    (prefix1 / "tools" / "tool1.new").mkdir(parents=True)
    (prefix1 / "tools" / "tool1.new" / "junk1").write_text("junk1\n", encoding="utf-8")
    (prefix1 / "tools" / "tool1.old").mkdir()
    (prefix1 / "tools" / "tool1.old" / "junk1").write_text("junk1\n", encoding="utf-8")
    (prefix1 / "manifest.json").write_text(
        json.dumps({"tool_map": {"tool1": {"sha256": archive_hash1, "version": "1.0.0"}}}),
        encoding="utf-8",
    )

    install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], MACHINE1, io.StringIO())

    assert file_server.request_path_list == ["/tool1-1.0.0-arm64.tar.gz"]
    assert (prefix1 / "tools" / "tool1" / "bin" / "tool1").is_file()
    assert not (prefix1 / "tools" / "tool1.new").exists()
    assert not (prefix1 / "tools" / "tool1.old").exists()


# --------------------------------------------------------------------------------

def test_a_download_that_does_not_match_its_pin_names_both_hashes_and_leaves_nothing(
    tmp_path, prefix1, file_server
):
    write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    archive_hash1 = sha256_of(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz")
    other_hash1 = hashlib.sha256(b"other1").hexdigest()
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={other_hash1}"],
    )

    with pytest.raises(InstallError) as error1:
        install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], MACHINE1, io.StringIO())

    message1 = str(error1.value)

    assert f"{file_server.base_url}/tool1-1.0.0-arm64.tar.gz" in message1
    assert "sha256 mismatch" in message1
    assert "TOOL1_SHA256_ARM64" in message1
    assert other_hash1 in message1
    assert archive_hash1 in message1
    assert_nothing_installed(prefix1)


# --------------------------------------------------------------------------------

def test_a_cut_download_leaves_nothing_and_the_next_run_installs(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    archive_size1 = archive1.stat().st_size
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    spec_list1 = [tool_spec1(file_server.base_url)]
    file_server.cut_path_set.add("/tool1-1.0.0-arm64.tar.gz")

    with pytest.raises(InstallError) as error1:
        install_tools(prefix1, versions1, spec_list1, MACHINE1, io.StringIO(), retry_wait_seconds_list=[0, 0])

    message1 = str(error1.value)

    assert "stopped after" in message1
    assert f"{archive_size1 // 2} of {archive_size1} bytes" in message1
    assert "sha256 mismatch" not in message1
    assert len(file_server.request_path_list) == 3
    assert_nothing_installed(prefix1)

    file_server.cut_path_set.clear()
    install_tools(prefix1, versions1, spec_list1, MACHINE1, io.StringIO(), retry_wait_seconds_list=[0, 0])

    assert (prefix1 / "tools" / "tool1" / "bin" / "tool1").is_file()


# --------------------------------------------------------------------------------

def test_a_chunked_download_that_is_cut_is_retried_and_then_refused_cleanly(
    tmp_path, prefix1, file_server
):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    file_server.cut_chunked_path_set.add("/tool1-1.0.0-arm64.tar.gz")

    with pytest.raises(InstallError) as error1:
        install_tools(
            prefix1,
            versions1,
            [tool_spec1(file_server.base_url)],
            MACHINE1,
            io.StringIO(),
            retry_wait_seconds_list=[0, 0],
        )

    assert f"{file_server.base_url}/tool1-1.0.0-arm64.tar.gz" in str(error1.value)
    assert len(file_server.request_path_list) == 3
    assert_nothing_installed(prefix1)


# --------------------------------------------------------------------------------

def test_a_server_error_is_retried(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    file_server.fail_once_path_set.add("/tool1-1.0.0-arm64.tar.gz")

    install_tools(
        prefix1,
        versions1,
        [tool_spec1(file_server.base_url)],
        MACHINE1,
        io.StringIO(),
        retry_wait_seconds_list=[0, 0],
    )

    assert file_server.request_path_list == ["/tool1-1.0.0-arm64.tar.gz"] * 2
    assert (prefix1 / "tools" / "tool1" / "bin" / "tool1").is_file()


# --------------------------------------------------------------------------------

def test_a_tool_that_prints_another_version_is_not_recorded(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(
        file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0", printed_version="9.9.9"
    )
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )

    with pytest.raises(InstallError) as error1:
        install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], MACHINE1, io.StringIO())

    assert "tool1 1.0.0" in str(error1.value)
    assert not (prefix1 / "manifest.json").exists()


# --------------------------------------------------------------------------------

def test_a_tool_that_prints_a_longer_version_than_the_pin_is_not_recorded(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(
        file_server.www_dir / "tool1-1.0.1-arm64.tar.gz", "tool1-1.0.1", "1.0.1", printed_version="1.0.10"
    )
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.1", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )

    with pytest.raises(InstallError) as error1:
        install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], MACHINE1, io.StringIO())

    assert "printed 'tool1 1.0.10'" in str(error1.value)
    assert not (prefix1 / "manifest.json").exists()


# --------------------------------------------------------------------------------

def test_a_failed_upgrade_does_not_leave_the_old_version_recorded(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    archive2 = write_tool_archive(
        file_server.www_dir / "tool1-1.1.0-arm64.tar.gz", "tool1-1.1.0", "1.1.0", printed_version="9.9.9"
    )
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    versions2 = write_versions(
        tmp_path / "versions2.env",
        ["TOOL1_VERSION=1.1.0", f"TOOL1_SHA256_ARM64={sha256_of(archive2)}"],
    )
    spec_list1 = [tool_spec1(file_server.base_url)]
    install_tools(prefix1, versions1, spec_list1, MACHINE1, io.StringIO())

    with pytest.raises(InstallError):
        install_tools(prefix1, versions2, spec_list1, MACHINE1, io.StringIO())

    output1 = io.StringIO()
    install_tools(prefix1, versions1, spec_list1, MACHINE1, output1)

    assert output1.getvalue() == "installed tool1 1.0.0\n"
    assert file_server.request_path_list == [
        "/tool1-1.0.0-arm64.tar.gz",
        "/tool1-1.1.0-arm64.tar.gz",
        "/tool1-1.0.0-arm64.tar.gz",
    ]


# --------------------------------------------------------------------------------

def test_a_tool_that_prints_bytes_that_are_not_utf8_still_verifies(tmp_path, prefix1, file_server):
    binary1 = file_server.www_dir / "tool2-2.0.0-arm64"
    binary1.write_bytes(b'#!/bin/sh\nprintf "tool2 2.0.0 \\377\\n"\n')
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL2_VERSION=2.0.0", f"TOOL2_SHA256_ARM64={sha256_of(binary1)}"],
    )
    output1 = io.StringIO()

    install_tools(prefix1, versions1, [tool_spec2(file_server.base_url)], MACHINE1, output1)

    assert output1.getvalue() == "installed tool2 2.0.0\n"


@pytest.mark.parametrize(
    "version_line_list, machine, message_part_list",
    [
        (["TOOL1_SHA256_ARM64=" + "a" * 64], MACHINE1, ["TOOL1_VERSION is not in"]),
        (["TOOL1_VERSION=1.0.0", "TOOL1_SHA256_ARM64=ABC"], MACHINE1, ["TOOL1_SHA256_ARM64", "is not a sha256"]),
        (["TOOL1_VERSION=1.0.0", "TOOL1_SHA256_ARM64=" + "a" * 64], "sparc64", ["unsupported machine sparc64"]),
    ],
    ids=["missing_version", "bad_sha256", "unknown_machine"],
)
def test_bad_input_stops_before_any_download_and_names_what_is_wrong(
    tmp_path, prefix1, file_server, version_line_list, machine, message_part_list
):
    versions1 = write_versions(tmp_path / "versions1.env", version_line_list)

    with pytest.raises(InstallError) as error1:
        install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], machine, io.StringIO())

    for message_part in message_part_list:
        assert message_part in str(error1.value)

    assert file_server.request_path_list == []
    assert not prefix1.exists()


# --------------------------------------------------------------------------------

def test_a_tight_umask_still_gives_directories_mode_755(tmp_path, prefix1, file_server):
    archive1 = write_tool_archive(file_server.www_dir / "tool1-1.0.0-arm64.tar.gz", "tool1-1.0.0", "1.0.0")
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL1_VERSION=1.0.0", f"TOOL1_SHA256_ARM64={sha256_of(archive1)}"],
    )
    original_umask = os.umask(0o077)

    try:
        install_tools(prefix1, versions1, [tool_spec1(file_server.base_url)], MACHINE1, io.StringIO())
        umask_after_call = os.umask(0o077)
    finally:
        os.umask(original_umask)

    assert umask_after_call == 0o077

    for dir_path in [
        prefix1 / "bin",
        prefix1 / "tools",
        prefix1 / "tools" / "tool1",
        prefix1 / "tools" / "tool1" / "bin",
    ]:
        assert stat.S_IMODE(dir_path.stat().st_mode) == 0o755, dir_path


def test_a_bare_binary_lands_in_its_own_tool_dir_with_mode_755(tmp_path, prefix1, file_server):
    binary1 = write_stand_in_file(file_server.www_dir / "tool2-2.0.0-arm64", "tool2 2.0.0")
    binary1.chmod(0o644)
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL2_VERSION=2.0.0", f"TOOL2_SHA256_ARM64={sha256_of(binary1)}"],
    )
    output1 = io.StringIO()

    install_tools(prefix1, versions1, [tool_spec2(file_server.base_url)], MACHINE1, output1)

    tool_file1 = prefix1 / "tools" / "tool2" / "tool2"
    result = subprocess.run([str(prefix1 / "bin" / "tool2")], capture_output=True, text=True, check=True)

    assert stat.S_IMODE(tool_file1.stat().st_mode) == 0o755
    assert os.readlink(prefix1 / "bin" / "tool2") == "../tools/tool2/tool2"
    assert result.stdout == "tool2 2.0.0\n"
    assert json.loads((prefix1 / "manifest.json").read_text(encoding="utf-8")) == {
        "tool_map": {"tool2": {"sha256": sha256_of(binary1), "version": "2.0.0"}}
    }
    assert not (prefix1 / "tools" / "tool2.new").exists()
    assert output1.getvalue() == "installed tool2 2.0.0\n"


# --------------------------------------------------------------------------------

def test_a_tool_with_one_file_for_every_architecture_reads_one_sha256_pin(
    tmp_path, prefix1, file_server
):
    archive1 = write_tool_archive(
        file_server.www_dir / "tool3-3.0.0.tar.gz", "tool3-3.0.0", "3.0.0", tool_name="tool3"
    )
    versions1 = write_versions(
        tmp_path / "versions1.env",
        ["TOOL3_VERSION=3.0.0", f"TOOL3_SHA256={sha256_of(archive1)}"],
    )
    spec3 = tool_spec3(file_server.base_url)

    install_tools(prefix1, versions1, [spec3], MACHINE1, io.StringIO())

    assert (prefix1 / "tools" / "tool3" / "bin" / "tool3").is_file()
    assert file_server.request_path_list == ["/tool3-3.0.0.tar.gz"]
    assert spec3.sha256_pin_name("amd64") == "TOOL3_SHA256"
    assert spec3.sha256_pin_name("arm64") == "TOOL3_SHA256"
    assert spec3.pin_name_list() == ["TOOL3_VERSION", "TOOL3_SHA256"]
    assert tool_spec1("http://127.0.0.1").pin_name_list() == [
        "TOOL1_VERSION",
        "TOOL1_SHA256_AMD64",
        "TOOL1_SHA256_ARM64",
    ]


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def assert_nothing_installed(prefix_dir) -> None:
    tools_dir = prefix_dir / "tools"

    assert not (tools_dir / "tool1").exists()
    assert not (tools_dir / "tool1.new").exists()
    assert list(tools_dir.glob(".download-*")) == []
    assert not (prefix_dir / "manifest.json").exists()
