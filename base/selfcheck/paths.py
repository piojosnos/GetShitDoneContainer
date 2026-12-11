# --------------------------------------------------------------------------------
# The paths of the sandbox
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

from pathlib import Path

HOME_DIR = Path("/home/sandbox")
WORKSPACE_DIR = HOME_DIR / "workspace"
STATE_DIR = WORKSPACE_DIR / "state"
BEST_PRACTICES_DIR = WORKSPACE_DIR / "best-practices"
VERSIONS_FILE = Path("/etc/sbx/versions.env")
TOOL_VERSIONS_FILE = Path("/etc/sbx/tool-versions")
INIT_MARKER_FILE = HOME_DIR / ".sbx-init-done"
PREFIX_DIR = Path("/opt/sbx")
TOOLS_DIR = PREFIX_DIR / "tools"
AGENT_BIN_DIR = PREFIX_DIR / "agents" / "bin"

