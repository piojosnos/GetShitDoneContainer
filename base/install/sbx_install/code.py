# --------------------------------------------------------------------------------
# sbx-install code: our own files into the prefix, by the code list
# --------------------------------------------------------------------------------
# Every file is checked and compiled before any is written, so a link, a file that is
# not regular, a pattern with no match or a syntax error stops the run with nothing
# changed. The image puts this file in <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

from sbx_core.cli import SbxError
from sbx_core.layout import Layout
from sbx_install.atomic_file import write_file_atomically
from sbx_install.code_list import CodeEntry
from sbx_install.tools import ensure_link

_DIR_MODE = 0o755
_PYTHON_SUFFIX = ".py"
_SHARED_PART_NAME = "shared"
_REGULAR_ONLY_TEXT = "sbx-install copies regular files only"

# The tools' links and every agent's wrapper share the bin directory, and every agent's
# description shares the agents library, so a file there no list places stays.
_SHARED_TARGET_NAME_LIST = ["bin_dir", "agents_lib_dir"]


# --------------------------------------------------------------------------------
# One file to place
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class _CodeFile:
    source_file: Path
    target_file: Path
    content: bytes
    mode: int
    launcher: bool


# --------------------------------------------------------------------------------
# The steps
# --------------------------------------------------------------------------------
# An empty agent name places the shared part; any other places that agent's part.
# --------------------------------------------------------------------------------

def place_code(
    checkout_dir: Path,
    layout: Layout,
    entry_list: list[CodeEntry],
    empty_dir_name_list: list[str],
    agent_name: str,
    output: TextIO,
) -> None:
    code_file_list = _compiled_file_list(checkout_dir, layout, entry_list, agent_name)
    _write_code(code_file_list, layout, empty_dir_name_list)
    _remove_stale_files(code_file_list, layout, entry_list, agent_name)
    part_name = agent_name or _SHARED_PART_NAME
    print(f"placed the {part_name} code: {len(code_file_list)} files", file=output)


# --------------------------------------------------------------------------------
# Step one: read and compile every file
# --------------------------------------------------------------------------------

def _compiled_file_list(
    checkout_dir: Path,
    layout: Layout,
    entry_list: list[CodeEntry],
    agent_name: str,
) -> list[_CodeFile]:
    code_file_list = []

    for entry in entry_list:
        code_file_list.extend(_entry_file_list(checkout_dir, layout, entry, agent_name))

    return code_file_list


# --------------------------------------------------------------------------------

def _entry_file_list(checkout_dir: Path, layout: Layout, entry: CodeEntry, agent_name: str) -> list[_CodeFile]:
    pattern = entry.source_pattern.format(agent=agent_name)
    target_dir = _target_dir(layout, entry, agent_name)
    source_file_list = sorted(checkout_dir.glob(pattern))

    if not source_file_list:
        raise SbxError(f"{pattern} matches no file in {checkout_dir}")

    code_file_list = []

    for source_file in source_file_list:
        _check_regular_file(checkout_dir, source_file)
        content = source_file.read_bytes()

        if entry.launcher or source_file.suffix == _PYTHON_SUFFIX:
            _compile_source(content, source_file)

        code_file_list.append(_CodeFile(source_file, target_dir / source_file.name, content, entry.mode, entry.launcher))

    return code_file_list


# --------------------------------------------------------------------------------

def _target_dir(layout: Layout, entry: CodeEntry, agent_name: str) -> Path:
    target_dir = getattr(layout, entry.target_name)

    if entry.in_agent_dir:
        return target_dir / agent_name

    return target_dir


# --------------------------------------------------------------------------------

def _check_regular_file(checkout_dir: Path, source_file: Path) -> None:
    path = checkout_dir

    for part in source_file.relative_to(checkout_dir).parts:
        path = path / part

        if path.is_symlink():
            raise SbxError(f"{path} is a link; {_REGULAR_ONLY_TEXT}")

    if not source_file.is_file():
        raise SbxError(f"{source_file} is not a regular file; {_REGULAR_ONLY_TEXT}")


# --------------------------------------------------------------------------------

def _compile_source(content: bytes, source_file: Path) -> None:
    try:
        compile(content, str(source_file), "exec", dont_inherit=True)
    except SyntaxError as e:
        raise SbxError(f"{source_file}:{e.lineno}: {e.msg}") from e


# --------------------------------------------------------------------------------
# Step two: write the files, make the empty directories, link the launchers
# --------------------------------------------------------------------------------

def _write_code(code_file_list: list[_CodeFile], layout: Layout, empty_dir_name_list: list[str]) -> None:
    _write_files(code_file_list)
    _make_empty_dirs(layout, empty_dir_name_list)
    _link_launchers(code_file_list, layout)


# --------------------------------------------------------------------------------

def _write_files(code_file_list: list[_CodeFile]) -> None:
    for code_file in code_file_list:
        code_file.target_file.parent.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
        write_file_atomically(code_file.target_file, code_file.content, code_file.mode)


# --------------------------------------------------------------------------------

def _make_empty_dirs(layout: Layout, empty_dir_name_list: list[str]) -> None:
    for dir_name in empty_dir_name_list:
        getattr(layout, dir_name).mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)


# --------------------------------------------------------------------------------

def _link_launchers(code_file_list: list[_CodeFile], layout: Layout) -> None:
    for code_file in code_file_list:
        if not code_file.launcher:
            continue

        layout.bin_dir.mkdir(mode=_DIR_MODE, parents=True, exist_ok=True)
        ensure_link(layout.bin_dir / code_file.target_file.name, code_file.target_file)


# --------------------------------------------------------------------------------
# Step three: remove the files this run's entries no longer place
# --------------------------------------------------------------------------------
# Only regular files directly in a target directory go; a link or a subdirectory stays.
# --------------------------------------------------------------------------------

def _remove_stale_files(
    code_file_list: list[_CodeFile],
    layout: Layout,
    entry_list: list[CodeEntry],
    agent_name: str,
) -> None:
    placed_file_set = set()

    for code_file in code_file_list:
        placed_file_set.add(code_file.target_file)

    for target_dir in _own_target_dir_list(layout, entry_list, agent_name):
        for path in sorted(target_dir.iterdir()):
            if path.is_symlink() or not path.is_file() or path in placed_file_set:
                continue

            path.unlink()


# --------------------------------------------------------------------------------

def _own_target_dir_list(layout: Layout, entry_list: list[CodeEntry], agent_name: str) -> list[Path]:
    target_dir_list = []

    for entry in entry_list:
        target_dir = _target_dir(layout, entry, agent_name)

        if entry.target_name in _SHARED_TARGET_NAME_LIST or target_dir in target_dir_list:
            continue

        target_dir_list.append(target_dir)

    return target_dir_list
