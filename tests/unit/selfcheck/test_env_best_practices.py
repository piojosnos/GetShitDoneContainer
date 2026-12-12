# --------------------------------------------------------------------------------
# Tests of the pin variables check
# --------------------------------------------------------------------------------

from helpers import load_shared_check

env_best_practices = load_shared_check("120_env_best_practices")


# --------------------------------------------------------------------------------
# Pin variables
# --------------------------------------------------------------------------------

def test_best_practices_env_passes_when_the_url_matches_the_pin(tmp_path):
    versions1 = tmp_path / "versions1"
    versions1.write_text("BEST_PRACTICES_REPO_URL=https://example.invalid/repo1.git\n")
    environment1 = {"BEST_PRACTICES_REPO_URL": "https://example.invalid/repo1.git"}

    assert env_best_practices.best_practices_env_result(versions1, environment1).passed


# --------------------------------------------------------------------------------

def test_best_practices_env_fails_naming_the_wrong_one(tmp_path):
    versions1 = tmp_path / "versions1"
    versions1.write_text("BEST_PRACTICES_REPO_URL=https://example.invalid/repo1.git\n")
    environment1 = {"BEST_PRACTICES_REPO_URL": "https://example.invalid/repo2.git"}

    result = env_best_practices.best_practices_env_result(versions1, environment1)

    assert not result.passed
    assert "BEST_PRACTICES_REPO_URL" in result.detail


# --------------------------------------------------------------------------------

def test_best_practices_env_fails_through_the_missing_pin_when_the_pin_is_absent(tmp_path):
    versions1 = tmp_path / "versions1"
    versions1.write_text("OTHER1=value1\n")

    result = env_best_practices.best_practices_env_result(versions1, {})

    assert not result.passed
    assert "BEST_PRACTICES_REPO_URL is not in" in result.detail
