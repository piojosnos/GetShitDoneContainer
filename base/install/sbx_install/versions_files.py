# --------------------------------------------------------------------------------
# The pin record and the versions line under the prefix
# --------------------------------------------------------------------------------
# The line names every agent found under the prefix, whichever run placed it, so a
# later agent's run never drops the first. The image puts this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import importlib.util
import os
from pathlib import Path

from sbx_core.agent_description import AgentDescription
from sbx_core.cli import SbxError
from sbx_core.layout import AGENT_CONFIG_NAME_BY_AGENT_MAP, Layout
from sbx_core.pins import read_pins
from sbx_core.versions_text import versions_line_text

AGENT_DESCRIPTION_FILE_TEMPLATE = "{agent}_shared.py"
_DIR_MODE = 0o755
_FILE_MODE = 0o644


# --------------------------------------------------------------------------------
# The pin record
# --------------------------------------------------------------------------------
# A copy of the given versions file, byte for byte, so the selfcheck reads the pins
# the image was built with.
# --------------------------------------------------------------------------------

def write_versions_record(layout: Layout, versions_file: Path) -> Path:
    content = versions_file.read_bytes()
    layout.etc_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
    layout.versions_file.write_bytes(content)
    os.chmod(layout.versions_file, _FILE_MODE)

    return layout.versions_file


# --------------------------------------------------------------------------------
# The versions line
# --------------------------------------------------------------------------------
# Rendered whole from the pins and the agent descriptions under the prefix, never
# from the old line. A missing pin is refused before anything is written.
# --------------------------------------------------------------------------------

def write_versions_line(layout: Layout, versions_file: Path, python_version: str) -> Path:
    pin_map = read_pins(versions_file)
    agent_field_list = installed_agent_field_list(layout)

    try:
        line = versions_line_text(pin_map, agent_field_list, python_version)
    except KeyError as e:
        raise SbxError(f"{e.args[0]} is not in {versions_file}") from None

    layout.etc_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
    layout.tool_versions_file.write_text(line + "\n", encoding="utf-8")
    os.chmod(layout.tool_versions_file, _FILE_MODE)

    return layout.tool_versions_file


# --------------------------------------------------------------------------------

def installed_agent_field_list(layout: Layout) -> list[tuple[str, str]]:
    field_list = []

    for agent_name in AGENT_CONFIG_NAME_BY_AGENT_MAP:
        description_file = layout.agents_lib_dir / AGENT_DESCRIPTION_FILE_TEMPLATE.format(agent=agent_name)

        if description_file.is_file():
            field_list.extend(_agent_description_of(agent_name, description_file).versions_field_list)

    return field_list


# --------------------------------------------------------------------------------
# Loading an agent description
# --------------------------------------------------------------------------------
# The source runs from its text, not through the import cache, so no run leaves a
# __pycache__ under the prefix, whatever the caller's bytecode setting.
# --------------------------------------------------------------------------------

def _agent_description_of(agent_name: str, description_file: Path) -> AgentDescription:
    spec = importlib.util.spec_from_file_location(f"_sbx_install_agent_{agent_name}", description_file)

    if spec is None:
        raise SbxError(f"cannot load the agent description {description_file}")

    module = importlib.util.module_from_spec(spec)

    try:
        code = compile(description_file.read_bytes(), str(description_file), "exec", dont_inherit=True)
        exec(code, module.__dict__)

        return module.AGENT
    except (ImportError, AttributeError, SyntaxError) as e:
        raise SbxError(f"cannot load the agent description {description_file}: {e}") from None
