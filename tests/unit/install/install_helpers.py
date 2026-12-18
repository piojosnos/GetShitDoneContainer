# --------------------------------------------------------------------------------
# Plain helpers the installer tests share
# --------------------------------------------------------------------------------
# A local HTTP server, release archives and npm packages built in a temp directory, test
# tool specs, a versions file, the install context of an injected root and a request
# builder; nothing reaches the network.
# --------------------------------------------------------------------------------

import base64
import hashlib
import http.server
import io
import json
import shutil
import tarfile
from dataclasses import dataclass
from pathlib import Path

from sbx_core.layout import Layout
from sbx_install.install import InstallContext, InstallRequest
from sbx_install.tool_specs import ToolKind, ToolSpec

REPO_DIR = Path(__file__).resolve().parents[3]
MACHINE1 = "aarch64"
_SCRIPT_MODE = 0o755
_DIR_MODE = 0o755
_FILE_MODE = 0o644

# The pins a versions line needs, for the base and both agents, and the clone URL.
VERSIONS_LINE_LIST1 = [
    "GSD_CORE_VERSION=1.15.0",
    "NODE_VERSION=24.21.0",
    "TEMURIN_VERSION=21.0.12_8",
    "MAVEN_VERSION=3.9.11",
    "CLAUDE_CODE_VERSION=2.1.0",
    "CCUSAGE_VERSION=20.0.0",
    "CURSOR_AGENT_VERSION=2026.01.01-abc1234",
    "BEST_PRACTICES_REPO_URL=https://example.invalid/practices1.git",
]


# --------------------------------------------------------------------------------
# The local server
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class FileServer:
    www_dir: Path
    base_url: str
    request_path_list: list[str]
    cut_path_set: set[str]
    cut_chunked_path_set: set[str]


# --------------------------------------------------------------------------------

