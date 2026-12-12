# --------------------------------------------------------------------------------
# The directories and commands the image ships
# --------------------------------------------------------------------------------
# The roots of the base image, shared by the checks that walk them. Each agent
# keeps the roots it adds in its own library. The image puts this file in
# $SBX_PREFIX/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.layout import Layout

COMMAND_PREFIX = "sbx-"


# --------------------------------------------------------------------------------
# The launchers of the base image
# --------------------------------------------------------------------------------

def launcher_file_list(layout: Layout) -> list[Path]:
    return [
        layout.lib_dir / "sbx-selfcheck" / "sbx-selfcheck",
        layout.lib_dir / "sbx-init" / "sbx-init",
        layout.lib_dir / "sbx-install" / "sbx-install",
    ]


# --------------------------------------------------------------------------------
# The roots of the base image
# --------------------------------------------------------------------------------
# The prefix holds every file the base image ships: the commands, the libraries, the
# data, the tools and the agents directory sit under it.
# --------------------------------------------------------------------------------

def base_root_list(layout: Layout) -> list[Path]:
    return [layout.prefix_dir]
