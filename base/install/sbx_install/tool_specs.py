# --------------------------------------------------------------------------------
# The tools sbx-install installs, as data
# --------------------------------------------------------------------------------
# One ToolSpec per tool, in install order. The image installs TOOL_SPEC_LIST; tests
# pass their own specs with local URLs. The image puts this file in
# <prefix>/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

from dataclasses import dataclass
from enum import Enum


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

ARCH_BY_MACHINE_MAP = {"x86_64": "amd64", "aarch64": "arm64"}
ARCH_LIST = ["amd64", "arm64"]


# --------------------------------------------------------------------------------
# The shape of a release file
# --------------------------------------------------------------------------------
# ARCHIVE is a tar archive that is unpacked into the tool directory; BINARY is one
# executable file that is placed in the tool directory under the name of the tool. NPM
# is a package from the npm registry, installed by npm into the tool directory.
# --------------------------------------------------------------------------------

class ToolKind(Enum):
    ARCHIVE = "archive"
    BINARY = "binary"
    NPM = "npm"


# --------------------------------------------------------------------------------
# One tool
# --------------------------------------------------------------------------------
# name is the tool directory. Each link pattern is a glob relative to the tool
# directory; each match is linked into the bin directory under its own file name. A
# spec whose architecture map is empty has one release file for every architecture,
# so it has one sha256 pin and no arch_name in its URL. The version text must hold
# the whole version, because a rerun keeps a tool whose version command prints it.
# package_name is the npm package of an NPM spec; it is empty for the other kinds.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class ToolSpec:
    name: str
    pin_prefix: str
    kind: ToolKind
    url_template: str
    arch_name_by_arch_map: dict[str, str]
    strip_count: int
    link_pattern_list: list[str]
    verify_argument_list: list[str]
    verify_text_template: str
    package_name: str = ""

    def version_pin_name(self) -> str:
        return f"{self.pin_prefix}_VERSION"


    # ----------------------------------------------------------------------------

    def sha256_pin_name(self, arch: str) -> str:
        if not self.arch_name_by_arch_map:
            return f"{self.pin_prefix}_SHA256"

        return f"{self.pin_prefix}_SHA256_{arch.upper()}"


    # ----------------------------------------------------------------------------

    def pin_name_list(self) -> list[str]:
        pin_name_list = [self.version_pin_name()]

        # npm checks each download against the registry's integrity hash; a sha256 of
        # our own would not cover the package's dependencies.
        if self.kind is ToolKind.NPM:
            return pin_name_list

        for arch in ARCH_LIST:
            sha256_pin_name = self.sha256_pin_name(arch)

            if sha256_pin_name not in pin_name_list:
                pin_name_list.append(sha256_pin_name)

        return pin_name_list


    # ----------------------------------------------------------------------------

    def url(self, version: str, arch: str) -> str:
        return self.url_template.format(**self._field_map(version, arch))


    # ----------------------------------------------------------------------------

    def verify_text(self, version: str) -> str:
        return self.verify_text_template.format(**self._field_map(version, ""))


    # ----------------------------------------------------------------------------

    def _field_map(self, version: str, arch: str) -> dict[str, str]:
        version_base, _, version_build = version.partition("_")

        return {
            "version": version,
            "version_base": version_base,
            "version_build": version_build,
            "arch_name": self.arch_name_by_arch_map.get(arch, ""),
        }


# --------------------------------------------------------------------------------
# The tools
# --------------------------------------------------------------------------------

