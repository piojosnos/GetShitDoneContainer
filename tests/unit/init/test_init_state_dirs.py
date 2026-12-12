# --------------------------------------------------------------------------------
# Tests of the state directories step
# --------------------------------------------------------------------------------
# The step makes the one list of state directories and keeps what exists.
# --------------------------------------------------------------------------------

import os

import pytest

from init_helpers import REPO_DIR, load_step
from sbx_core import hints
from sbx_core.layout import STATE_DIR_NAME_LIST

state_dirs_step = load_step(REPO_DIR / "base" / "init" / "steps" / "010_state_dirs.py")
state_dirs_check = load_step(REPO_DIR / "base" / "selfcheck" / "checks" / "030_state_dirs.py")


# --------------------------------------------------------------------------------
# Making the directories
# --------------------------------------------------------------------------------

def test_the_step_makes_every_listed_dir_with_its_parents_and_names_no_agent(tmp_path):
    state1 = tmp_path / "state1"
    state1.mkdir()

    result = state_dirs_step.make_state_dirs_result(state1)

    assert result.passed
    assert result.detail == f"shell, gh, git, cache/npm, cache/uv, m2 exist under {state1}"

    for name in STATE_DIR_NAME_LIST:
        assert (state1 / name).is_dir()


# --------------------------------------------------------------------------------

def test_existing_dirs_are_kept_and_count_as_made(tmp_path):
    state1 = tmp_path / "state1"
    (state1 / "gh").mkdir(parents=True)
    (state1 / "gh" / "file1").write_text("text1")

    result = state_dirs_step.make_state_dirs_result(state1)

    assert result.passed
    assert (state1 / "gh" / "file1").read_text() == "text1"


# --------------------------------------------------------------------------------

def test_the_init_step_and_the_check_make_and_verify_the_same_list(tmp_path):
    state1 = tmp_path / "state1"
    state1.mkdir()

    state_dirs_step.make_state_dirs_result(state1)

    assert state_dirs_check.state_dirs_result(state1).passed


# --------------------------------------------------------------------------------
# Refusals and failures
# --------------------------------------------------------------------------------

def test_a_regular_file_where_a_state_dir_belongs_fails_naming_it(tmp_path):
    state1 = tmp_path / "state1"
    state1.mkdir()
    (state1 / "gh").write_text("text1")

    result = state_dirs_step.make_state_dirs_result(state1)

    assert not result.passed
    assert str(state1 / "gh") in result.detail
    assert (state1 / "gh").read_text() == "text1"


# --------------------------------------------------------------------------------

@pytest.mark.skipif(os.getuid() == 0, reason="root can write to a read-only directory")
def test_a_read_only_state_dir_fails_with_the_writable_fix(tmp_path):
    state1 = tmp_path / "state1"
    state1.mkdir()
    state1.chmod(0o555)

    try:
        result = state_dirs_step.make_state_dirs_result(state1)
    finally:
        state1.chmod(0o755)

    assert not result.passed
    assert result.hint == hints.state_writable_hint()


# --------------------------------------------------------------------------------

def test_the_check_fix_line_points_at_sbx_init(tmp_path):
    result = state_dirs_check.state_dirs_result(tmp_path / "state1")

    assert not result.passed
    assert result.hint == hints.init_hint()
