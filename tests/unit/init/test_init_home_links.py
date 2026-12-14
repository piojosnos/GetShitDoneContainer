# --------------------------------------------------------------------------------
# Tests of the home links step
# --------------------------------------------------------------------------------
# Real directories, files and links inside tmp_path. The step must never delete or
# replace what already sits at a link path.
# --------------------------------------------------------------------------------

import os

import pytest

import home_linker
from init_helpers import REPO_DIR, load_step
from sbx_core.layout import SHARED_HOME_LINK_BY_NAME_MAP, Layout

home_links_step = load_step(REPO_DIR / "base" / "init" / "steps" / "020_home_links.py")
MOVE_AWAY_HINT = (
    "move each named path away (into the state directory if you want to keep its content), "
    "then run sbx-init again; sbx-init never deletes it"
)


# --------------------------------------------------------------------------------
# Making and keeping links
# --------------------------------------------------------------------------------

def test_a_missing_link_is_made_with_the_absolute_target_and_named_in_the_detail(tmp_path):
    link1 = tmp_path / "home1" / "link1"
    target1 = tmp_path / "state1" / "target1"
    link1.parent.mkdir()

    result = home_linker.link_home_result([(link1, target1)])

    assert result.passed
    assert result.detail == f"{link1} -> {target1}"
    assert os.readlink(link1) == str(target1)


# --------------------------------------------------------------------------------

def test_a_correct_link_is_kept_and_named_in_the_detail(tmp_path):
    link1 = tmp_path / "link1"
    target1 = tmp_path / "target1"
    link1.symlink_to(target1)

    result = home_linker.link_home_result([(link1, target1)])

    assert result.passed
    assert result.detail == f"{link1} -> {target1}"
    assert os.readlink(link1) == str(target1)


# --------------------------------------------------------------------------------

def test_a_missing_parent_is_made_before_the_link(tmp_path):
    link1 = tmp_path / "home1" / ".config" / "link1"
    target1 = tmp_path / "target1"

    result = home_linker.link_home_result([(link1, target1)])

    assert result.passed
    assert os.readlink(link1) == str(target1)


# --------------------------------------------------------------------------------
# What is already there
# --------------------------------------------------------------------------------

def test_a_real_directory_is_left_with_its_content_and_every_other_link_is_made(tmp_path):
    dir1 = tmp_path / "dir1"
    link2 = tmp_path / "link2"
    target1 = tmp_path / "target1"
    dir1.mkdir()
    (dir1 / "file1").write_text("text1")

    result = home_linker.link_home_result([(dir1, target1), (link2, target1)])

    assert not result.passed
    assert result.detail == f"1 problems: {dir1} exists and is not the link to {target1}"
    assert result.hint == MOVE_AWAY_HINT
    assert not dir1.is_symlink()
    assert (dir1 / "file1").read_text() == "text1"
    assert os.readlink(link2) == str(target1)


# --------------------------------------------------------------------------------

def test_a_regular_file_is_left_as_it_was(tmp_path):
    file1 = tmp_path / "file1"
    target1 = tmp_path / "target1"
    file1.write_text("text1")

    result = home_linker.link_home_result([(file1, target1)])

    assert not result.passed
    assert result.detail == f"1 problems: {file1} exists and is not the link to {target1}"
    assert not file1.is_symlink()
    assert file1.read_text() == "text1"


# --------------------------------------------------------------------------------

def test_a_link_to_elsewhere_is_left_as_it_was_and_every_clash_is_named(tmp_path):
    link1 = tmp_path / "link1"
    dir2 = tmp_path / "dir2"
    target1 = tmp_path / "target1"
    elsewhere1 = tmp_path / "elsewhere1"
    link1.symlink_to(elsewhere1)
    dir2.mkdir()

    result = home_linker.link_home_result([(link1, target1), (dir2, target1)])

    assert not result.passed
    assert result.detail == (
        f"2 problems: {link1} exists and is not the link to {target1}; "
        f"{dir2} exists and is not the link to {target1}"
    )
    assert os.readlink(link1) == str(elsewhere1)


# --------------------------------------------------------------------------------

@pytest.mark.skipif(os.getuid() == 0, reason="root can write into a read-only directory")
def test_a_home_that_cannot_be_written_fails_naming_the_link_with_its_own_fix(tmp_path):
    home1 = tmp_path / "home1"
    link1 = home1 / "link1"
    home1.mkdir()
    home1.chmod(0o500)

    try:
        result = home_linker.link_home_result([(link1, tmp_path / "target1")])
    finally:
        home1.chmod(0o700)

    assert not result.passed
    assert result.detail == f"{link1}: Permission denied"
    assert result.hint == f"make {home1} writable by the user running sbx-init, then run sbx-init again"


# --------------------------------------------------------------------------------
# The step entry
# --------------------------------------------------------------------------------

def test_the_step_links_each_shared_home_link_of_the_layout_into_the_state_dir(tmp_path):
    layout1 = Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "best-practices1", tmp_path / "home1")
    layout1.home_dir.mkdir()

    result = home_links_step.home_links_result(layout1)

    assert result.passed
    assert SHARED_HOME_LINK_BY_NAME_MAP == {".m2": "m2"}
    assert os.readlink(layout1.home_dir / ".m2") == str(layout1.state_dir / "m2")
    assert [check.name for check in home_links_step.STEP_LIST] == ["home-links"]
