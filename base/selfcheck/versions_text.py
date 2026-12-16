# --------------------------------------------------------------------------------
# The versions line of an image
# --------------------------------------------------------------------------------
# The tool-versions file holds the line a shell prints, rendered by
# sbx_core.versions_text from the pins. The image puts this file in
# <prefix>/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

import platform
from pathlib import Path

from pins import missing_pin_result, pin_map_of
from sbx_core.check_result import CheckResult, failed, one_line, passed
from sbx_core.hints import rebuild_hint
from sbx_core.versions_text import versions_line_text


# --------------------------------------------------------------------------------
# The expected line
# --------------------------------------------------------------------------------

def expected_base_versions_text(versions_file: Path, python_version: str | None = None) -> str:
    if python_version is None:
        python_version = platform.python_version()

    return versions_line_text(pin_map_of(versions_file), [], python_version)


# --------------------------------------------------------------------------------
# The line of an agent image
# --------------------------------------------------------------------------------

def versions_line_result(
    agent_field_list: list[tuple[str, str]],
    versions_line_file: Path,
    versions_file: Path,
) -> CheckResult:
    try:
        expected_line = versions_line_text(pin_map_of(versions_file), agent_field_list, platform.python_version())
    except KeyError as e:
        return missing_pin_result(e.args[0], versions_file)

    if not versions_line_file.is_file():
        return failed(f"{versions_line_file} is missing", rebuild_hint())

    actual_text = versions_line_file.read_text()

    if actual_text != expected_line + "\n":
        return failed(
            f"{versions_line_file} holds '{one_line(actual_text.rstrip())}'; expected '{expected_line}'",
            rebuild_hint(),
        )

    return passed(f"the line is {expected_line}")
