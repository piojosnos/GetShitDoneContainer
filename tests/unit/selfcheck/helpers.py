# --------------------------------------------------------------------------------
# Plain helpers the selfcheck tests share
# --------------------------------------------------------------------------------
# A pins file, a stand-in executable, a PATH that puts a directory first, a
# mountinfo file, a git environment, check file loading, an agent checks file and
# a runner call.
# --------------------------------------------------------------------------------

import io
import os
import subprocess
import sys
from pathlib import Path

import runner
from sbx_core.check_result import Check
from sbx_core.layout import Layout, layout_value_by_name_map

REPO_DIR = Path(__file__).resolve().parents[3]
SHARED_CHECKS_DIR = REPO_DIR / "base" / "selfcheck" / "checks"
ROOT_MOUNT_LINE = "1 0 8:1 / / rw - ext4 /dev/sda1 rw"
MOUNT_LINE_TEMPLATE = "{number} 1 8:2 / {mount_point} rw,noatime - ext4 /dev/sda2 rw"
TEMURIN_VERSION1 = "21.0.12_8"
ENTRY_CODE = """import sys
from pathlib import Path

import runner

result = runner.load_check_module(Path(sys.argv[1])).CHECK_LIST[0].function()
print(result.detail, result.hint)
"""
AGENT_FILE_TEMPLATE = """from sbx_core.check_result import Check, passed


def check_{name}():
    return passed("detail_{name}")


CHECK_LIST = [Check("{name}", check_{name})]
"""


def write_stand_in(dir_path: Path, name: str, script_body: str) -> Path:
    stand_in = dir_path / name
    stand_in.write_text("#!/bin/sh\n" + script_body + "\n")
    stand_in.chmod(0o755)

    return stand_in


# --------------------------------------------------------------------------------

def environment_with(dir_path: Path) -> dict[str, str]:
    return {"PATH": f"{dir_path}{os.pathsep}{os.environ['PATH']}"}


# --------------------------------------------------------------------------------

def load_shared_check(name: str):
    return runner.load_check_module(SHARED_CHECKS_DIR / f"{name}.py")


# --------------------------------------------------------------------------------

def agent_checks_dir(agent_name: str) -> Path:
    return REPO_DIR / agent_name / "selfcheck"


# --------------------------------------------------------------------------------

def agent_lib_dir(agent_name: str) -> Path:
    return REPO_DIR / agent_name / "selfcheck" / "lib"


# --------------------------------------------------------------------------------

def load_agent_check(agent_name: str, name: str):
    return runner.load_check_module(agent_checks_dir(agent_name) / f"{name}.py")


# --------------------------------------------------------------------------------

def write_mountinfo(mountinfo_file: Path, mount_point_list: list[str]) -> None:
    line_list = [ROOT_MOUNT_LINE]

    for index, mount_point in enumerate(mount_point_list):
        line_list.append(MOUNT_LINE_TEMPLATE.format(number=index + 2, mount_point=mount_point))

    mountinfo_file.write_text("\n".join(line_list) + "\n")


# --------------------------------------------------------------------------------

def write_file(path: Path, text: str = "text1") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


# --------------------------------------------------------------------------------

def git_environment(system_file: Path, global_file: Path) -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(global_file.parent),
        "GIT_CONFIG_SYSTEM": str(system_file),
        "GIT_CONFIG_GLOBAL": str(global_file),
        "GIT_CONFIG_NOSYSTEM": "1",
    }


# --------------------------------------------------------------------------------

def write_versions(versions_file: Path, extra_line_list: list[str] | None = None) -> Path:
    line_list = [
        "GH_VERSION=2.102.0",
        "NODE_VERSION=24.21.0",
        "MAVEN_VERSION=3.9.11",
        "GSD_CORE_VERSION=1.15.0",
        f"TEMURIN_VERSION={TEMURIN_VERSION1}",
        "UV_VERSION=0.12.21",
        "SHELLCHECK_VERSION=0.11.0",
        "HADOLINT_VERSION=2.15.1",
        "BEST_PRACTICES_REPO_URL=https://example.test/repo1.git",
    ]

    if extra_line_list:
        line_list.extend(extra_line_list)

    versions_file.write_text("\n".join(line_list) + "\n")

    return versions_file


# --------------------------------------------------------------------------------

def run_lines(check_list: list[Check], agent_checks_dir: Path) -> tuple[int, list[str]]:
    output = io.StringIO()
    status = runner.report_checks(check_list + runner.collect_agent_checks(agent_checks_dir), output)

    return status, output.getvalue().splitlines()


# --------------------------------------------------------------------------------

def write_agent_file(checks_dir: Path, name: str) -> None:
    checks_dir.mkdir(parents=True, exist_ok=True)
    (checks_dir / f"{name}.py").write_text(AGENT_FILE_TEMPLATE.format(name=name))


# --------------------------------------------------------------------------------

def run_check_entry(agent_name: str, name: str, tmp_path: Path) -> str:
    layout = Layout(tmp_path / "prefix1", tmp_path / "state1", tmp_path / "best-practices1", tmp_path / "home1")
    environment_map = dict(os.environ)
    environment_map.update(layout_value_by_name_map(layout, False, False))
    environment_map["HOME"] = str(layout.home_dir)
    environment_map["PYTHONPATH"] = os.pathsep.join(sys.path)
    completed = subprocess.run(
        [sys.executable, "-c", ENTRY_CODE, str(agent_checks_dir(agent_name) / f"{name}.py")],
        capture_output=True,
        text=True,
        timeout=60,
        env=environment_map,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr

    return completed.stdout
