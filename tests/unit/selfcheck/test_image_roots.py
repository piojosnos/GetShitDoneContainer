# --------------------------------------------------------------------------------
# Tests of the roots of the base image
# --------------------------------------------------------------------------------

from pathlib import Path

import image_roots
from helpers import load_shared_check
from sbx_core.layout import Layout

image_root_owned = load_shared_check("250_image_root_owned")
image_paths_protected = load_shared_check("260_image_paths_protected")


# --------------------------------------------------------------------------------
# Image roots
# --------------------------------------------------------------------------------

def test_the_base_roots_are_the_prefix_alone(tmp_path):
    layout1 = layout_in(tmp_path)

    assert image_roots.base_root_list(layout1) == [tmp_path / "prefix1"]


# --------------------------------------------------------------------------------

def test_the_three_launchers_are_listed_under_the_prefix(tmp_path):
    assert image_roots.launcher_file_list(layout_in(tmp_path)) == [
        tmp_path / "prefix1" / "lib" / "sbx-selfcheck" / "sbx-selfcheck",
        tmp_path / "prefix1" / "lib" / "sbx-init" / "sbx-init",
        tmp_path / "prefix1" / "lib" / "sbx-install" / "sbx-install",
    ]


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
