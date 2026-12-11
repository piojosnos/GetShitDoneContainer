# --------------------------------------------------------------------------------
# Tests of the sbx-init launcher
# --------------------------------------------------------------------------------
# The launcher runs from a copy of the image layout in a temp directory, with a
# real sbx-env.sh for temp roots that a bash loads before the launcher starts.
# Nothing here touches /home/sandbox or /etc/sbx. One test interrupts a real run
# while a stand-in installer sleeps.
# --------------------------------------------------------------------------------

import fcntl
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from init_helpers import REPO_DIR, process_is_gone, write_layout, write_stand_in
from sbx_core.layout import STATE_DIR_NAME_LIST, Layout

AGENT_STEP_TEXT = """from sbx_core.check_result import Check, passed


def step_step1():
    return passed("detail_step1")


STEP_LIST = [Check("step1", step_step1)]
"""
SLEEPING_STEP_TEMPLATE = """from pathlib import Path

from gsd_sync import gsd_sync_result
from sbx_core.check_result import Check


def step_sync1():
    return gsd_sync_result(Path({config_dir!r}), "--claude", {installer_name!r}, log_dir=Path({log_dir!r}))


STEP_LIST = [Check("sync1", step_sync1)]
"""
SLEEPING_INSTALLER_BODY = """sleep 60 &
echo $! > "$STAND_IN_GRANDCHILD_FILE"
echo $$ > "$STAND_IN_PID_FILE"
wait
"""
INTERRUPTED_LINE = "sbx-init: interrupted; run sbx-init again"
IMAGE_ETC_LINE = "\n_IMAGE_ETC_DIR = Path({etc_dir!r})\n"
LOAD_AND_RUN_SCRIPT = '. "$1" && shift && exec /usr/bin/python3 -I "$@"'


# --------------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------------

@pytest.fixture
def layout1(tmp_path) -> dict:
    init_dir = tmp_path / "lib1" / "sbx-init"
    core_dir = tmp_path / "lib1" / "sbx-core" / "sbx_core"
    (init_dir / "steps").mkdir(parents=True)
    core_dir.mkdir(parents=True)
    (tmp_path / "lib1" / "sbx-agents").mkdir()

    shutil.copy(REPO_DIR / "base" / "init" / "sbx-init", init_dir / "sbx-init")

    for module_path in (REPO_DIR / "base" / "init").glob("*.py"):
        shutil.copy(module_path, init_dir / module_path.name)

    for step_path in (REPO_DIR / "base" / "init" / "steps").glob("*.py"):
        shutil.copy(step_path, init_dir / "steps" / step_path.name)

    for module_path in (REPO_DIR / "sbx_core").glob("*.py"):
        shutil.copy(module_path, core_dir / module_path.name)

    etc_dir = tmp_path / "etc1"
    agent_dir = etc_dir / "init.d" / "agent1"
    agent_dir.mkdir(parents=True)
    (agent_dir / "020_step1.py").write_text(AGENT_STEP_TEXT)

    # The image keeps its agent steps in /etc/sbx, which a test cannot write; the staged
    # copy of the layout points that one directory into tmp_path.
    with open(core_dir / "layout.py", "a") as layout_file:
        layout_file.write(IMAGE_ETC_LINE.format(etc_dir=str(etc_dir)))

    layout = write_layout(tmp_path)

    return {
        "launcher": init_dir / "sbx-init",
        "agents": tmp_path / "lib1" / "sbx-agents",
        "layout": layout,
        "agent_steps": etc_dir / "init.d",
        "home": layout.home_dir,
        "marker": layout.init_marker_file,
        "lock": layout.init_lock_file,
        "state": layout.state_dir,
    }


# --------------------------------------------------------------------------------

def roots_environment(layout: Layout, extra_map: dict[str, str] | None = None) -> dict[str, str]:
    environment = {"PATH": "/usr/bin:/bin", "HOME": str(layout.home_dir)}
    environment.update(extra_map or {})

    return environment


