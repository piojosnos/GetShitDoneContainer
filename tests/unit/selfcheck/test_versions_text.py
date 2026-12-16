# --------------------------------------------------------------------------------
# Tests of the versions line text
# --------------------------------------------------------------------------------

import platform
from pathlib import Path

import pytest

import versions_text
from helpers import write_versions


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

BASE_VERSIONS_TEXT1 = "gsd 1.15.0 | node 24.21.0 | jdk 21.0.12 | mvn 3.9.11 | python 3.12.3"
FIELD_LIST1 = [("tool1", "TOOL1_VERSION")]


# --------------------------------------------------------------------------------
# Versions line text
# --------------------------------------------------------------------------------

def test_expected_base_versions_text_is_built_from_the_pins_and_the_python_version(versions1):
    assert versions_text.expected_base_versions_text(versions1, "3.12.3") == BASE_VERSIONS_TEXT1


# --------------------------------------------------------------------------------

def test_expected_base_versions_text_uses_the_running_python_by_default(versions1):
    text = versions_text.expected_base_versions_text(versions1)

    assert text.endswith(f"| python {platform.python_version()}")


# --------------------------------------------------------------------------------

def test_expected_base_versions_text_names_the_missing_pin(tmp_path, versions1):
    versions2 = tmp_path / "versions2.env"
    versions2.write_text(versions1.read_text().replace("MAVEN_VERSION=3.9.11\n", ""))

    with pytest.raises(KeyError, match="MAVEN_VERSION"):
        versions_text.expected_base_versions_text(versions2, "3.12.3")


# --------------------------------------------------------------------------------
# The line of an agent image
# --------------------------------------------------------------------------------

def test_versions_line_result_passes_for_the_agent_fields_and_the_base_text(tmp_path, line1):
    versions2 = tool_versions(tmp_path)
    line1.write_text("tool1 1 | " + versions_text.expected_base_versions_text(versions2) + "\n")

    result = versions_text.versions_line_result(FIELD_LIST1, line1, versions2)

    assert result.passed


# --------------------------------------------------------------------------------

def test_versions_line_result_fails_when_one_field_differs(tmp_path, line1):
    versions2 = tool_versions(tmp_path)
    base_text = versions_text.expected_base_versions_text(versions2)
    line1.write_text("tool1 1 | " + base_text.replace("node 24.21.0", "node 24.21.1") + "\n")

    result = versions_text.versions_line_result(FIELD_LIST1, line1, versions2)

    assert not result.passed
    assert "node 24.21.1" in result.detail
    assert "node 24.21.0" in result.detail
    assert "sbx-upgrade" in result.hint


# --------------------------------------------------------------------------------

def test_versions_line_result_fails_when_the_file_holds_two_lines(tmp_path, line1):
    versions2 = tool_versions(tmp_path)
    base_text = versions_text.expected_base_versions_text(versions2)
    line1.write_text("tool1 1 | " + base_text + "\n" + "tool1 1 | " + base_text + "\n")

    assert not versions_text.versions_line_result(FIELD_LIST1, line1, versions2).passed


# --------------------------------------------------------------------------------

def test_versions_line_result_fails_when_the_file_is_missing(tmp_path):
    result = versions_text.versions_line_result(FIELD_LIST1, tmp_path / "missing1", tool_versions(tmp_path))

    assert not result.passed
    assert "missing1" in result.detail


# --------------------------------------------------------------------------------

def test_versions_line_result_names_a_missing_agent_pin_before_a_base_pin(tmp_path, line1):
    empty_versions = tmp_path / "empty1.env"
    empty_versions.write_text("")
    line1.write_text("anything\n")

    result = versions_text.versions_line_result(FIELD_LIST1, line1, empty_versions)

    assert not result.passed
    assert result.detail == f"TOOL1_VERSION is not in {empty_versions}"


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def tool_versions(tmp_path: Path) -> Path:
    return write_versions(tmp_path / "versions2.env", ["TOOL1_VERSION=1"])
