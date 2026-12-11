# --------------------------------------------------------------------------------
# Tests of the path helpers
# --------------------------------------------------------------------------------

from sbx_core import path_helpers


# --------------------------------------------------------------------------------
# Path helpers
# --------------------------------------------------------------------------------

def test_is_under_holds_for_the_root_itself_and_its_children_only():
    assert path_helpers.is_under("/home", "/home")
    assert path_helpers.is_under("/home/sandbox/bin", "/home")
    assert not path_helpers.is_under("/homework/bin", "/home")


# --------------------------------------------------------------------------------

def test_path_is_present_holds_for_a_dangling_link(tmp_path):
    (tmp_path / "link1").symlink_to(tmp_path / "missing1")

    assert path_helpers.path_is_present(tmp_path / "link1")
    assert not path_helpers.path_is_present(tmp_path / "missing1")


# --------------------------------------------------------------------------------

def test_link_text_returns_the_link_text_and_none_for_a_file(tmp_path):
    (tmp_path / "file1").write_text("text1")
    (tmp_path / "link1").symlink_to("file1")

    assert path_helpers.link_text(tmp_path / "link1") == "file1"
    assert path_helpers.link_text(tmp_path / "file1") is None
