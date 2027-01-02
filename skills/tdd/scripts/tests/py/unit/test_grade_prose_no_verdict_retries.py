"""In-process cases for veri/grade_prose.py: a grader that gives no usable verdict is relaunched within the retries."""
import importlib

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_a_grader_reply_with_no_grades_block_is_retried_once_by_default_and_a_valid_second_reply_exits_0_2062(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":"I will Read the file."}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS — blue\\nVERDICT: PASS\\nEND GRADES"}\n'])
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, len(launched)) == (0, 2), (code, len(launched), err)


def test_with_two_retries_a_grader_that_never_writes_a_grades_block_is_launched_three_times_then_exits_2_with_the_same_message_2062(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":"I will Read the file."}\n')
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "2")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, len(launched), err.strip()) == (
        2, 3, "grade-prose.sh: no verdict obtained: the reply has no BEGIN GRADES block"), (code, len(launched), err)


def test_a_non_integer_no_verdict_retries_makes_grade_prose_exit_2_naming_the_variable_and_launch_no_grader_2071(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "abc")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, "VERI_NO_VERDICT_RETRIES" in err, "Traceback" in err, launched) == (2, True, False, []), (
        code, err, launched)


def test_a_negative_no_verdict_retries_makes_grade_prose_exit_2_naming_the_variable_and_launch_no_grader_2071(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "-1")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, "VERI_NO_VERDICT_RETRIES" in err, "Traceback" in err, launched) == (2, True, False, []), (
        code, err, launched)


def test_a_first_reply_whose_grades_block_names_one_requirement_id_twice_relaunches_the_grader_and_a_well_formed_second_reply_exits_0_2300(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - blue\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n'])
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, len(launched)) == (0, 2), (code, len(launched), err)


def test_a_first_reply_whose_grades_block_carries_a_grade_word_other_than_pass_or_fail_relaunches_the_grader_and_a_well_formed_second_reply_exits_0_2300(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: MAYBE - blue\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n'])
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, len(launched)) == (0, 2), (code, len(launched), err)


def test_a_first_reply_with_text_after_end_grades_relaunches_the_grader_and_a_well_formed_second_reply_exits_0_2300(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES\\nHope that helps."}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n'])
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, len(launched)) == (0, 2), (code, len(launched), err)


def test_with_two_retries_a_grader_whose_every_reply_names_one_requirement_id_twice_is_launched_three_times_then_exits_2_with_the_same_message_2300(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":'
            '"BEGIN GRADES\\nA1: PASS - blue\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n')
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "2")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    assert (code, len(launched), "GRADES block names requirement IDs repeated" in err and "A1" in err,
            "grading" in (events.read_text() if events.exists() else "")) == (2, 3, True, False), (
        code, len(launched), err)


def test_with_three_retries_a_well_formed_grades_block_grading_one_requirement_fail_launches_the_grader_once_for_the_full_list_and_exits_1_naming_it_2304(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        prompt = open(argv[-1], encoding="utf-8").read()
        launched.append(("A1" in prompt, "A2" in prompt))
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":'
            '"BEGIN GRADES\\nA1: PASS - blue\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n')
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "3")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    full = [launch for launch in launched if launch == (True, True)]
    others = [launch for launch in launched if launch != (True, True)]
    assert (code, len(full), set(others), out.strip()) == (1, 1, {(False, True)}, "A2: FAIL - not round"), (
        code, launched, out, err)
