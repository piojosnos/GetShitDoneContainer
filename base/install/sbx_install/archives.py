# --------------------------------------------------------------------------------
# Downloads and archives: one release file, its sha256, a safe unpack
# --------------------------------------------------------------------------------
# The sha256 is computed while the bytes are written. The data filter of tarfile
# refuses members that leave the target, absolute links and device files, and
# clears setuid and group or other write bits; the filter here only strips the
# leading directories first. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

import hashlib
import http.client
import os
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

from sbx_install.cli import InstallError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_BINARY_MODE = 0o755
_CHUNK_SIZE = 1024 * 1024
_DOWNLOAD_TIMEOUT_SECONDS = 60


# --------------------------------------------------------------------------------
# Downloading
# --------------------------------------------------------------------------------
# A failed download fails the run with one line and the user runs it again. urllib
# returns a short body without an error, so the bytes are counted against the
# Content-Length and a cut body never reads as a sha256 mismatch. The caller
# compares the sha256.
# --------------------------------------------------------------------------------

def download_file(url: str, target_file: Path) -> str:
    digest = hashlib.sha256()
    byte_count = 0

    try:
        with urllib.request.urlopen(url, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            expected_length = _content_length_of(response)

            with target_file.open("wb") as handle:
                while True:
                    chunk = response.read(_CHUNK_SIZE)

                    if not chunk:
                        break

                    digest.update(chunk)
                    handle.write(chunk)
                    byte_count += len(chunk)
    except urllib.error.HTTPError as e:
        raise InstallError(f"cannot download {url}: HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise InstallError(f"cannot download {url}: {e}") from None
    except http.client.HTTPException as e:
        raise InstallError(f"cannot download {url}: {e!r}") from None
    except OSError as e:
        raise InstallError(f"cannot download {url}: {e}") from None

    if expected_length is not None and byte_count < expected_length:
        raise InstallError(f"the download of {url} stopped after {byte_count} of {expected_length} bytes")

    return digest.hexdigest()


# --------------------------------------------------------------------------------

def _content_length_of(response) -> int | None:
    length_text = response.headers.get("Content-Length", "")

    if not length_text.isdigit():
        return None

    return int(length_text)


# --------------------------------------------------------------------------------
# Unpacking
# --------------------------------------------------------------------------------

def unpack_archive(archive_file: Path, target_dir: Path, strip_count: int) -> None:
    def strip_filter(member: tarfile.TarInfo, destination: str) -> tarfile.TarInfo | None:
        part_list = Path(member.name).parts[strip_count:]

        if not part_list:
            return None

        stripped = member.replace(name="/".join(part_list), deep=False)

        if stripped.islnk():
            link_part_list = Path(member.linkname).parts[strip_count:]

            if not link_part_list:
                raise InstallError(
                    f"cannot unpack {archive_file.name}: the link {member.name} points at no file"
                )

            stripped = stripped.replace(linkname="/".join(link_part_list), deep=False)

        return tarfile.data_filter(stripped, destination)

    try:
        with tarfile.open(archive_file) as archive:
            archive.extractall(target_dir, filter=strip_filter)
    except tarfile.TarError as e:
        raise InstallError(f"cannot unpack {archive_file.name}: {e}") from None


# --------------------------------------------------------------------------------
# Placing a bare binary
# --------------------------------------------------------------------------------
# The download sits in a temp directory under tools/, so the move is a rename on
# the same file system.
# --------------------------------------------------------------------------------

def place_binary(binary_file: Path, target_dir: Path, file_name: str) -> None:
    target_file = target_dir / file_name
    os.replace(binary_file, target_file)
    target_file.chmod(_BINARY_MODE)
