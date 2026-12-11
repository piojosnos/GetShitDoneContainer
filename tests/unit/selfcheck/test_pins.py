# --------------------------------------------------------------------------------
# Tests of the pin readers
# --------------------------------------------------------------------------------

import pins
from helpers import TEMURIN_VERSION1
from sbx_core import hints


# --------------------------------------------------------------------------------
# Pins
# --------------------------------------------------------------------------------

def test_pin_map_or_missing_reads_the_names_from_the_file(tmp_path):
    versions1 = tmp_path / "versions1"
    versions1.write_text("# comment1\n\nNAME1=a=b\nNAME2=c\n")

    pin_map, missing_result = pins.pin_map_or_missing(["NAME1", "NAME2"], versions1)

    assert pin_map == {"NAME1": "a=b", "NAME2": "c"}
    assert missing_result is None


# --------------------------------------------------------------------------------

def test_pin_map_or_missing_names_the_first_missing_name_or_file(tmp_path):
    versions1 = tmp_path / "versions1"
    versions1.write_text("NAME1=a\n")

    pin_map, missing_result = pins.pin_map_or_missing(["NAME1", "NAME2"], versions1)
    _, missing_file_result = pins.pin_map_or_missing(["NAME1"], tmp_path / "missing1")

    assert pin_map == {}
    assert missing_result.detail.startswith("NAME2 is not in ")
    assert missing_file_result.detail.startswith("NAME1 is not in ")


# --------------------------------------------------------------------------------

def test_missing_pin_result_fails_with_the_host_rebuild_command(tmp_path):
    result = pins.missing_pin_result("NAME1", tmp_path / "versions1")

    assert not result.passed
    assert result.detail == f"NAME1 is not in {tmp_path / 'versions1'}"
    assert result.hint == hints.rebuild_hint()


# --------------------------------------------------------------------------------

def test_jdk_version_is_the_version_up_to_its_first_underscore():
    assert pins.jdk_version(TEMURIN_VERSION1) == "21.0.12"
    assert pins.jdk_version("21.0.12") == "21.0.12"