TOOL_SPEC_LIST = [
    ToolSpec(
        name="node",
        pin_prefix="NODE",
        kind=ToolKind.ARCHIVE,
        url_template="https://nodejs.org/dist/v{version}/node-v{version}-linux-{arch_name}.tar.xz",
        arch_name_by_arch_map={"amd64": "x64", "arm64": "arm64"},
        strip_count=1,
        link_pattern_list=["bin/node", "bin/npm", "bin/npx", "bin/corepack"],
        verify_argument_list=["node", "-v"],
        verify_text_template="v{version}",
    ),
    ToolSpec(
        name="gh",
        pin_prefix="GH",
        kind=ToolKind.ARCHIVE,
        url_template="https://github.com/cli/cli/releases/download/v{version}/gh_{version}_linux_{arch_name}.tar.gz",
        arch_name_by_arch_map={"amd64": "amd64", "arm64": "arm64"},
        strip_count=1,
        link_pattern_list=["bin/gh"],
        verify_argument_list=["gh", "--version"],
        verify_text_template="gh version {version} ",
    ),
    # Temurin prints its build after a plus.
    ToolSpec(
        name="jdk",
        pin_prefix="TEMURIN",
        kind=ToolKind.ARCHIVE,
        url_template=(
            "https://github.com/adoptium/temurin21-binaries/releases/download/"
            "jdk-{version_base}%2B{version_build}/"
            "OpenJDK21U-jdk_{arch_name}_linux_hotspot_{version}.tar.gz"
        ),
        arch_name_by_arch_map={"amd64": "x64", "arm64": "aarch64"},
        strip_count=1,
        link_pattern_list=["bin/*"],
        verify_argument_list=["java", "-version"],
        verify_text_template="Temurin-{version_base}+{version_build}",
    ),
    ToolSpec(
        name="maven",
        pin_prefix="MAVEN",
        kind=ToolKind.ARCHIVE,
        url_template="https://repo.maven.apache.org/maven2/org/apache/maven/apache-maven/{version}/apache-maven-{version}-bin.tar.gz",
        arch_name_by_arch_map={},
        strip_count=1,
        link_pattern_list=["bin/mvn"],
        verify_argument_list=["mvn", "-v"],
        verify_text_template="Apache Maven {version} ",
    ),
    # The musl build, the one the official uv image ships.
    ToolSpec(
        name="uv",
        pin_prefix="UV",
        kind=ToolKind.ARCHIVE,
        url_template="https://github.com/astral-sh/uv/releases/download/{version}/uv-{arch_name}-unknown-linux-musl.tar.gz",
        arch_name_by_arch_map={"amd64": "x86_64", "arm64": "aarch64"},
        strip_count=1,
        link_pattern_list=["uv", "uvx"],
        verify_argument_list=["uv", "--version"],
        verify_text_template="uv {version} ",
    ),
    ToolSpec(
        name="shellcheck",
        pin_prefix="SHELLCHECK",
        kind=ToolKind.ARCHIVE,
        url_template="https://github.com/koalaman/shellcheck/releases/download/v{version}/shellcheck-v{version}.linux.{arch_name}.tar.xz",
        arch_name_by_arch_map={"amd64": "x86_64", "arm64": "aarch64"},
        strip_count=1,
        link_pattern_list=["shellcheck"],
        verify_argument_list=["shellcheck", "--version"],
        verify_text_template="version: {version}",
    ),
    # The release is a bare binary; older releases spelled Linux with a capital L.
    ToolSpec(
        name="hadolint",
        pin_prefix="HADOLINT",
        kind=ToolKind.BINARY,
        url_template="https://github.com/hadolint/hadolint/releases/download/v{version}/hadolint-linux-{arch_name}",
        arch_name_by_arch_map={"amd64": "x86_64", "arm64": "arm64"},
        strip_count=0,
        link_pattern_list=["hadolint"],
        verify_argument_list=["hadolint", "--version"],
        verify_text_template="Haskell Dockerfile Linter {version}",
    ),
    # GSD comes only from @opengsd/gsd-core; its version command prints the package
    # name and the version.
    ToolSpec(
        name="gsd-core",
        pin_prefix="GSD_CORE",
        kind=ToolKind.NPM,
        url_template="",
        arch_name_by_arch_map={},
        strip_count=0,
        link_pattern_list=["bin/*"],
        verify_argument_list=["gsd-tools", "runtime-identity", "--raw"],
        verify_text_template='"version":"{version}"',
        package_name="@opengsd/gsd-core",
    ),
]
