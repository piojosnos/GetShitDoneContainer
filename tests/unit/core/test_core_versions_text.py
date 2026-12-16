# --------------------------------------------------------------------------------
# Tests of versions_line_text, the one renderer of the versions line
# --------------------------------------------------------------------------------

import pytest

from sbx_core.versions_text import jdk_version, versions_line_text

PIN_MAP1 = {
    "GSD_CORE_VERSION": "1.15.0",
    "NODE_VERSION": "24.21.0",
    "TEMURIN_VERSION": "21.0.12_8",
    "MAVEN_VERSION": "3.9.11",
    "TOOL1_VERSION": "1.0.0",
    "TOOL2_VERSION": "2.0.0",
}
BASE_TEXT1 = "gsd 1.15.0 | node 24.21.0 | jdk 21.0.12 | mvn 3.9.11 | python 3.12.3"


def test_with_no_agent_field_the_line_is_the_base_fields():
    assert versions_line_text(PIN_MAP1, [], "3.12.3") == BASE_TEXT1


# --------------------------------------------------------------------------------

def test_the_agent_fields_come_first_in_their_order():
    field_list1 = [("tool1", "TOOL1_VERSION"), ("tool2", "TOOL2_VERSION")]

    assert versions_line_text(PIN_MAP1, field_list1, "3.12.3") == "tool1 1.0.0 | tool2 2.0.0 | " + BASE_TEXT1


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("removed_name_list", "emptied_name", "expected_name"),
    [
        (["TOOL1_VERSION", "GSD_CORE_VERSION"], "", "TOOL1_VERSION"),
        ([], "MAVEN_VERSION", "MAVEN_VERSION"),
    ],
)
def test_a_missing_or_empty_pin_is_a_key_error_naming_it(removed_name_list, emptied_name, expected_name):
    pin_map1 = dict(PIN_MAP1)

    for name in removed_name_list:
        del pin_map1[name]

    if emptied_name:
        pin_map1[emptied_name] = ""

    with pytest.raises(KeyError) as error1:
        versions_line_text(pin_map1, [("tool1", "TOOL1_VERSION")], "3.12.3")

    assert error1.value.args[0] == expected_name


# --------------------------------------------------------------------------------

def test_jdk_version_is_the_version_up_to_its_first_underscore():
    assert jdk_version("21.0.12_8") == "21.0.12"
    assert jdk_version("21.0.12") == "21.0.12"
