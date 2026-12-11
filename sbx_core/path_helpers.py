# --------------------------------------------------------------------------------
# Small path helpers the core, the init steps and the checks share
# --------------------------------------------------------------------------------
# The image puts this file in /usr/local/lib/sbx-core/sbx_core/.
# --------------------------------------------------------------------------------

from pathlib import Path


def path_is_present(path: Path) -> bool:
    return path.is_symlink() or path.exists()


# --------------------------------------------------------------------------------

def is_under(path_text: str, root_text: str) -> bool:
    return path_text == root_text or path_text.startswith(root_text + "/")


# --------------------------------------------------------------------------------

def link_text(link: Path) -> str | None:
    try:
        return str(link.readlink())
    except OSError:
        return None
