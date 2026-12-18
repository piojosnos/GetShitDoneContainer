# --------------------------------------------------------------------------------
# Tests of the layout: the three roots and every path and variable derived from them
# --------------------------------------------------------------------------------
# Each test builds its roots from tmp_path; nothing reads the real environment.
# --------------------------------------------------------------------------------

import pytest

from sbx_core.layout import (
    ENV_FILE_MISSING_FIX_TEXT,
    LAYOUT_FIX_TEXT,
    LayoutError,
    layout_from_environment,
    layout_value_by_name_map,
    require_env_file,
)

_BASE_NAME_LIST = [
    "SBX_ENV_LOADED",
    "SBX_PREFIX",
    "SBX_STATE_DIR",
    "SBX_BEST_PRACTICES_DIR",
    "JAVA_HOME",
    "HISTFILE",
    "GH_CONFIG_DIR",
    "GIT_CONFIG_GLOBAL",
    "NPM_CONFIG_CACHE",
    "NPM_CONFIG_GLOBALCONFIG",
    "UV_CACHE_DIR",
    "CLAUDE_CONFIG_DIR",
    "CURSOR_CONFIG_DIR",
    "SBX_AGENT_BIN_DIR",
    "SBX_INIT_MARKER",
    "UV_LINK_MODE",
    "DISABLE_UPDATES",
]


# --------------------------------------------------------------------------------

def test_every_path_derives_from_the_three_roots_and_home(tmp_path):
    layout1 = layout_from_environment(roots_environment(tmp_path))

    assert layout1.bin_dir == tmp_path / "prefix1" / "bin"
    assert layout1.java_home_dir == tmp_path / "prefix1" / "tools" / "jdk"
    assert layout1.agent_bin_dir == tmp_path / "prefix1" / "agents" / "bin"
    assert layout1.env_file == tmp_path / "prefix1" / "etc" / "sbx-env.sh"
    assert layout1.etc_dir == tmp_path / "prefix1" / "etc"
    assert layout1.lib_dir == tmp_path / "prefix1" / "lib"
    assert layout1.core_package_dir == tmp_path / "prefix1" / "lib" / "sbx-core" / "sbx_core"
    assert layout1.install_lib_dir == tmp_path / "prefix1" / "lib" / "sbx-install"
    assert layout1.install_package_dir == tmp_path / "prefix1" / "lib" / "sbx-install" / "sbx_install"
    assert layout1.init_lib_dir == tmp_path / "prefix1" / "lib" / "sbx-init"
    assert layout1.init_steps_dir == tmp_path / "prefix1" / "lib" / "sbx-init" / "steps"
    assert layout1.selfcheck_lib_dir == tmp_path / "prefix1" / "lib" / "sbx-selfcheck"
    assert layout1.selfcheck_checks_dir == tmp_path / "prefix1" / "lib" / "sbx-selfcheck" / "checks"
    assert layout1.agents_lib_dir == tmp_path / "prefix1" / "lib" / "sbx-agents"
    assert layout1.versions_file == tmp_path / "prefix1" / "etc" / "versions.env"
    assert layout1.tool_versions_file == tmp_path / "prefix1" / "etc" / "tool-versions"
    assert layout1.agent_steps_dir == tmp_path / "prefix1" / "etc" / "init.d"
    assert layout1.agent_checks_dir == tmp_path / "prefix1" / "etc" / "selfcheck.d"
    assert layout1.npmrc_file == tmp_path / "prefix1" / "etc" / "npmrc"
    assert layout1.extra_ca_file == tmp_path / "prefix1" / "etc" / "extra-ca.pem"
    assert layout1.extra_ca_fingerprints_file == tmp_path / "prefix1" / "etc" / "extra-ca-fingerprints"
    assert layout1.history_file == tmp_path / "state1" / "shell" / "bash_history"
    assert layout1.agent_config_dir("claude") == tmp_path / "state1" / "claude"
    assert layout1.init_marker_file == tmp_path / "home1" / ".sbx-init-done"
    assert layout1.init_lock_file == tmp_path / "home1" / ".sbx-init.lock"


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["SBX_PREFIX", "SBX_STATE_DIR", "SBX_BEST_PRACTICES_DIR", "HOME"])
def test_a_missing_root_raises_and_names_the_variable_and_the_fix(name, tmp_path):
    environment_map = roots_environment(tmp_path)
    del environment_map[name]

    with pytest.raises(LayoutError) as error1:
        layout_from_environment(environment_map)

    assert str(error1.value) == f"{name} is not set; {LAYOUT_FIX_TEXT}"


# --------------------------------------------------------------------------------

def test_a_relative_root_raises(tmp_path):
    environment_map = roots_environment(tmp_path)
    environment_map["SBX_PREFIX"] = "prefix1"

    with pytest.raises(LayoutError) as error1:
        layout_from_environment(environment_map)

    assert str(error1.value) == f"SBX_PREFIX is 'prefix1', not an absolute path; {LAYOUT_FIX_TEXT}"


# --------------------------------------------------------------------------------

def test_the_value_map_lists_the_names_in_order_and_adds_the_optional_groups_last(tmp_path):
    layout1 = layout_from_environment(roots_environment(tmp_path))

    base_map = layout_value_by_name_map(layout1, False, False)
    full_map = layout_value_by_name_map(layout1, True, True)

    assert list(base_map) == _BASE_NAME_LIST
    assert list(full_map) == _BASE_NAME_LIST + ["NODE_EXTRA_CA_CERTS", "LANG", "PROMPT_COMMAND"]
    assert base_map["SBX_INIT_MARKER"] == str(tmp_path / "home1" / ".sbx-init-done")
    assert base_map["NPM_CONFIG_GLOBALCONFIG"] == str(tmp_path / "prefix1" / "etc" / "npmrc")


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "file_exists,loaded_text,problem_suffix,fix_kind",
    [
        (False, "1", "is missing", "missing"),
        (True, "", "is not loaded in this shell", "loaded"),
        (True, "0", "is not loaded in this shell", "loaded"),
        (True, "1", None, None),
    ],
    ids=["missing", "not-loaded", "loaded-other", "loaded"],
)
def test_require_env_file_refuses_a_missing_or_unloaded_file_and_passes_a_loaded_one(
    tmp_path, file_exists, loaded_text, problem_suffix, fix_kind
):
    environment_map = roots_environment(tmp_path)
    layout1 = layout_from_environment(environment_map)

    if file_exists:
        layout1.env_file.parent.mkdir(parents=True)
        layout1.env_file.write_text("")

    if loaded_text:
        environment_map["SBX_ENV_LOADED"] = loaded_text

    if problem_suffix is None:
        require_env_file(layout1, environment_map)

        return

    with pytest.raises(LayoutError) as error1:
        require_env_file(layout1, environment_map)

    expected_fix = ENV_FILE_MISSING_FIX_TEXT

    if fix_kind == "loaded":
        expected_fix = f"open a new shell, or run: . {layout1.env_file}"

    assert error1.value.problem_text == f"{layout1.env_file} {problem_suffix}"
    assert error1.value.fix_text == expected_fix


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def roots_environment(tmp_path) -> dict[str, str]:
    return {
        "SBX_PREFIX": str(tmp_path / "prefix1"),
        "SBX_STATE_DIR": str(tmp_path / "state1"),
        "SBX_BEST_PRACTICES_DIR": str(tmp_path / "practices1"),
        "HOME": str(tmp_path / "home1"),
    }
