"""Cases for grade-prose.sh that start a real process: the prompt and the command the grader leaf receives."""
import json
import os
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from grade_prose_process_support import PROSE, REQUIREMENTS, SCRIPTS, STUB


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_whole_file_unit_sends_the_stub_claude_the_unit_text_and_every_requirement_id_and_text(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert [PROSE in received, "A1" in received, "The widget is blue." in received,
            "A2" in received, "The widget never hums." in received] == [True] * 5, received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_prompt_sent_to_the_stub_claude_contains_no_text_from_any_why_cell(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("| because |", "| zebra-rationale-%s |", 1)
                                              .replace("| because |", "| quokka-rationale |") % "one")
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["The widget never hums." in received, "zebra-rationale" in received, "quokka-rationale" in received] \
        == [True, False, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh, in a git repo with history")
def test_a_unit_graded_in_a_repo_with_history_gets_a_prompt_carrying_no_diff_and_no_commit_message(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text("The widget was painted green-old-wording.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    for argv in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "quokka-commit-message"]):
        subprocess.run(["git", *argv], cwd=tmp_path, env=env, check=True, capture_output=True)
    (tmp_path / "guide" / "unit.md").write_text(PROSE)

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={**env, "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert [PROSE in received, "quokka-commit-message" in received, "green-old-wording" in received,
            "diff --git" in received] == [True, False, False, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_section_unit_sends_only_that_sections_text_from_its_heading_to_the_next_heading_of_the_same_level(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(
        "# Title\nintro-line-zebra\n## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n"
        "## Sound\nsound-line-quokka\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md#Colour"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md#Colour"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n" in received,
            "intro-line-zebra" in received, "sound-line-quokka" in received] == [True, False, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_section_units_text_ends_at_the_next_heading_of_higher_level_as_well_as_the_same_level(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(
        "# Title\n## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n"
        "# Appendix\nappendix-line-zebra\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md#Colour"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md#Colour"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["## Colour\nThe widget is painted a deep blue.\nIt stays silent.\n" in received,
            "appendix-line-zebra" in received] == [True, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_line_starting_with_hash_inside_a_fenced_code_block_never_starts_or_ends_a_section(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(
        "## Colour\nThe widget is painted a deep blue.\n```sh\n# comment-line-zebra\npaint --blue\n```\n"
        "It stays silent.\n## Sound\nsound-line-quokka\n")
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## guide/unit.md#Colour"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md#Colour"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert ["# comment-line-zebra\npaint --blue\n```\nIt stays silent.\n" in received,
            "sound-line-quokka" in received] == [True, False], received


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_grader_leaf_is_launched_under_a_leaf_role_distinct_from_every_develop_revise_and_verify_role(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    launches = [json.loads(line) for line in events.read_text().splitlines() if '"event": "launch"' in line] \
        if events.exists() else []
    assert [launch["actor"] for launch in launches] == ["grader"], launches


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_stub_claude_receives_model_from_grader_conf_and_veri_model_and_verifier_model_do_not_change_it(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"
    conf = SCRIPTS.parents[0] / "grader.conf"
    lines = [line.strip() for line in conf.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")] \
        if conf.exists() else []
    committed = lines[0].split("=", 1)[-1].strip().strip("'\"") if lines else ""

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record),
                                             "VERI_MODEL": "env-model-zebra", "VERI_MODEL_VERIFIER": "env-model-quokka"})

    args = (record.read_text() if record.exists() else "").splitlines()
    given = args[args.index("--model") + 1] if "--model" in args else None
    assert committed and given == committed, (given, committed)


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_the_command_the_stub_claude_receives_carries_the_same_tool_limits_a_verify_leafs_does(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    args = (record.read_text() if record.exists() else "").splitlines()
    settings = json.loads(args[args.index("--settings") + 1]) if "--settings" in args else None
    assert ["--disable-slash-commands" in args, "--strict-mcp-config" in args,
            args[args.index("--mcp-config") + 1] if "--mcp-config" in args else None,
            settings and settings["autoMemoryEnabled"]] == [True, True, '{"mcpServers": {}}', False], args


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_the_grader_leaf_is_launched_with_no_tools_the_stub_claude_receives_tools_with_an_empty_value(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    argv = (record.read_text() if record.exists() else "").split("\n")
    following = argv[argv.index("--tools") + 1] if "--tools" in argv else None
    assert following == "", ("--tools" in argv, following, argv[:30])


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_1874_the_stub_claude_receives_grader_conf_model_when_veri_model_grader_is_set_in_the_environment(tmp_path):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS)
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"
    conf = SCRIPTS.parents[0] / "grader.conf"
    lines = [line.strip() for line in conf.read_text().splitlines() if line.strip() and not line.lstrip().startswith("#")] \
        if conf.exists() else []
    committed = lines[0].split("=", 1)[-1].strip().strip("'\"") if lines else ""

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "guide/unit.md"], cwd=tmp_path,
                   capture_output=True, env={"VERI_HOME": os.environ["VERI_HOME"],
                                             "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                             "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record),
                                             "VERI_MODEL_GRADER": "env-model-narwhal"})

    args = (record.read_text() if record.exists() else "").splitlines()
    given = args[args.index("--model") + 1] if "--model" in args else None
    assert committed and given == committed, (given, committed)
