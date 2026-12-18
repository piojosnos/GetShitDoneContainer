# --------------------------------------------------------------------------------
# Tests of the production tool specs
# --------------------------------------------------------------------------------
# The specs and versions.env must name the same pins; no network.
# --------------------------------------------------------------------------------

import re

import pytest

from install_helpers import REPO_DIR
from sbx_core.pins import read_pins
from sbx_install.tool_specs import ARCH_LIST, TOOL_SPEC_LIST, ToolKind

_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}", re.ASCII)
_SHA256_PIN_NAME_PATTERN = re.compile(r"[A-Z0-9]+_SHA256(_AMD64|_ARM64)?", re.ASCII)


# --------------------------------------------------------------------------------

def test_the_image_installs_seven_tools_and_then_gsd_in_this_order():
    assert [spec.name for spec in TOOL_SPEC_LIST] == [
        "node",
        "gh",
        "jdk",
        "maven",
        "uv",
        "shellcheck",
        "hadolint",
        "gsd-core",
    ]


# --------------------------------------------------------------------------------

@pytest.mark.parametrize("spec", TOOL_SPEC_LIST, ids=[spec.name for spec in TOOL_SPEC_LIST])
def test_every_pin_of_every_tool_is_in_versions_env_and_well_formed(spec):
    pin_map = read_pins(REPO_DIR / "versions.env")
    version = pin_map[spec.version_pin_name()]

    for pin_name in spec.pin_name_list():
        assert pin_map.get(pin_name), pin_name

        if pin_name != spec.version_pin_name():
            assert _SHA256_PATTERN.fullmatch(pin_map[pin_name]), pin_name

    if spec.kind is ToolKind.NPM:
        assert spec.url_template == ""

        return

    for arch in ARCH_LIST:
        url = spec.url(version, arch)

        assert url.startswith("https://"), url
        assert version in url, url
        assert "{" not in url and "}" not in url, url


# --------------------------------------------------------------------------------

def test_every_sha256_pin_in_versions_env_belongs_to_a_tool():
    pin_map = read_pins(REPO_DIR / "versions.env")
    versions_sha256_pin_name_set = set()
    spec_sha256_pin_name_set = set()

    for pin_name in pin_map:
        if _SHA256_PIN_NAME_PATTERN.fullmatch(pin_name):
            versions_sha256_pin_name_set.add(pin_name)

    for spec in TOOL_SPEC_LIST:
        if spec.kind is ToolKind.NPM:
            continue

        for arch in ARCH_LIST:
            spec_sha256_pin_name_set.add(spec.sha256_pin_name(arch))

    assert versions_sha256_pin_name_set == spec_sha256_pin_name_set


# --------------------------------------------------------------------------------

def test_the_version_text_of_every_tool_holds_its_whole_version_pin():
    pin_map = read_pins(REPO_DIR / "versions.env")
    short_name_list = []

    for spec in TOOL_SPEC_LIST:
        version = pin_map[spec.version_pin_name()]
        printed_version = version.replace("_", "+")

        if printed_version not in spec.verify_text(version):
            short_name_list.append(spec.name)

    assert short_name_list == []


# --------------------------------------------------------------------------------

def test_maven_is_the_only_tool_with_one_file_for_every_architecture():
    one_file_name_list = []

    for spec in TOOL_SPEC_LIST:
        if spec.kind is ToolKind.NPM:
            continue

        if not spec.arch_name_by_arch_map:
            one_file_name_list.append(spec.name)

    assert one_file_name_list == ["maven"]


# --------------------------------------------------------------------------------

def test_every_npm_spec_has_a_version_pin_only():
    pin_map = read_pins(REPO_DIR / "versions.env")
    npm_spec_list = []

    for spec in TOOL_SPEC_LIST:
        if spec.kind is ToolKind.NPM:
            npm_spec_list.append(spec)

    assert [spec.name for spec in npm_spec_list] == ["gsd-core"]

    for spec in npm_spec_list:
        version = pin_map[spec.version_pin_name()]

        assert spec.pin_name_list() == [spec.version_pin_name()]
        assert spec.package_name == "@opengsd/gsd-core"
        assert spec.verify_text(version) == f'"version":"{version}"'

        for pin_name in pin_map:
            assert not pin_name.startswith(spec.pin_prefix + "_SHA256"), pin_name
