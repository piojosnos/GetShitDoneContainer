# --------------------------------------------------------------------------------
# The bash.bashrc lines every interactive bash needs
# --------------------------------------------------------------------------------
# Interactive shells read bash.bashrc, not BASH_ENV. The load line comes first, so
# the versions line can use $SBX_PREFIX. The image puts this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
from pathlib import Path

from sbx_core.layout import ENV_LOADED_NAME, ROOT_NAME_LIST, Layout

_FILE_MODE = 0o644


# --------------------------------------------------------------------------------
# The lines
# --------------------------------------------------------------------------------
# Written against the prefix variable, so they hold no path of one layout. They set
# nothing themselves: every value comes from sbx-env.sh.
# --------------------------------------------------------------------------------

def bashrc_line_list(layout: Layout) -> list[str]:
    prefix_text = "$" + ROOT_NAME_LIST[0]
    env_file_text = f"{prefix_text}/{layout.env_file.relative_to(layout.prefix_dir)}"
    tool_versions_text = f"{prefix_text}/{layout.tool_versions_file.relative_to(layout.prefix_dir)}"

    return [
        f'[ "${{{ENV_LOADED_NAME}:-}}" = 1 ] || . "{env_file_text}"',
        f'cat "{tool_versions_text}"',
    ]


# --------------------------------------------------------------------------------
# Adding them
# --------------------------------------------------------------------------------
# Only the lines the file does not hold yet, as whole lines, are appended in order.
# What is there is never rewritten, so other packages' lines stay as they are.
# --------------------------------------------------------------------------------

def add_bashrc_lines(bashrc_file: Path, line_list: list[str]) -> None:
    text = ""

    if bashrc_file.exists():
        text = bashrc_file.read_text(encoding="utf-8", errors="replace")

    present_line_set = set(text.splitlines())
    missing_line_list = []

    for line in line_list:
        if line not in present_line_set:
            missing_line_list.append(line)

    if not missing_line_list:
        return

    added_text = "\n".join(missing_line_list) + "\n"

    if text and not text.endswith("\n"):
        added_text = "\n" + added_text

    descriptor = os.open(bashrc_file, os.O_WRONLY | os.O_APPEND | os.O_CREAT, _FILE_MODE)

    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(added_text)
