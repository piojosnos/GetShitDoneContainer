# --------------------------------------------------------------------------------
# The directories and commands the image ships
# --------------------------------------------------------------------------------
# The roots of the base image, shared by the checks that walk them. Each agent
# keeps the roots it adds in its own library. The image puts this file in
# /usr/local/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

from pathlib import Path

from paths import PREFIX_DIR

COMMAND_DIR = Path("/usr/local/bin")
COMMAND_PREFIX = "sbx-"
LAUNCHER_FILE_LIST = [
    Path("/usr/local/lib/sbx-selfcheck/sbx-selfcheck"),
    Path("/usr/local/lib/sbx-init/sbx-init"),
    Path("/usr/local/lib/sbx-install/sbx-install"),
]
BASE_DIR_LIST = [
    Path("/usr/local/lib/sbx-core"),
    Path("/usr/local/lib/sbx-agents"),
    Path("/usr/local/lib/sbx-install"),
    Path("/usr/local/lib/sbx-init"),
    Path("/usr/local/lib/sbx-selfcheck"),
    Path("/etc/sbx"),
    PREFIX_DIR,
]


# --------------------------------------------------------------------------------
# The roots of the base image
# --------------------------------------------------------------------------------
# The sbx commands are roots of their own because /usr/local/bin also holds the
# tools of the toolchains.
# --------------------------------------------------------------------------------

def sbx_command_list(command_dir: Path = COMMAND_DIR) -> list[Path]:
    return sorted(command_dir.glob(COMMAND_PREFIX + "*"))


# --------------------------------------------------------------------------------

def base_root_list(command_dir: Path = COMMAND_DIR) -> list[Path]:
    return BASE_DIR_LIST + sbx_command_list(command_dir)
