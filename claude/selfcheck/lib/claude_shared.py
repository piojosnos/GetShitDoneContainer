# --------------------------------------------------------------------------------
# What the Claude checks and steps share: the agent description and its constants
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-agents/, which both launchers put
# on the import path. The runner does not load it as a check.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.agent_description import AgentDescription

AGENT_NAME = "claude"

# image_root_list is the directory the image installs the agent in; the ownership
# check and the protected paths check of this image walk it. The sbx commands sit
# under the base roots.
AGENT = AgentDescription(
    name=AGENT_NAME,
    home_link_name_list=[".claude"],
    login_file_name=".credentials.json",
    login_hint="log in once: run sbx-claude in this sandbox and follow the login",
    environment_name_list=["CLAUDE_CONFIG_DIR", "DISABLE_UPDATES"],
    image_root_list=[Path("/etc/claude-code")],
    versions_field_list=[("claude", "CLAUDE_CODE_VERSION"), ("ccusage", "CCUSAGE_VERSION")],
    gsd_agent_option="--claude",
)