# --------------------------------------------------------------------------------

def load_and_run_command(layout: dict, argument_list: list[str]) -> list[str]:
    return ["/bin/bash", "-c", LOAD_AND_RUN_SCRIPT, "bash", str(layout["layout"].env_file), str(layout["launcher"])] + argument_list


# --------------------------------------------------------------------------------

def run_launcher(layout: dict, argument_list: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        load_and_run_command(layout, argument_list),
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env=roots_environment(layout["layout"]),
    )


# --------------------------------------------------------------------------------
# Usage error and the end-to-end run
# --------------------------------------------------------------------------------

def test_an_argument_exits_two_with_the_usage_line_and_touches_no_file(layout1):
    completed = run_launcher(layout1, ["extra"])

    assert completed.returncode == 2
    assert completed.stdout == ""
    assert completed.stderr == "Usage: sbx-init (no arguments)\n"
    assert not layout1["marker"].exists()
    assert not layout1["lock"].exists()
    assert not layout1["state"].exists()


# --------------------------------------------------------------------------------

def test_one_run_makes_the_state_dirs_runs_the_agent_step_gives_state_back_and_writes_the_marker(layout1):
    completed = run_launcher(layout1, [])

    state1 = layout1["state"]
    assert completed.stderr == ""
    assert completed.stdout.splitlines() == [
        f"OK: state-dirs: shell, gh, git, cache/npm, cache/uv, m2 exist under {state1}",
        "OK: step1: detail_step1",
        "OK: state-owner: 0 paths given back to sandbox",
        "sbx-init: 3 steps passed; run sbx-selfcheck to check the sandbox",
    ]
    assert completed.returncode == 0
    assert layout1["marker"] == layout1["home"] / ".sbx-init-done"
    assert layout1["marker"].is_file()
    assert layout1["lock"] == layout1["home"] / ".sbx-init.lock"
    assert layout1["lock"].is_file()

    for name in STATE_DIR_NAME_LIST:
        assert (state1 / name).is_dir()


# --------------------------------------------------------------------------------

def test_a_real_agent_step_runs_from_the_staged_layout_and_reads_the_clone_path_from_it(layout1):
    shutil.rmtree(layout1["agent_steps"] / "agent1")
    (layout1["agent_steps"] / "claude").mkdir()
    shutil.copy(REPO_DIR / "claude" / "selfcheck" / "lib" / "claude_shared.py", layout1["agents"] / "claude_shared.py")
    shutil.copy(
        REPO_DIR / "claude" / "init" / "900_best_practices_links.py",
        layout1["agent_steps"] / "claude" / "900_best_practices_links.py",
    )

    completed = run_launcher(layout1, [])

    clone1 = layout1["layout"].best_practices_dir
    stdout_line_list = completed.stdout.splitlines()
    assert completed.stderr == ""
    assert completed.returncode == 1
    assert stdout_line_list[0].startswith("OK: state-dirs: ")
    assert stdout_line_list[1].startswith("OK: state-owner: ")
    assert stdout_line_list[2] == f"FAIL: claude-best-practices-links: no best-practices clone at {clone1}"
    assert stdout_line_list[3].lstrip().startswith("fix:")
    assert stdout_line_list[-1] == "sbx-init: stopped at claude-best-practices-links"
    assert not layout1["marker"].exists()


