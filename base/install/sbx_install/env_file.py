# --------------------------------------------------------------------------------
# sbx-env.sh: the layout as a shell file every bash loads
# --------------------------------------------------------------------------------
# BASH_ENV, bash.bashrc and sbx-run-agent load it; it must stay quiet, idempotent
# and safe under set -eu. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import shlex
import tempfile
from pathlib import Path

from sbx_core.layout import ENV_LOADED_NAME, HOME_RELATIVE_VALUE_BY_NAME_MAP, Layout, layout_value_by_name_map

_DIR_MODE = 0o755
_FILE_MODE = 0o644


# --------------------------------------------------------------------------------
# The text
# --------------------------------------------------------------------------------
# Every value is quoted for the shell. A value that follows HOME is written against
# $HOME, so the file gives each user their own home. The first line stops a shell
# that inherits a loaded environment, so a value its caller changed is kept, as in
# any environment. The PATH line adds the bin directory once in any case.
# --------------------------------------------------------------------------------

def render_env_text(
    layout: Layout,
    pin_value_by_name_map: dict[str, str],
    include_shell_settings: bool,
    include_extra_ca: bool,
) -> str:
    line_list = ["# Written by sbx-install; edits are lost at the next run."]
    line_list.append(f'[ "${{{ENV_LOADED_NAME}:-}}" != 1 ] || return 0')
    value_by_name_map = layout_value_by_name_map(layout, include_shell_settings, include_extra_ca)
    line_list.append(f"export {ENV_LOADED_NAME}={shlex.quote(value_by_name_map[ENV_LOADED_NAME])}")

    for name, value in value_by_name_map.items():
        if name == ENV_LOADED_NAME:
            continue

        if name in HOME_RELATIVE_VALUE_BY_NAME_MAP:
            relative_text = shlex.quote(HOME_RELATIVE_VALUE_BY_NAME_MAP[name])
            line_list.append(f'export {name}="$HOME"/{relative_text}')
        else:
            line_list.append(f"export {name}={shlex.quote(value)}")

    for name, value in pin_value_by_name_map.items():
        line_list.append(f"export {name}={shlex.quote(value)}")

    bin_text = shlex.quote(str(layout.bin_dir))
    line_list.append(f'case ":${{PATH:-}}:" in *:{bin_text}:*) ;; *) PATH={bin_text}"${{PATH:+:$PATH}}" ;; esac')
    line_list.append("export PATH")

    return "\n".join(line_list) + "\n"


# --------------------------------------------------------------------------------
# The file
# --------------------------------------------------------------------------------
# Written whole to a temp file next to it, then moved over the old one, so a shell
# that loads it mid-write never sees half a file.
# --------------------------------------------------------------------------------

def write_env_file(
    layout: Layout,
    pin_value_by_name_map: dict[str, str],
    include_shell_settings: bool,
) -> Path:
    text = render_env_text(layout, pin_value_by_name_map, include_shell_settings, layout.extra_ca_file.is_file())
    env_file = layout.env_file
    env_file.parent.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(dir=env_file.parent, prefix=".sbx-env.")

    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)

        os.chmod(temp_name, _FILE_MODE)
        os.replace(temp_name, env_file)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)

        raise

    return env_file