class CountingHandler(http.server.SimpleHTTPRequestHandler):
    request_path_list: list[str] = []
    cut_path_set: set[str] = set()
    cut_chunked_path_set: set[str] = set()

    def do_GET(self) -> None:
        self.request_path_list.append(self.path)

        if self.path in self.cut_path_set:
            self._send_half_of_the_file()

            return

        if self.path in self.cut_chunked_path_set:
            self._send_half_of_a_chunk()

            return

        super().do_GET()


    # ----------------------------------------------------------------------------

    def _send_half_of_the_file(self) -> None:
        file_bytes = Path(self.translate_path(self.path)).read_bytes()
        self.send_response(200)
        self.send_header("Content-Length", str(len(file_bytes)))
        self.end_headers()
        self.wfile.write(file_bytes[: len(file_bytes) // 2])
        self.close_connection = True


    # ----------------------------------------------------------------------------

    def _send_half_of_a_chunk(self) -> None:
        file_bytes = Path(self.translate_path(self.path)).read_bytes()
        self.send_response(200)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        self.wfile.write(f"{len(file_bytes):x}\r\n".encode("ascii") + file_bytes[: len(file_bytes) // 2])
        self.close_connection = True


    # ----------------------------------------------------------------------------

    def log_message(self, format: str, *argument_list) -> None:
        return


# --------------------------------------------------------------------------------
# Release files, specs and pins
# --------------------------------------------------------------------------------

def write_tool_archive(
    archive_file: Path,
    top_dir_name: str,
    version: str,
    extra_file_map: dict[str, str] | None = None,
    printed_version: str | None = None,
) -> Path:
    shown_version = printed_version or version
    script_bytes = f'#!/bin/sh\necho "tool1 {shown_version}"\n'.encode("ascii")
    data_bytes = b"data1\n"

    with tarfile.open(archive_file, "w:gz") as archive:
        _add_member(archive, tarfile.DIRTYPE, top_dir_name, _DIR_MODE)
        _add_member(archive, tarfile.DIRTYPE, f"{top_dir_name}/bin", _DIR_MODE)
        _add_member(archive, tarfile.DIRTYPE, f"{top_dir_name}/lib", _DIR_MODE)
        _add_member(archive, tarfile.REGTYPE, f"{top_dir_name}/bin/tool1", _SCRIPT_MODE, script_bytes)
        _add_member(
            archive,
            tarfile.SYMTYPE,
            f"{top_dir_name}/bin/tool1-alias",
            _SCRIPT_MODE,
            linkname="tool1",
        )
        _add_member(archive, tarfile.REGTYPE, f"{top_dir_name}/lib/data1.txt", _FILE_MODE, data_bytes)

        for relative_path, text in (extra_file_map or {}).items():
            _add_member(
                archive,
                tarfile.REGTYPE,
                f"{top_dir_name}/{relative_path}",
                _FILE_MODE,
                text.encode("ascii"),
            )

    return archive_file


# --------------------------------------------------------------------------------

def _add_member(
    archive: tarfile.TarFile,
    member_type: bytes,
    name: str,
    mode: int,
    content_bytes: bytes = b"",
    linkname: str = "",
) -> None:
    member = tarfile.TarInfo(name)
    member.type = member_type
    member.mode = mode
    member.linkname = linkname

    if member_type == tarfile.REGTYPE:
        member.size = len(content_bytes)
        archive.addfile(member, io.BytesIO(content_bytes))

        return

    archive.addfile(member)


# --------------------------------------------------------------------------------

def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------------

def tool_spec1(base_url: str) -> ToolSpec:
    return ToolSpec(
        name="tool1",
        pin_prefix="TOOL1",
        kind=ToolKind.ARCHIVE,
        url_template=base_url + "/tool1-{version}-{arch_name}.tar.gz",
        arch_name_by_arch_map={"amd64": "x64", "arm64": "arm64"},
        strip_count=1,
        link_pattern_list=["bin/tool1", "bin/tool1-alias"],
        verify_argument_list=["tool1"],
        verify_text_template="tool1 {version}",
    )


# --------------------------------------------------------------------------------
# npm packages
# --------------------------------------------------------------------------------
# A static registry: the packument of a package is www_dir/<name>/index.html and each
# tarball is www_dir/<name>/-/<name>-<version>.tgz. The package's command prints the
# name and the version printed for it, which is the version itself unless told.
# --------------------------------------------------------------------------------

def write_npm_package(
    www_dir: Path,
    base_url: str,
    name: str,
    version_list: list[str],
    printed_version_by_version_map: dict[str, str] | None = None,
) -> None:
    printed_map = printed_version_by_version_map or {}
    package_dir = www_dir / name
    (package_dir / "-").mkdir(parents=True)
    version_info_by_version_map = {}

    for version in version_list:
        tarball_bytes = _npm_tarball_bytes(name, version, printed_map.get(version, version))
        tarball_name = f"{name}-{version}.tgz"
        (package_dir / "-" / tarball_name).write_bytes(tarball_bytes)
        integrity = "sha512-" + base64.b64encode(hashlib.sha512(tarball_bytes).digest()).decode("ascii")
        version_info_by_version_map[version] = {
            "name": name,
            "version": version,
            "bin": {name: f"bin/{name}.js"},
            "dist": {"tarball": f"{base_url}/{name}/-/{tarball_name}", "integrity": integrity},
        }

    packument = {
        "name": name,
        "dist-tags": {"latest": version_list[-1]},
        "versions": version_info_by_version_map,
    }
    (package_dir / "index.html").write_text(json.dumps(packument), encoding="ascii")


# --------------------------------------------------------------------------------

def _npm_tarball_bytes(name: str, version: str, printed_version: str) -> bytes:
    package_json_bytes = json.dumps({"name": name, "version": version, "bin": {name: f"bin/{name}.js"}}).encode("ascii")
    script_bytes = f'#!/usr/bin/env node\nconsole.log("{name} {printed_version}");\n'.encode("ascii")
    buffer = io.BytesIO()

    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        _add_member(archive, tarfile.REGTYPE, "package/package.json", _FILE_MODE, package_json_bytes)
        _add_member(archive, tarfile.REGTYPE, f"package/bin/{name}.js", _SCRIPT_MODE, script_bytes)

    return buffer.getvalue()


# --------------------------------------------------------------------------------

def npm_spec1() -> ToolSpec:
    return ToolSpec(
        name="pkg1",
        pin_prefix="PKG1",
        kind=ToolKind.NPM,
        url_template="",
        arch_name_by_arch_map={},
        strip_count=0,
        link_pattern_list=["bin/*"],
        verify_argument_list=["pkg1"],
        verify_text_template="pkg1 {version}",
        package_name="pkg1",
    )


# --------------------------------------------------------------------------------

def link_real_node_and_npm(bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)

    for command in ["node", "npm"]:
        found_path = shutil.which(command)

        if found_path is None:
            raise AssertionError(f"{command} is not on the PATH; the npm tests run the real node and npm")

        (bin_dir / command).symlink_to(Path(found_path).resolve())


# --------------------------------------------------------------------------------

def layout_of(prefix_dir: Path) -> Layout:
    return Layout(prefix_dir, prefix_dir.parent / "state1", prefix_dir.parent / "practices1", prefix_dir.parent / "home1")


# --------------------------------------------------------------------------------

def write_stand_in_file(path: Path, printed_text: str) -> Path:
    path.write_text(f'#!/bin/sh\necho "{printed_text}"\n', encoding="ascii")
    path.chmod(_SCRIPT_MODE)

    return path


# --------------------------------------------------------------------------------

def tool_spec2(base_url: str) -> ToolSpec:
    return ToolSpec(
        name="tool2",
        pin_prefix="TOOL2",
        kind=ToolKind.BINARY,
        url_template=base_url + "/tool2-{version}-{arch_name}",
        arch_name_by_arch_map={"amd64": "x86_64", "arm64": "arm64"},
        strip_count=0,
        link_pattern_list=["tool2"],
        verify_argument_list=["tool2"],
        verify_text_template="tool2 {version}",
    )


# --------------------------------------------------------------------------------

def write_versions(versions_file: Path, line_list: list[str]) -> Path:
    versions_file.write_text("\n".join(line_list) + "\n", encoding="utf-8")

    return versions_file


# --------------------------------------------------------------------------------

def write_versions_file1(versions_file: Path) -> Path:
    return write_versions(versions_file, VERSIONS_LINE_LIST1)


# --------------------------------------------------------------------------------
# The machine the installer runs on
# --------------------------------------------------------------------------------

class HomeLookup:
    def __init__(self, home_dir: Path):
        self._home_dir = home_dir
        self.user_name_list: list[str] = []

    # ----------------------------------------------------------------------------

    def home_dir_of(self, user_name: str) -> Path:
        self.user_name_list.append(user_name)

        return self._home_dir


# --------------------------------------------------------------------------------

def install_context(home_dir: Path, is_root: bool = True) -> InstallContext:
    return InstallContext(MACHINE1, is_root, HomeLookup(home_dir).home_dir_of, home_dir.parent / "bash.bashrc1")


# --------------------------------------------------------------------------------
# The request of a command line
# --------------------------------------------------------------------------------

def request_of(
    run_apt: bool = False,
    run_tools: bool = False,
    run_code: bool = False,
    versions_file: Path | None = None,
    source_dir: Path | None = None,
    agent_name: str | None = None,
    prefix_dir: Path | None = None,
    state_dir: Path | None = None,
    best_practices_dir: Path | None = None,
    image: bool = False,
) -> InstallRequest:
    return InstallRequest(
        run_apt=run_apt,
        run_tools=run_tools,
        run_code=run_code,
        versions_file=versions_file,
        source_dir=source_dir,
        agent_name=agent_name,
        prefix_dir=prefix_dir,
        state_dir=state_dir,
        best_practices_dir=best_practices_dir,
        image=image,
    )