# --------------------------------------------------------------------------------
# Refusals
# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "case_name,problem_suffix",
    [
        ("unset-root", "SBX_PREFIX is not set"),
        ("no-env-file", "/etc/sbx-env.sh is missing"),
        ("not-loaded", "/etc/sbx-env.sh is not loaded in this shell"),
    ],
    ids=["unset-root", "no-env-file", "not-loaded"],
)
def test_the_launcher_refuses_without_the_layout(layout1, case_name, problem_suffix):
    layout = layout1["layout"]
    environment = roots_environment(layout)

    if case_name != "unset-root":
        environment["SBX_PREFIX"] = str(layout.prefix_dir)
        environment["SBX_STATE_DIR"] = str(layout.state_dir)
        environment["SBX_BEST_PRACTICES_DIR"] = str(layout.best_practices_dir)

    if case_name == "no-env-file":
        environment["SBX_ENV_LOADED"] = "1"
        layout.env_file.unlink()

    completed = subprocess.run(
        [sys.executable, "-I", str(layout1["launcher"])],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=60,
        env=environment,
    )

    stdout_line_list = completed.stdout.splitlines()
    assert completed.returncode == 1
    assert completed.stderr == ""
    assert stdout_line_list[0].startswith("FAIL: layout: ")
    assert problem_suffix in stdout_line_list[0]
    assert stdout_line_list[1].lstrip().startswith("fix:")
    assert stdout_line_list[-1] == "sbx-init: stopped at layout"
    assert not layout1["lock"].exists()
    assert not layout1["marker"].exists()
    assert not layout1["state"].exists()


# --------------------------------------------------------------------------------
# Interruption
# --------------------------------------------------------------------------------

def wait_for_text_file(text_file: Path, deadline_seconds: float) -> str:
    deadline = time.monotonic() + deadline_seconds

    while time.monotonic() < deadline:
        if text_file.is_file() and text_file.read_text().strip():
            return text_file.read_text().strip()

        time.sleep(0.05)

    raise AssertionError(f"{text_file} was not written within {deadline_seconds} s")


# --------------------------------------------------------------------------------

def kill_group_quietly(group_id: int) -> None:
    try:
        os.killpg(group_id, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


# --------------------------------------------------------------------------------

@pytest.mark.parametrize(
    "signal_number",
    [signal.SIGINT, signal.SIGHUP, signal.SIGTERM],
    ids=["sigint", "sighup", "sigterm"],
)
def test_an_interrupted_run_stops_the_installer_and_its_child_drops_the_log_and_frees_the_lock(
    layout1, tmp_path, signal_number
):
    bin1 = tmp_path / "bin1"
    logs1 = tmp_path / "logs1"
    bin1.mkdir()
    logs1.mkdir()
    write_stand_in(bin1, "installer1", SLEEPING_INSTALLER_BODY)
    (layout1["agent_steps"] / "agent1" / "020_step1.py").write_text(
        SLEEPING_STEP_TEMPLATE.format(
            config_dir=str(tmp_path / "config1"), installer_name="installer1", log_dir=str(logs1)
        )
    )
    pid_file = tmp_path / "pid1.txt"
    grandchild_file = tmp_path / "grandchild1.txt"
    launcher = subprocess.Popen(
        load_and_run_command(layout1, []),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=roots_environment(
            layout1["layout"],
            {
                "PATH": f"{bin1}:/usr/bin:/bin",
                "STAND_IN_PID_FILE": str(pid_file),
                "STAND_IN_GRANDCHILD_FILE": str(grandchild_file),
            },
        ),
    )
    installer_id = 0

    try:
        installer_id = int(wait_for_text_file(pid_file, 10))
        grandchild_id = int(wait_for_text_file(grandchild_file, 10))
        launcher.send_signal(signal_number)
        stdout_text, stderr_text = launcher.communicate(timeout=20)

        assert launcher.returncode == 130
        assert stderr_text.splitlines()[-1] == INTERRUPTED_LINE
        assert "OK: state-dirs:" in stdout_text
        assert "steps passed" not in stdout_text
        assert process_is_gone(installer_id)

        deadline = time.monotonic() + 5

        while not process_is_gone(grandchild_id) and time.monotonic() < deadline:
            time.sleep(0.05)

        assert process_is_gone(grandchild_id)
        assert list(logs1.glob("sbx-init-gsd-*.log")) == []
        assert not layout1["marker"].exists()

        with open(layout1["lock"], "a+") as lock_handle:
            fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    finally:
        if launcher.poll() is None:
            launcher.kill()
            launcher.communicate()

        if installer_id:
            kill_group_quietly(installer_id)
