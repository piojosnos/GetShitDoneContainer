# --------------------------------------------------------------------------------
# Plain helpers the init tests share
# --------------------------------------------------------------------------------
# The repo directory, step files, stand-in executables, a PATH that puts a directory
# first, step file loading, a runner call, a temp layout and a bash environment.
# --------------------------------------------------------------------------------

import io
import os
import subprocess
from pathlib import Path

import init_runner
from sbx_core.layout import Layout, layout_value_by_name_map
from sbx_install.env_file import write_env_file

REPO_DIR = Path(__file__).resolve().parents[3]
PASSING_STEP_TEMPLATE = """from sbx_core.check_result import Check, passed


def step_{step_name}():
{touch_line}    return passed("detail_{step_name}")


STEP_LIST = [Check("{step_name}", step_{step_name})]
"""
FAILING_STEP_TEMPLATE = """from sbx_core.check_result import Check, failed


def step_{step_name}():
{touch_line}    return failed("detail_{step_name}", "hint_{step_name}")


STEP_LIST = [Check("{step_name}", step_{step_name})]
"""


def write_step_file(
    steps_dir: Path,
    file_stem: str,
    step_name: str,
    passes: bool = True,
    touch_file: Path | None = None,
) -> Path:
    steps_dir.mkdir(parents=True, exist_ok=True)
    touch_line = ""

    if touch_file is not None:
        touch_line = f"    open({str(touch_file)!r}, 'w').close()\n"

    template = PASSING_STEP_TEMPLATE

    if not passes:
        template = FAILING_STEP_TEMPLATE

    step_path = steps_dir / f"{file_stem}.py"
    step_path.write_text(template.format(step_name=step_name, touch_line=touch_line))

    return step_path


# --------------------------------------------------------------------------------

def write_stand_in(dir_path: Path, name: str, script_body: str) -> Path:
    stand_in = dir_path / name
    stand_in.write_text("#!/bin/sh\n" + script_body + "\n")
    stand_in.chmod(0o755)

    return stand_in


# --------------------------------------------------------------------------------

def environment_with(dir_path: Path) -> dict[str, str]:
    return {"PATH": f"{dir_path}{os.pathsep}{os.environ['PATH']}"}


# --------------------------------------------------------------------------------

def process_is_gone(process_id: int) -> bool:
    completed = subprocess.run(
        ["ps", "-o", "stat=", "-p", str(process_id)], capture_output=True, text=True, check=False
    )
    state = completed.stdout.strip()

    return state == "" or state.startswith("Z")


# --------------------------------------------------------------------------------

def load_step(path: Path):
    return init_runner.load_step_module(path)


# --------------------------------------------------------------------------------

def run_lines(
    shared_steps_dir: Path,
    agent_steps_dir: Path,
    marker_file: Path,
    lock_file: Path,
) -> tuple[int, list[str]]:
    output = io.StringIO()
    status = init_runner.run_init(shared_steps_dir, agent_steps_dir, marker_file, lock_file, output)

    return status, output.getvalue().splitlines()


# --------------------------------------------------------------------------------

def write_layout(tmp_path: Path) -> Layout:
    layout = Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "best-practices1", tmp_path / "home1")
    layout.home_dir.mkdir()
    write_env_file(layout, {"BEST_PRACTICES_REPO_URL": "url1"}, False)

    return layout


# --------------------------------------------------------------------------------

def bash_environment(layout: Layout, extra_map: dict[str, str]) -> dict[str, str]:
    environment = dict(os.environ)
    environment.update(layout_value_by_name_map(layout, False, False))
    environment["HOME"] = str(layout.home_dir)
    environment["BASH_ENV"] = str(layout.env_file)
    environment.update(extra_map)

    return environment
