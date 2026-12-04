# --------------------------------------------------------------------------------
# Tests of sbx-install tools
# --------------------------------------------------------------------------------
# Every case installs from a real HTTP server on 127.0.0.1 into a temp prefix; the
# tools are shell scripts made at run time.
# --------------------------------------------------------------------------------

import io
import json
import os
import subprocess

from install_helpers import MACHINE1, sha256_of, tool_spec1, write_tool_archive, write_versions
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
