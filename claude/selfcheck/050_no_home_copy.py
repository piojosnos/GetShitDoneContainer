# --------------------------------------------------------------------------------
# Check: Claude left no copy of itself in the home
# --------------------------------------------------------------------------------
# The image copies this file to <prefix>/etc/selfcheck.d/claude/; the runner loads it
# after the shared checks.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.check_result import Check, CheckResult, failed, passed
from sbx_core.layout import layout_from_environment
from sbx_core.path_helpers import path_is_present


# --------------------------------------------------------------------------------
# No home copy
# --------------------------------------------------------------------------------

def no_home_copy_result(copy_path_list: list[Path]) -> CheckResult:
    found_path_list = []

    for copy_path in copy_path_list:
        if path_is_present(copy_path):
            found_path_list.append(str(copy_path))

    if found_path_list:
        return failed(
            f"Claude left a copy of itself in the home: {', '.join(found_path_list)}",
            "Claude installed a copy of itself in the home: in this sandbox remove ~/.local/share/claude and ~/.local/bin/claude",
        )

    return passed("no copy of Claude under the home")


# --------------------------------------------------------------------------------
# Check entries
# --------------------------------------------------------------------------------

def _check_claude_no_home_copy() -> CheckResult:
    home_dir = layout_from_environment().home_dir

    return no_home_copy_result([home_dir / ".local" / "share" / "claude", home_dir / ".local" / "bin" / "claude"])


CHECK_LIST = [Check("claude-no-home-copy", _check_claude_no_home_copy)]
