# --------------------------------------------------------------------------------
# The one reader of versions.env
# --------------------------------------------------------------------------------
# NAME=value lines are read as text and never run. A pin is never a default. The
# host imports this file from the tools clone; the image puts it in
# /usr/local/lib/sbx-core/sbx_core/.
# --------------------------------------------------------------------------------

import re
from pathlib import Path

from sbx_core.cli import SbxError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_PIN_LINE_PATTERN = re.compile(r"([A-Z_][A-Z0-9_]*)=(.*)", re.ASCII)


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
        raise SbxError(f"cannot read {versions_file}") from None

    pin_map = {}

    for line in text.splitlines():
        match = _PIN_LINE_PATTERN.fullmatch(line)

        if match is None:
            continue

        pin_map[match.group(1)] = match.group(2)

    return pin_map
