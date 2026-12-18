# --------------------------------------------------------------------------------
# The layout: the three roots and every path and variable derived from them
# --------------------------------------------------------------------------------
# The image sets the roots as ENV; a user install gets them from the sbx-env.sh the
# installer writes. No root has a default here. The host imports this file from the
# tools clone; the image puts it in $SBX_PREFIX/lib/sbx-core/sbx_core/.
# --------------------------------------------------------------------------------

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from sbx_core.cli import SbxError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

LAYOUT_FIX_TEXT = "open a new shell; if it stays, rebuild the image or run sbx-install again"
ENV_FILE_MISSING_FIX_TEXT = "run sbx-install again; in a sandbox, rebuild the image with sbx-upgrade on the host"

ROOT_NAME_LIST = ["SBX_PREFIX", "SBX_STATE_DIR", "SBX_BEST_PRACTICES_DIR"]
ENV_LOADED_NAME = "SBX_ENV_LOADED"
STATE_DIR_NAME_LIST = ["shell", "gh", "git", "cache/npm", "cache/uv", "m2"]
AGENT_CONFIG_NAME_BY_AGENT_MAP = {"claude": "CLAUDE_CONFIG_DIR", "cursor": "CURSOR_CONFIG_DIR"}
PIN_NAME_LIST = ["BEST_PRACTICES_REPO_URL"]
HOME_RELATIVE_VALUE_BY_NAME_MAP = {"SBX_INIT_MARKER": ".sbx-init-done"}

# Maven has no variable for its repository, so its home directory links into the
# state directory. Each key is a name under HOME, each value a name under the state dir.
SHARED_HOME_LINK_BY_NAME_MAP = {".m2": "m2"}

# TODO(10.1.5): move the npm globals into the prefix and drop NPM_CONFIG_PREFIX
TOOL_SETTING_BY_NAME_MAP = {
    "UV_LINK_MODE": "copy",
    "DISABLE_UPDATES": "1",
    "NPM_CONFIG_PREFIX": "/usr/local",
}

SHELL_SETTING_BY_NAME_MAP = {
    "LANG": "C.UTF-8",
    "PROMPT_COMMAND": "history -a",
}


# --------------------------------------------------------------------------------
# The error
# --------------------------------------------------------------------------------

class LayoutError(SbxError):
    def __init__(self, problem_text: str, fix_text: str) -> None:
        super().__init__(f"{problem_text}; {fix_text}")
        self.problem_text = problem_text
        self.fix_text = fix_text


# --------------------------------------------------------------------------------
# The layout
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class Layout:
    prefix_dir: Path
    state_dir: Path
    best_practices_dir: Path
    home_dir: Path

    # --------------------------------------------------------------------------------

    @property
    def bin_dir(self) -> Path:
        return self.prefix_dir / "bin"

    # --------------------------------------------------------------------------------

    @property
    def tools_dir(self) -> Path:
        return self.prefix_dir / "tools"

    # --------------------------------------------------------------------------------

    @property
    def java_home_dir(self) -> Path:
        return self.tools_dir / "jdk"

    # --------------------------------------------------------------------------------

    @property
    def agent_bin_dir(self) -> Path:
        return self.prefix_dir / "agents" / "bin"

    # --------------------------------------------------------------------------------

    @property
    def env_file(self) -> Path:
        return self.etc_dir / "sbx-env.sh"

    # --------------------------------------------------------------------------------

    @property
    def etc_dir(self) -> Path:
        return self.prefix_dir / "etc"

    # --------------------------------------------------------------------------------

    @property
    def lib_dir(self) -> Path:
        return self.prefix_dir / "lib"

    # --------------------------------------------------------------------------------

    @property
    def core_package_dir(self) -> Path:
        return self.lib_dir / "sbx-core" / "sbx_core"

    # --------------------------------------------------------------------------------

    @property
    def install_lib_dir(self) -> Path:
        return self.lib_dir / "sbx-install"

    # --------------------------------------------------------------------------------

    @property
    def install_package_dir(self) -> Path:
        return self.install_lib_dir / "sbx_install"

    # --------------------------------------------------------------------------------

    @property
    def init_lib_dir(self) -> Path:
        return self.lib_dir / "sbx-init"

    # --------------------------------------------------------------------------------

    @property
    def init_steps_dir(self) -> Path:
        return self.init_lib_dir / "steps"

    # --------------------------------------------------------------------------------

    @property
    def selfcheck_lib_dir(self) -> Path:
        return self.lib_dir / "sbx-selfcheck"

    # --------------------------------------------------------------------------------

    @property
    def selfcheck_checks_dir(self) -> Path:
        return self.selfcheck_lib_dir / "checks"

    # --------------------------------------------------------------------------------

    @property
    def agents_lib_dir(self) -> Path:
        return self.lib_dir / "sbx-agents"

    # --------------------------------------------------------------------------------

    @property
    def versions_file(self) -> Path:
        return self.etc_dir / "versions.env"

    # --------------------------------------------------------------------------------

    @property
    def tool_versions_file(self) -> Path:
        return self.etc_dir / "tool-versions"

    # --------------------------------------------------------------------------------

    @property
    def agent_steps_dir(self) -> Path:
        return self.etc_dir / "init.d"

    # --------------------------------------------------------------------------------

    @property
    def agent_checks_dir(self) -> Path:
        return self.etc_dir / "selfcheck.d"

    # --------------------------------------------------------------------------------

    @property
    def npmrc_file(self) -> Path:
        return self.etc_dir / "npmrc"

    # --------------------------------------------------------------------------------

    @property
    def extra_ca_file(self) -> Path:
        return self.etc_dir / "extra-ca.pem"

    # --------------------------------------------------------------------------------

    @property
    def extra_ca_fingerprints_file(self) -> Path:
        return self.etc_dir / "extra-ca-fingerprints"

    # --------------------------------------------------------------------------------

    @property
    def init_marker_file(self) -> Path:
        return self.home_dir / HOME_RELATIVE_VALUE_BY_NAME_MAP["SBX_INIT_MARKER"]

    # --------------------------------------------------------------------------------

    @property
    def init_lock_file(self) -> Path:
        return self.home_dir / ".sbx-init.lock"

    # --------------------------------------------------------------------------------

    @property
    def history_file(self) -> Path:
        return self.state_dir / "shell" / "bash_history"

    # --------------------------------------------------------------------------------

    @property
    def gh_config_dir(self) -> Path:
        return self.state_dir / "gh"

    # --------------------------------------------------------------------------------

    @property
    def git_config_file(self) -> Path:
        return self.state_dir / "git" / "config"

    # --------------------------------------------------------------------------------

    @property
    def npm_cache_dir(self) -> Path:
        return self.state_dir / "cache" / "npm"

    # --------------------------------------------------------------------------------

    @property
    def uv_cache_dir(self) -> Path:
        return self.state_dir / "cache" / "uv"

    # --------------------------------------------------------------------------------

    def agent_config_dir(self, agent_name: str) -> Path:
        return self.state_dir / agent_name


