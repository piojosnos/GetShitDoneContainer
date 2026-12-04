# --------------------------------------------------------------------------------
# The manifest: what sbx-install has put under the prefix
# --------------------------------------------------------------------------------
# <prefix>/manifest.json maps each tool to the version and sha256 it came from. It
# is written through a temp file and a rename, so a cut run leaves the last good
# entry. The image puts this file in /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import json
import os
from pathlib import Path

from sbx_install.cli import InstallError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

MANIFEST_FILE_NAME = "manifest.json"
_TOOL_MAP_KEY = "tool_map"


# --------------------------------------------------------------------------------
# Reading and writing
# --------------------------------------------------------------------------------

def read_tool_map(prefix_dir: Path) -> dict[str, dict[str, str]]:
    manifest_file = prefix_dir / MANIFEST_FILE_NAME

    if not manifest_file.is_file():
        return {}

    not_a_manifest_text = (
        f"{manifest_file} is not a manifest of sbx-install; remove it to install every tool again"
    )

    try:
        manifest_data = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        raise InstallError(not_a_manifest_text) from None

    if not isinstance(manifest_data, dict) or not isinstance(manifest_data.get(_TOOL_MAP_KEY), dict):
        raise InstallError(not_a_manifest_text)

    return manifest_data[_TOOL_MAP_KEY]


# --------------------------------------------------------------------------------

def write_tool_map(prefix_dir: Path, tool_map: dict[str, dict[str, str]]) -> None:
    manifest_file = prefix_dir / MANIFEST_FILE_NAME
    temp_file = prefix_dir / f"{MANIFEST_FILE_NAME}.tmp"
    text = json.dumps({_TOOL_MAP_KEY: tool_map}, indent=2, sort_keys=True) + "\n"
    temp_file.write_text(text, encoding="utf-8")
    os.replace(temp_file, manifest_file)
