# --------------------------------------------------------------------------------
# Guard rules on the image build: what a build without options still needs
# --------------------------------------------------------------------------------

from guard_helpers import REPO_DIR, dockerfile_list, final_stage_instruction_list, line_list, relative_name

_PREFIX_ETC_DIR = "$SBX_PREFIX/etc"
_MANAGED_SETTINGS_COPY = "COPY claude/managed-settings.json /etc/claude-code/managed-settings.json"
_COMPILE_TEXT = "py_compile"


# --------------------------------------------------------------------------------
# Rule prefix_etc_exists_before_its_first_write: no optional step makes it
# --------------------------------------------------------------------------------
# The steps of the optional root certificate create $SBX_PREFIX/etc only when a
# certificate is given. A later step that writes there must find a directory that
# an unconditional step created, or a build without a certificate fails. The path
# is read with its quotes and braces removed, so every spelling counts.
# --------------------------------------------------------------------------------

def test_prefix_etc_exists_before_its_first_write():
    created = False
    problem_list = []

    for line_number, instruction in final_stage_instruction_list(REPO_DIR / "base" / "Dockerfile"):
        if _is_conditional_run(instruction):
            continue

        for command in _command_list(instruction):
            if _creates_prefix_etc(command):
                created = True
            elif not created and _writes_into_prefix_etc(command):
                problem_list.append(f"base/Dockerfile:{line_number}: writes into {_PREFIX_ETC_DIR} before it is created")

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# Rule our_code_reaches_the_image_only_through_the_installer: no COPY, no compile
# --------------------------------------------------------------------------------
# The installer's code list is the one place that says what lands where; a Dockerfile
# copy would be a second list. The managed settings are the one COPY left.
# --------------------------------------------------------------------------------

def test_our_code_reaches_the_image_only_through_the_installer():
    problem_list = []

    for dockerfile_path in dockerfile_list():
        for line_number, instruction in final_stage_instruction_list(dockerfile_path):
            if instruction.startswith("COPY ") and instruction != _MANAGED_SETTINGS_COPY:
                problem_list.append(f"{relative_name(dockerfile_path)}:{line_number}: {instruction}")

        for line_number, line in enumerate(line_list(dockerfile_path), start=1):
            if _COMPILE_TEXT in line:
                problem_list.append(f"{relative_name(dockerfile_path)}:{line_number}: {line}")

    assert not problem_list, "\n".join(problem_list)


# --------------------------------------------------------------------------------
# TDL
# --------------------------------------------------------------------------------

def _is_conditional_run(instruction: str) -> bool:
    if not instruction.startswith("RUN "):
        return False

    word_list = instruction.split()[1:]

    while word_list and word_list[0].startswith("--"):
        word_list = word_list[1:]

    return bool(word_list) and word_list[0] == "if"


# --------------------------------------------------------------------------------

def _command_list(instruction: str) -> list[str]:
    command_list = []

    plain_instruction = instruction.replace('"', "").replace("${SBX_PREFIX}", "$SBX_PREFIX")

    for command in plain_instruction.replace(";", "&&").split("&&"):
        word_list = command.split()

        if word_list[:1] == ["RUN"]:
            word_list = word_list[1:]

        command_list.append(" ".join(word_list))

    return command_list


# --------------------------------------------------------------------------------

def _writes_into_prefix_etc(command: str) -> bool:
    return f"> {_PREFIX_ETC_DIR}/" in command


# --------------------------------------------------------------------------------

def _creates_prefix_etc(command: str) -> bool:
    word_list = command.split()

    if word_list[:1] == ["COPY"]:
        return f" {_PREFIX_ETC_DIR}/" in command

    if word_list[:1] != ["mkdir"]:
        return False

    for word in word_list:
        if word == _PREFIX_ETC_DIR or word.startswith(f"{_PREFIX_ETC_DIR}/"):
            return True

    return False
