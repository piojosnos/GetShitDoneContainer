# --------------------------------------------------------------------------------
# The versions line every shell prints
# --------------------------------------------------------------------------------
# The installer writes the line and the selfcheck checks it, so both render it
# here. The image puts this file in <prefix>/lib/sbx-core/sbx_core/.
# --------------------------------------------------------------------------------

from collections.abc import Mapping


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

BASE_PIN_NAME_LIST = ["GSD_CORE_VERSION", "NODE_VERSION", "TEMURIN_VERSION", "MAVEN_VERSION"]


# --------------------------------------------------------------------------------
# Parts of a version pin
# --------------------------------------------------------------------------------

def jdk_version(temurin_version: str) -> str:
    return temurin_version.partition("_")[0]


# --------------------------------------------------------------------------------
# The line
# --------------------------------------------------------------------------------
# The agent fields come first, in the order given, then the base fields. A missing
# or empty pin is a KeyError naming it; the agent pins are checked first.
# --------------------------------------------------------------------------------

def versions_line_text(
    pin_map: Mapping[str, str],
    agent_field_list: list[tuple[str, str]],
    python_version: str,
) -> str:
    for _, pin_name in agent_field_list:
        _check_pin(pin_map, pin_name)

    for pin_name in BASE_PIN_NAME_LIST:
        _check_pin(pin_map, pin_name)

    field_list = []

    for label, pin_name in agent_field_list:
        field_list.append(f"{label} {pin_map[pin_name]}")

    field_list.append(f"gsd {pin_map['GSD_CORE_VERSION']}")
    field_list.append(f"node {pin_map['NODE_VERSION']}")
    field_list.append(f"jdk {jdk_version(pin_map['TEMURIN_VERSION'])}")
    field_list.append(f"mvn {pin_map['MAVEN_VERSION']}")
    field_list.append(f"python {python_version}")

    return " | ".join(field_list)


# --------------------------------------------------------------------------------

def _check_pin(pin_map: Mapping[str, str], pin_name: str) -> None:
    if not pin_map.get(pin_name):
        raise KeyError(pin_name)
