# --------------------------------------------------------------------------------
# Plain helpers the core tests share
# --------------------------------------------------------------------------------

from pathlib import Path


def write_file(path: Path, text: str = "text1") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
