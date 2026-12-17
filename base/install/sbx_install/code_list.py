# --------------------------------------------------------------------------------
# Our own files sbx-install places, as data
# --------------------------------------------------------------------------------
# One list for the image and a user install. Each target is a Layout property, so no
# path is written here. The image puts this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

from dataclasses import dataclass


# --------------------------------------------------------------------------------
# One group of files
# --------------------------------------------------------------------------------
# The pattern is a glob in the checkout, the target a Layout property. in_agent_dir
# adds the agent name to the target; a launcher is also linked into the bin directory.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class CodeEntry:
    source_pattern: str
    target_name: str
    mode: int
    in_agent_dir: bool = False
    launcher: bool = False


# --------------------------------------------------------------------------------
# The shared part
# --------------------------------------------------------------------------------

SHARED_CODE_ENTRY_LIST = [
    CodeEntry("sbx_core/*.py", "core_package_dir", 0o644),
    CodeEntry("base/install/sbx-install", "install_lib_dir", 0o755, launcher=True),
    CodeEntry("base/install/sbx_install/*.py", "install_package_dir", 0o644),
    CodeEntry("base/install/sbx_install/*.json", "install_package_dir", 0o644),
    CodeEntry("base/init/sbx-init", "init_lib_dir", 0o755, launcher=True),
    CodeEntry("base/init/*.py", "init_lib_dir", 0o644),
    CodeEntry("base/init/steps/*.py", "init_steps_dir", 0o644),
    CodeEntry("base/selfcheck/sbx-selfcheck", "selfcheck_lib_dir", 0o755, launcher=True),
    CodeEntry("base/selfcheck/*.py", "selfcheck_lib_dir", 0o644),
    CodeEntry("base/selfcheck/checks/*.py", "selfcheck_checks_dir", 0o644),
    CodeEntry("base/bin/*", "bin_dir", 0o755),
]

SHARED_EMPTY_DIR_NAME_LIST = ["agent_steps_dir", "agent_checks_dir", "agents_lib_dir", "agent_bin_dir"]


# --------------------------------------------------------------------------------
# The part of one agent
# --------------------------------------------------------------------------------

# {agent} in a source pattern is replaced by the agent name.
AGENT_CODE_ENTRY_LIST = [
    CodeEntry("{agent}/selfcheck/lib/*.py", "agents_lib_dir", 0o644),
    CodeEntry("{agent}/init/*.py", "agent_steps_dir", 0o644, in_agent_dir=True),
    CodeEntry("{agent}/selfcheck/*.py", "agent_checks_dir", 0o644, in_agent_dir=True),
    CodeEntry("{agent}/bin/*", "bin_dir", 0o755),
]
