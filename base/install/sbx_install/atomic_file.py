# --------------------------------------------------------------------------------
# One file written whole: a temp file next to it, then moved over the old one
# --------------------------------------------------------------------------------
# A reader that opens the file mid-write sees the old file or the new one, never
# half a file. The image puts this file in <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import os
import tempfile
from pathlib import Path


# --------------------------------------------------------------------------------
# The write
# --------------------------------------------------------------------------------
# The temp file sits in the target's own directory, so the move is a rename on one
# file system; a failed write leaves no temp file behind.
# --------------------------------------------------------------------------------

def write_file_atomically(target_file: Path, content: bytes, mode: int) -> None:
    descriptor, temp_name = tempfile.mkstemp(dir=target_file.parent, prefix=f".{target_file.name}.")

    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)

        os.chmod(temp_name, mode)
        os.replace(temp_name, target_file)
    except BaseException:
        Path(temp_name).unlink(missing_ok=True)

        raise
