# --------------------------------------------------------------------------------
# The tools sbx-install installs, as data
# --------------------------------------------------------------------------------
# One ToolSpec per tool, in install order. The image installs TOOL_SPEC_LIST; tests
# pass their own specs with local URLs. The image puts this file in
# /usr/local/lib/sbx-install/sbx_install/.
# --------------------------------------------------------------------------------

from dataclasses import dataclass


# --------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------

ARCH_BY_MACHINE_MAP = {"x86_64": "amd64", "aarch64": "arm64"}


# --------------------------------------------------------------------------------
# One tool
# --------------------------------------------------------------------------------
# name is the tool directory and the manifest key. Each link pattern is a glob
# relative to the tool directory; each match is linked into the bin directory under
# its own file name.
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class ToolSpec:
    name: str
    pin_prefix: str
    url_template: str
    arch_name_by_arch_map: dict[str, str]
    strip_count: int
    link_pattern_list: list[str]
    verify_argument_list: list[str]
    verify_text_template: str

    def version_pin_name(self) -> str:
        return f"{self.pin_prefix}_VERSION"


    # ----------------------------------------------------------------------------

    def sha256_pin_name(self, arch: str) -> str:
        return f"{self.pin_prefix}_SHA256_{arch.upper()}"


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
        url_template="https://nodejs.org/dist/v{version}/node-v{version}-linux-{arch_name}.tar.xz",
        arch_name_by_arch_map={"amd64": "x64", "arm64": "arm64"},
        strip_count=1,
        link_pattern_list=["bin/node", "bin/npm", "bin/npx", "bin/corepack"],
        verify_argument_list=["node", "-v"],
        verify_text_template="v{version}",
    ),
]
