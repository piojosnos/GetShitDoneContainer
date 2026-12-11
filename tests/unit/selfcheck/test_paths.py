# --------------------------------------------------------------------------------
# Tests of the sandbox paths
# --------------------------------------------------------------------------------

import paths


# --------------------------------------------------------------------------------
# State directory names
# --------------------------------------------------------------------------------

def test_state_dir_name_list_puts_the_base_dirs_first_and_keeps_each_name_once():
    assert paths.state_dir_name_list("cache/npm claude claude shell") == [
        "shell", "gh", "git", "cache/npm", "claude",
    ]
    assert paths.state_dir_name_list("") == ["shell", "gh", "git"]
