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
import tarfile
import urllib.error
import urllib.request
from pathlib import Path

from sbx_install.cli import InstallError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

_CHUNK_SIZE = 1024 * 1024
_DOWNLOAD_TIMEOUT_SECONDS = 60


# --------------------------------------------------------------------------------
# Downloading
# --------------------------------------------------------------------------------

def download_file(url: str, target_file: Path) -> str:
    digest = hashlib.sha256()

    try:
        with urllib.request.urlopen(url, timeout=_DOWNLOAD_TIMEOUT_SECONDS) as response:
            with target_file.open("wb") as handle:
                while True:
                    chunk = response.read(_CHUNK_SIZE)

                    if not chunk:
                        break

                    digest.update(chunk)
                    handle.write(chunk)
    except urllib.error.HTTPError as e:
        raise InstallError(f"cannot download {url}: HTTP {e.code}") from None
    except (urllib.error.URLError, OSError) as e:
        raise InstallError(f"cannot download {url}: {e}") from None

    return digest.hexdigest()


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
            stripped = stripped.replace(linkname="/".join(link_part_list), deep=False)

        return tarfile.data_filter(stripped, destination)

    try:
        with tarfile.open(archive_file) as archive:
            archive.extractall(target_dir, filter=strip_filter)
    except tarfile.TarError as e:
        raise InstallError(f"cannot unpack {archive_file.name}: {e}") from None
