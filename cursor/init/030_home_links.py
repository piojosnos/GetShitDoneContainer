# --------------------------------------------------------------------------------
# Step: link the home into the agent config directory
# --------------------------------------------------------------------------------
# The image copies this file to <prefix>/etc/init.d/cursor/; the runner sorts it in
# by file name.
# --------------------------------------------------------------------------------

from agent_steps import home_links_step_list
from cursor_shared import AGENT


# --------------------------------------------------------------------------------
# Step entries
# --------------------------------------------------------------------------------

STEP_LIST = home_links_step_list(AGENT)
