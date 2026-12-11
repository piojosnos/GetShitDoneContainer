# --------------------------------------------------------------------------------
# What the Cursor checks and steps share: the agent description and its constants
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-agents/, which both launchers put
# on the import path. The runner does not load it as a check.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.agent_description import AgentDescription
from sbx_core.layout import Layout

AGENT_NAME = "cursor"

# image_root_list is the directory the image installs the agent in; the ownership
# check and the protected paths check of this image walk it. The sbx commands sit
# under the base roots.
AGENT = AgentDescription(
    name=AGENT_NAME,
    home_link_name_list=[".cursor", ".config/cursor"],
    login_file_name="auth.json",
    login_hint="log in once: run cursor-agent login in this sandbox and open the link on the host",
    environment_name_list=["CURSOR_CONFIG_DIR"],
    image_root_list=[Path("/usr/local/lib/cursor-agent")],
    versions_field_list=[("cursor-agent", "CURSOR_AGENT_VERSION")],
    gsd_agent_option="--cursor",
)


# --------------------------------------------------------------------------------

def cli_config_file(layout: Layout) -> Path:
    return AGENT.config_dir(layout) / "cli-config.json"
