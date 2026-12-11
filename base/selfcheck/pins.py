# --------------------------------------------------------------------------------
# The pins of the image
# --------------------------------------------------------------------------------
# /etc/sbx/versions.env holds one NAME=value pin per line, read by sbx_core.pins.
# A missing file reads as no pins, so a check names the missing pin. The image puts
# this file in /usr/local/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

from pathlib import Path

from paths import VERSIONS_FILE
from sbx_core.check_result import CheckResult, failed
from sbx_core.hints import rebuild_hint
from sbx_core.pins import read_pins


# --------------------------------------------------------------------------------
# Reading pins
# --------------------------------------------------------------------------------

def pin_value(name: str, versions_file: Path = VERSIONS_FILE) -> str:
    if not versions_file.is_file():
        return ""

    return read_pins(versions_file).get(name, "")


# --------------------------------------------------------------------------------

def missing_pin_result(name: str) -> CheckResult:
    return failed(f"{name} is not in {VERSIONS_FILE}", rebuild_hint())


# --------------------------------------------------------------------------------

def pin_map_or_missing(
    pin_name_list: list[str],
    versions_file: Path = VERSIONS_FILE,
) -> tuple[dict[str, str], CheckResult | None]:
    value_by_name_map = {}

    for name in pin_name_list:
        value = pin_value(name, versions_file)

        if not value:
            return {}, missing_pin_result(name)

        value_by_name_map[name] = value

    return value_by_name_map, None


# --------------------------------------------------------------------------------
# Parts of a version pin
# --------------------------------------------------------------------------------

def jdk_version(temurin_version: str) -> str:
    return temurin_version.partition("_")[0]