# --------------------------------------------------------------------------------
# Building the layout
# --------------------------------------------------------------------------------
# A root that is unset, empty or relative is a refusal that names it: a wrong root
# would send files to the wrong place.
# --------------------------------------------------------------------------------

def environment_path(environment_map: Mapping[str, str], name: str) -> Path:
    value = environment_map.get(name, "")

    if not value:
        raise LayoutError(f"{name} is not set", LAYOUT_FIX_TEXT)

    path = Path(value)

    if not path.is_absolute():
        raise LayoutError(f"{name} is {value!r}, not an absolute path", LAYOUT_FIX_TEXT)

    return path


# --------------------------------------------------------------------------------

def layout_from_environment(environment_map: Mapping[str, str] = os.environ) -> Layout:
    prefix_dir = environment_path(environment_map, ROOT_NAME_LIST[0])
    state_dir = environment_path(environment_map, ROOT_NAME_LIST[1])
    best_practices_dir = environment_path(environment_map, ROOT_NAME_LIST[2])
    home_dir = environment_path(environment_map, "HOME")

    return Layout(prefix_dir, state_dir, best_practices_dir, home_dir)


# --------------------------------------------------------------------------------
# The env file
# --------------------------------------------------------------------------------
# A program that needs the layout refuses unless sbx-env.sh exists and this shell
# loaded it, so a tool never runs with half the variables.
# --------------------------------------------------------------------------------

def require_env_file(layout: Layout, environment_map: Mapping[str, str]) -> None:
    if not layout.env_file.is_file():
        raise LayoutError(f"{layout.env_file} is missing", ENV_FILE_MISSING_FIX_TEXT)

    if environment_map.get(ENV_LOADED_NAME) != "1":
        raise LayoutError(
            f"{layout.env_file} is not loaded in this shell",
            f"open a new shell, or run: . {layout.env_file}",
        )


# --------------------------------------------------------------------------------
# The variables of the layout
# --------------------------------------------------------------------------------
# The names sbx-env.sh exports, in file order. The pins and PATH are not in it: the
# installer adds them.
# --------------------------------------------------------------------------------

def layout_value_by_name_map(
    layout: Layout,
    include_shell_settings: bool,
    include_extra_ca: bool,
) -> dict[str, str]:
    value_by_name_map = {
        ENV_LOADED_NAME: "1",
        ROOT_NAME_LIST[0]: str(layout.prefix_dir),
        ROOT_NAME_LIST[1]: str(layout.state_dir),
        ROOT_NAME_LIST[2]: str(layout.best_practices_dir),
        "JAVA_HOME": str(layout.java_home_dir),
        "HISTFILE": str(layout.history_file),
        "GH_CONFIG_DIR": str(layout.gh_config_dir),
        "GIT_CONFIG_GLOBAL": str(layout.git_config_file),
        "NPM_CONFIG_CACHE": str(layout.npm_cache_dir),
        "UV_CACHE_DIR": str(layout.uv_cache_dir),
    }

    for agent_name, config_name in AGENT_CONFIG_NAME_BY_AGENT_MAP.items():
        value_by_name_map[config_name] = str(layout.agent_config_dir(agent_name))

    value_by_name_map["SBX_AGENT_BIN_DIR"] = str(layout.agent_bin_dir)
    value_by_name_map["SBX_INIT_MARKER"] = str(layout.init_marker_file)

    for name, value in TOOL_SETTING_BY_NAME_MAP.items():
        value_by_name_map[name] = value

    if include_extra_ca:
        value_by_name_map["NODE_EXTRA_CA_CERTS"] = str(layout.extra_ca_file)

    if include_shell_settings:
        for name, value in SHELL_SETTING_BY_NAME_MAP.items():
            value_by_name_map[name] = value

    return value_by_name_map
