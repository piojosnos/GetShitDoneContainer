# --------------------------------------------------------------------------------
# The description of an agent: the values its checks and steps differ by
# --------------------------------------------------------------------------------
# Data only: the paths come from a layout when a step or check runs, so building
# a description reads no environment variable. The image puts this file in
# /usr/local/lib/sbx-core/sbx_core/, so both launchers reach it through the core.
# --------------------------------------------------------------------------------

from dataclasses import dataclass
from pathlib import Path

from sbx_core.layout import Layout

# An empty list would make its checks pass without looking at anything.
_REQUIRED_LIST_FIELD_LIST = [
    "home_link_name_list",
    "environment_name_list",
    "image_root_list",
    "versions_field_list",
]


# --------------------------------------------------------------------------------
# What differs between the agents
# --------------------------------------------------------------------------------

@dataclass(frozen=True)
class AgentDescription:
    name: str
    home_link_name_list: list[str]
    login_file_name: str
    login_hint: str
    environment_name_list: list[str]
    image_root_list: list[Path]
    versions_field_list: list[tuple[str, str]]
    gsd_agent_option: str

    def __post_init__(self) -> None:
        for field_name in _REQUIRED_LIST_FIELD_LIST:
            if not getattr(self, field_name):
                raise ValueError(f"agent {self.name}: {field_name} is empty")

        login_path = Path(self.login_file_name)

        if login_path.is_absolute() or ".." in login_path.parts:
            raise ValueError(f"agent {self.name}: login_file_name {self.login_file_name!r} is not inside the config dir")

    # --------------------------------------------------------------------------------

    def config_dir(self, layout: Layout) -> Path:
        return layout.agent_config_dir(self.name)

    # --------------------------------------------------------------------------------

    def home_link_list(self, layout: Layout) -> list[Path]:
        home_link_list = []

        for home_link_name in self.home_link_name_list:
            home_link_list.append(layout.home_dir / home_link_name)

        return home_link_list

    # --------------------------------------------------------------------------------

    def login_file(self, layout: Layout) -> Path:
        return self.config_dir(layout) / self.login_file_name
