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
import time
import urllib.error
import urllib.request
from pathlib import Path

from sbx_install.cli import InstallError


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

RETRY_WAIT_SECONDS_LIST = [1, 2]
_BINARY_MODE = 0o755
_CHUNK_SIZE = 1024 * 1024
_DOWNLOAD_TIMEOUT_SECONDS = 60
_RETRY_FROM_HTTP_CODE = 500
_TOO_MANY_REQUESTS_HTTP_CODE = 429


# --------------------------------------------------------------------------------
# Downloading
# --------------------------------------------------------------------------------
# The retry sits here, in the transport, so a caller never sees a transient error:
# a short body, a 429 or 5xx answer, a timeout or a dropped connection is tried
# again after each wait of the list; any other error fails at once. The sha256 is
# not checked here, so a wrong hash is never retried.
# --------------------------------------------------------------------------------

class _TransientDownloadError(Exception):
    pass


# --------------------------------------------------------------------------------

def download_file(url: str, target_file: Path, retry_wait_seconds_list: list[float]) -> str:
    pending_wait_list = list(retry_wait_seconds_list)

    while True:
        try:
            return _download_attempt(url, target_file)
        except _TransientDownloadError as e:
            if not pending_wait_list:
                raise InstallError(str(e)) from None

            time.sleep(pending_wait_list.pop(0))


# --------------------------------------------------------------------------------

def _download_attempt(url: str, target_file: Path) -> str:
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
        _raise_for_http_error(url, e)
    except urllib.error.URLError as e:
        _raise_for_transport_error(url, e, e.reason)
    except http.client.HTTPException as e:
        raise _TransientDownloadError(f"cannot download {url}: {e!r}") from None
    except OSError as e:
        _raise_for_transport_error(url, e, e)

    if expected_length is not None and byte_count < expected_length:
        raise _TransientDownloadError(
            f"the download of {url} stopped after {byte_count} of {expected_length} bytes"
        )

    return digest.hexdigest()


# --------------------------------------------------------------------------------

def _content_length_of(response) -> int | None:
    length_text = response.headers.get("Content-Length", "")

    if not length_text.isdigit():
        return None

    return int(length_text)


# --------------------------------------------------------------------------------

def _raise_for_http_error(url: str, error: urllib.error.HTTPError) -> None:
    message = f"cannot download {url}: HTTP {error.code}"

    if error.code == _TOO_MANY_REQUESTS_HTTP_CODE or error.code >= _RETRY_FROM_HTTP_CODE:
        raise _TransientDownloadError(message) from None

    raise InstallError(message) from None


# --------------------------------------------------------------------------------

def _raise_for_transport_error(url: str, error: OSError, cause: object) -> None:
    message = f"cannot download {url}: {error}"

    if isinstance(cause, (TimeoutError, ConnectionError)):
        raise _TransientDownloadError(message) from None

    raise InstallError(message) from None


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

def place_binary(download_file: Path, target_dir: Path, file_name: str) -> None:
    target_file = target_dir / file_name
    os.replace(download_file, target_file)
    target_file.chmod(_BINARY_MODE)
