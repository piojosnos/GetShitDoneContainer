# --------------------------------------------------------------------------------
# The installer's checks on the pins it reads
# --------------------------------------------------------------------------------
# A pin must be there; a sha256 pin is 64 lowercase hex characters. sbx_core.pins
# reads versions.env. The image puts this file in /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import re
from pathlib import Path

from sbx_core.cli import SbxError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}", re.ASCII)


# --------------------------------------------------------------------------------
# The required pins
# --------------------------------------------------------------------------------

def required_pin(pin_map: dict[str, str], pin_name: str, versions_file: Path) -> str:
    value = pin_map.get(pin_name, "")

    if not value:
        raise SbxError(f"{pin_name} is not in {versions_file}")

    return value


# --------------------------------------------------------------------------------

def required_sha256_pin(pin_map: dict[str, str], pin_name: str, versions_file: Path) -> str:
    value = required_pin(pin_map, pin_name, versions_file)

    if _SHA256_PATTERN.fullmatch(value) is None:
        raise SbxError(f"{pin_name} in {versions_file} is not a sha256: 64 lowercase hex characters")

    return value
