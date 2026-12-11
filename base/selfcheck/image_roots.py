# --------------------------------------------------------------------------------
# The directories and commands the image ships
# --------------------------------------------------------------------------------
# The roots of the base image, shared by the checks that walk them. Each agent
# keeps the roots it adds in its own library. The image puts this file in
# /usr/local/lib/sbx-selfcheck/.
# --------------------------------------------------------------------------------

from pathlib import Path

from sbx_core.layout import Layout

COMMAND_PREFIX = "sbx-"


# --------------------------------------------------------------------------------
# The directories and launchers of the base image
# --------------------------------------------------------------------------------

def base_dir_list(layout: Layout) -> list[Path]:
    return [
        layout.lib_dir / "sbx-core",
        layout.lib_dir / "sbx-agents",
        layout.lib_dir / "sbx-install",
        layout.lib_dir / "sbx-init",
        layout.lib_dir / "sbx-selfcheck",
        layout.etc_dir,
        layout.prefix_dir,
    ]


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
# The sbx commands are roots of their own because /usr/local/bin also holds the
# tools of the toolchains.
# --------------------------------------------------------------------------------

def sbx_command_list(command_dir: Path) -> list[Path]:
    return sorted(command_dir.glob(COMMAND_PREFIX + "*"))


# --------------------------------------------------------------------------------

def base_root_list(layout: Layout) -> list[Path]:
    return base_dir_list(layout) + sbx_command_list(layout.command_dir)
