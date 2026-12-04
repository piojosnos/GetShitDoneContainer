# --------------------------------------------------------------------------------
# The pins sbx-install reads from versions.env
# --------------------------------------------------------------------------------
# NAME=value lines are read as text and never run, the same reading as build.sh. A
# pin is never a default. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import re
from pathlib import Path

from sbx_install.cli import InstallError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_PIN_LINE_PATTERN = re.compile(r"([A-Z_][A-Z0-9_]*)=(.*)", re.ASCII)
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}", re.ASCII)


# --------------------------------------------------------------------------------
# Reading the pins
# --------------------------------------------------------------------------------
# A line that is not NAME=value (a comment, a blank line) is skipped. A value is
# the text after the first equals sign, as written; nothing in it is expanded.
# --------------------------------------------------------------------------------

def read_pins(versions_file: Path) -> dict[str, str]:
    try:
        text = versions_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise InstallError(f"cannot read {versions_file}") from None

    pin_map = {}

    for line in text.splitlines():
        match = _PIN_LINE_PATTERN.fullmatch(line)

        if match is None:
            continue

        pin_map[match.group(1)] = match.group(2)

    return pin_map


# --------------------------------------------------------------------------------

def required_pin(pin_map: dict[str, str], pin_name: str, versions_file: Path) -> str:
    value = pin_map.get(pin_name, "")

    if not value:
        raise InstallError(f"{pin_name} is not in {versions_file}")

    return value


# --------------------------------------------------------------------------------

def required_sha256_pin(pin_map: dict[str, str], pin_name: str, versions_file: Path) -> str:
    value = required_pin(pin_map, pin_name, versions_file)

    if _SHA256_PATTERN.fullmatch(value) is None:
        raise InstallError(f"{pin_name} in {versions_file} is not a sha256: 64 lowercase hex characters")

    return value
