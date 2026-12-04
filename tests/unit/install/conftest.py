# --------------------------------------------------------------------------------
# Shared setup of the installer tests
# --------------------------------------------------------------------------------
# Every test gets its own prefix path under tmp_path and a local HTTP server that
# serves a directory of release files and counts what it is asked for.
# --------------------------------------------------------------------------------

import functools
import threading
from collections.abc import Iterator
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from install_helpers import CountingHandler, FileServer


# --------------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------------

@pytest.fixture
def prefix1(tmp_path) -> Path:
    return tmp_path / "prefix1"


# --------------------------------------------------------------------------------

@pytest.fixture
def file_server(tmp_path) -> Iterator[FileServer]:
    www_dir = tmp_path / "www1"
    www_dir.mkdir()
    handler_class = type(
        "Handler1",
        (CountingHandler,),
        {"request_path_list": [], "fail_once_path_set": set(), "cut_path_set": set(), "cut_chunked_path_set": set()},
    )
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(handler_class, directory=str(www_dir)),
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    yield FileServer(
        www_dir=www_dir,
        base_url=f"http://127.0.0.1:{server.server_address[1]}",
        request_path_list=handler_class.request_path_list,
        fail_once_path_set=handler_class.fail_once_path_set,
        cut_path_set=handler_class.cut_path_set,
        cut_chunked_path_set=handler_class.cut_chunked_path_set,
    )

    server.shutdown()
    server.server_close()
