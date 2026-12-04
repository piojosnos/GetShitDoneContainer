# --------------------------------------------------------------------------------
# Tests of the JAVA_HOME check
# --------------------------------------------------------------------------------

from helpers import load_shared_check

java_home = load_shared_check("130_java_home")


# --------------------------------------------------------------------------------
# JAVA_HOME
# --------------------------------------------------------------------------------

def test_java_home_is_the_jdk_in_the_tools_dir():
    passing_result = java_home.java_home_result({"JAVA_HOME": "/opt/sbx/tools/jdk"})
    failing_result = java_home.java_home_result({"JAVA_HOME": "/opt/java/openjdk"})

    assert passing_result.passed
    assert passing_result.detail == "JAVA_HOME=/opt/sbx/tools/jdk"
    assert not failing_result.passed
    assert failing_result.detail == "JAVA_HOME is '/opt/java/openjdk', expected '/opt/sbx/tools/jdk'"
