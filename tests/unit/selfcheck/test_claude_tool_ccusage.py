# --------------------------------------------------------------------------------
# Tests of the ccusage check
# --------------------------------------------------------------------------------

from helpers import run_check_entry


# --------------------------------------------------------------------------------
# Tool ccusage
# --------------------------------------------------------------------------------

def test_the_check_runs_and_reports_on_ccusage_whatever_the_image_state(tmp_path):
    output = run_check_entry("claude", "020_tool_ccusage", tmp_path)

    assert "ccusage" in output.lower()
