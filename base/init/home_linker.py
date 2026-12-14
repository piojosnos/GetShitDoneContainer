# --------------------------------------------------------------------------------
# The home links: links from HOME into the state directory, made by sbx-init
# --------------------------------------------------------------------------------
# A user install may hold real directories at these paths, so the linker never
# deletes or replaces anything. The image puts this file in <prefix>/lib/sbx-init/.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.check_result import CheckResult, capped_problem_detail, failed, passed
from sbx_core.path_helpers import link_text, path_is_present

_HOME_LINK_FIX_TEXT = (
    "move each named path away (into the state directory if you want to keep its content), "
    "then run sbx-init again; sbx-init never deletes it"
)


# --------------------------------------------------------------------------------
# The linking
# --------------------------------------------------------------------------------
# Every pair is tried; a path that is in the way is named and left as it is, and the
# other links are still made. A path that cannot be written ends the run at once.
# --------------------------------------------------------------------------------

def link_home_result(link_target_list: list[tuple[Path, Path]]) -> CheckResult:
    pair_text_list = []
    clash_text_list = []

    for link, target in link_target_list:
        try:
            clash_text = _place_link(link, target)
        except OSError as e:
            return failed(
                f"{link}: {e.strerror}",
                f"make {link.parent} writable by the user running sbx-init, then run sbx-init again",
            )

        if clash_text is not None:
            clash_text_list.append(clash_text)
        else:
            pair_text_list.append(f"{link} -> {target}")

    if clash_text_list:
        return failed(capped_problem_detail(clash_text_list), _HOME_LINK_FIX_TEXT)

    return passed(", ".join(pair_text_list))


# --------------------------------------------------------------------------------

def _place_link(link: Path, target: Path) -> str | None:
    if path_is_present(link):
        if link_text(link) == str(target):
            return None

        return f"{link} exists and is not the link to {target}"

    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(target)

    return None
