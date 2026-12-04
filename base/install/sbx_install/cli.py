# --------------------------------------------------------------------------------
# What every part of sbx-install shares: refusals, usage errors and the exit codes
# --------------------------------------------------------------------------------
# A refusal prints "sbx-install: <text>" on stderr and exits 1; a usage error prints
# the one Usage line on stderr and exits 2. An OS error is a refusal too, and
# Ctrl-C prints "interrupted" and exits 130. Any other error prints one "unexpected
# error" line and exits 1; none shows a traceback. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import sys
from typing import Callable


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

COMMAND_NAME = "sbx-install"
USAGE_TEXT = "Usage: sbx-install apt | sbx-install [tools] --prefix DIR --versions FILE"
_USAGE_EXIT_CODE = 2
_REFUSAL_EXIT_CODE = 1
_INTERRUPT_EXIT_CODE = 130


# --------------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------------

class InstallError(Exception):
    pass


# --------------------------------------------------------------------------------

class UsageError(Exception):
    pass


# --------------------------------------------------------------------------------
# Running a command
# --------------------------------------------------------------------------------

def print_notice(text: str) -> None:
    print(f"{COMMAND_NAME}: {text}", file=sys.stderr)


# --------------------------------------------------------------------------------

def run_command(action: Callable[[], None]) -> int:
    try:
        action()
    except UsageError:
        print(USAGE_TEXT, file=sys.stderr)

        return _USAGE_EXIT_CODE
    except InstallError as e:
        print_notice(str(e))

        return _REFUSAL_EXIT_CODE
    except OSError as e:
        print_notice(str(e))

        return _REFUSAL_EXIT_CODE
    except KeyboardInterrupt:
        print_notice("interrupted")

        return _INTERRUPT_EXIT_CODE
    except Exception as e:
        print_notice(f"unexpected error: {e!r}")

        return _REFUSAL_EXIT_CODE

    return 0
