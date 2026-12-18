# --------------------------------------------------------------------------------
# Tests of the npm kind of sbx-install tools
# --------------------------------------------------------------------------------
# Every case runs the real node and npm of the dev sandbox against a static registry
# served from a temp directory on 127.0.0.1; no package comes from the network.
# --------------------------------------------------------------------------------

import io
import os
import subprocess

from install_helpers import (
    MACHINE1,
    layout_of,
    link_real_node_and_npm,
    npm_spec1,
    write_npm_package,
    write_versions,
)
from sbx_install.tools import install_tools


# --------------------------------------------------------------------------------

def test_an_npm_package_lands_in_its_tool_dir_with_its_own_commands_linked(tmp_path, prefix1, file_server):
    write_npm_package(file_server.www_dir, file_server.base_url, "pkg1", ["1.0.0"])
    link_real_node_and_npm(prefix1 / "bin")
    versions1 = write_versions(tmp_path / "versions1.env", ["PKG1_VERSION=1.0.0"])
    output1 = io.StringIO()

    install_tools(
        layout_of(prefix1),
        versions1,
        [npm_spec1()],
        MACHINE1,
        {"NPM_CONFIG_REGISTRY": file_server.base_url + "/"},
        output1,
    )

    tool_dir1 = prefix1 / "tools" / "pkg1"
    result = subprocess.run([str(prefix1 / "bin" / "pkg1")], capture_output=True, text=True, check=True)

    assert output1.getvalue() == "installed pkg1 1.0.0\n"
    assert (tool_dir1 / "lib" / "node_modules" / "pkg1" / "package.json").is_file()
    assert (tool_dir1 / "bin" / "pkg1").is_symlink()
    assert not os.path.isabs(os.readlink(tool_dir1 / "bin" / "pkg1"))
    assert os.readlink(prefix1 / "bin" / "pkg1") == "../tools/pkg1/bin/pkg1"
    assert result.stdout == "pkg1 1.0.0\n"
    assert sorted(os.listdir(tool_dir1)) == ["bin", "lib"]
    assert sorted(os.listdir(prefix1 / "tools")) == ["pkg1"]

