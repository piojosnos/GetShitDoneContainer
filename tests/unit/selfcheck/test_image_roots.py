# --------------------------------------------------------------------------------
# Tests of the roots of the base image
# --------------------------------------------------------------------------------

from pathlib import Path

import image_roots
from helpers import load_shared_check, write_file
from sbx_core.layout import Layout

image_root_owned = load_shared_check("250_image_root_owned")
image_paths_protected = load_shared_check("260_image_paths_protected")


# --------------------------------------------------------------------------------
# Image roots
# --------------------------------------------------------------------------------

def test_the_sbx_commands_are_the_files_with_the_prefix_and_nothing_else_in_the_dir(tmp_path):
    write_file(tmp_path / "bin1" / "sbx-b")
    write_file(tmp_path / "bin1" / "sbx-a")
    write_file(tmp_path / "bin1" / "uv")
    write_file(tmp_path / "bin1" / "other-sbx-c")

    assert image_roots.sbx_command_list(tmp_path / "bin1") == [tmp_path / "bin1" / "sbx-a", tmp_path / "bin1" / "sbx-b"]


# --------------------------------------------------------------------------------

def test_the_base_dirs_are_the_library_dirs_the_agent_library_dir_the_config_dir_and_the_prefix(tmp_path):
    layout1 = layout_in(tmp_path)

    assert image_roots.base_dir_list(layout1) == [
        Path("/usr/local/lib/sbx-core"),
        Path("/usr/local/lib/sbx-agents"),
        Path("/usr/local/lib/sbx-install"),
        Path("/usr/local/lib/sbx-init"),
        Path("/usr/local/lib/sbx-selfcheck"),
        Path("/etc/sbx"),
        tmp_path / "prefix1",
    ]


# --------------------------------------------------------------------------------

def test_the_base_roots_are_the_base_dirs_and_the_sbx_commands(tmp_path):
    layout1 = layout_in(tmp_path)

    assert image_roots.base_root_list(layout1) == image_roots.base_dir_list(layout1) + image_roots.sbx_command_list(layout1.command_dir)


# --------------------------------------------------------------------------------

def test_the_three_launchers_are_listed(tmp_path):
    assert image_roots.launcher_file_list(layout_in(tmp_path)) == [
        Path("/usr/local/lib/sbx-selfcheck/sbx-selfcheck"),
        Path("/usr/local/lib/sbx-init/sbx-init"),
        Path("/usr/local/lib/sbx-install/sbx-install"),
    ]


# --------------------------------------------------------------------------------

def test_a_dir_without_sbx_commands_gives_no_commands(tmp_path):
    assert image_roots.sbx_command_list(tmp_path / "missing1") == []


# --------------------------------------------------------------------------------

def test_no_start_hook_dir_is_left_in_the_roots():
    assert not hasattr(image_roots, "HOOK_DIR")


# --------------------------------------------------------------------------------

def test_the_ownership_check_and_the_protected_paths_check_share_the_base_roots():
    assert image_root_owned.base_root_list is image_roots.base_root_list
    assert image_paths_protected.base_root_list is image_roots.base_root_list


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def layout_in(tmp_path: Path) -> Layout:
    return Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "best-practices1", tmp_path / "home1")
