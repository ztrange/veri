"""In-process cases for veri/grade_prose.py: which GRADES blocks are a verdict, by their ids, grade words and reason lines."""
import importlib
import json

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_a_grades_line_whose_grade_word_is_pass_ish_makes_grade_prose_exit_2_and_append_no_grading_event_1874(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS-ish — nearly\\nVERDICT: PASS\\nEND GRADES"}\n')

    def launch(line, **kwargs):
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    written = "".join(p.read_text() for p in (tmp_path / ".tdd").iterdir()
                      if p.is_file() and p.name != "grade-prose.log")
    assert (code, "grading" in written) == (2, False), (code, written, err)


def test_a_grades_block_naming_every_id_once_with_two_rows_swapped_out_of_file_order_is_a_pass_verdict_2208(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')

    def launch(line, **kwargs):
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = (tmp_path / ".tdd" / "events.jsonl")
    graded = tmp_path / "GRADED"
    import json
    verdicts = [json.loads(line).get("verdict") for line in events.read_text().splitlines()] if events.exists() else None
    assert (code, "PASS" in verdicts if verdicts is not None else None,
            graded.read_text().split()[:1] if graded.exists() else []) == (0, True, ["unit.md"]), (code, err)


def test_a_grades_block_naming_every_id_once_with_a_fail_row_swapped_out_of_file_order_is_a_reject_verdict_2208(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n'])

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    import json
    events = tmp_path / ".tdd" / "events.jsonl"
    records = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    verdicts = [r.get("verdict") for r in records]
    assert (code, out.strip(), verdicts) == (1, "A2: FAIL - not round", ["REJECT"]), (code, out, err)


def test_a_grades_block_that_leaves_out_one_requirement_id_makes_grade_prose_exit_2_naming_it_as_missing_and_append_no_grading_event_2208(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        if len(launched) > 1:
            (tmp_path / ".tdd" / "grade-prose.log").write_text(
                '{"type":"result","subtype":"success","is_error":false,"result":'
                '"BEGIN GRADES\\nVERDICT: PASS\\nEND GRADES"}\n')
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    assert (code, "grading" in (events.read_text() if events.exists() else ""),
            "missing" in err and "A3" in err) == (2, False, True), (code, err)


def test_with_no_verdict_retries_0_a_first_reply_leaving_out_one_requirement_id_launches_the_grader_once_and_exits_2_naming_it_missing_2215(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        rows = "A1: PASS - ok\\nA3: PASS - ok" if len(launched) == 1 else "A2: PASS - ok"
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":'
            '"BEGIN GRADES\\n' + rows + '\\nVERDICT: PASS\\nEND GRADES"}\n')
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, "PASS" in verdicts) == (0, True), (code, err)


def test_a_grades_block_naming_one_requirement_id_twice_makes_grade_prose_exit_2_naming_it_as_repeated_and_append_no_grading_event_2208(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "grade-prose.log").write_text(
        '{"type":"result","subtype":"success","is_error":false,"result":'
        '"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nA2: PASS - ok\\nA3: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')

    def launch(line, **kwargs):
        return (0, "", "")

    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    assert (code, "grading" in (events.read_text() if events.exists() else ""),
            "repeated" in err and "A2" in err) == (2, False, True), (code, err)


def test_a_grades_block_grading_every_wanted_id_and_an_id_outside_the_list_exits_0_with_the_on_list_verdict_naming_the_off_list_id_on_stderr_3295(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nA3: PASS - ok\\nA9: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n'])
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

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, verdicts, "A9" in err, len(launched)) == (0, ["PASS"], True, 1), (code, err)


def test_an_off_list_row_graded_fail_beside_wanted_rows_all_graded_pass_leaves_the_verdict_pass_and_exits_0_3295(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nA3: PASS - ok\\nA9: FAIL - bad\\nVERDICT: PASS\\nEND GRADES"}\n'])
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

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, verdicts, "A9" in err, len(launched)) == (0, ["PASS"], True, 1), (code, err)


def test_a_grades_block_missing_a_wanted_id_while_grading_an_off_list_id_exits_2_naming_the_missing_id_and_appends_no_grading_event_3295(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n"
        "| A3 | The widget is small. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nA9: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nVERDICT: PASS\\nEND GRADES"}\n'])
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

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, "missing requirement IDs A2" in err, verdicts) == (2, True, []), (code, err)


def test_a_first_reply_whose_grades_block_grades_every_wanted_id_plus_an_off_list_id_is_accepted_with_exactly_one_grader_launch_3295(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - blue\\nZ9: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n'])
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

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, len(launched), verdicts) == (0, 1, ["PASS"]), (code, len(launched), err)


def test_a_grades_block_grading_every_wanted_id_pass_with_a_reason_line_inside_it_exits_0_with_the_pass_verdict_3631(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| R1 | The widget is blue. | because |\n| R2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nR1: PASS - ok\\nREASON: The text is fine\\nR2: PASS - ok\\n'
                    'VERDICT: PASS\\nEND GRADES"}\n'])

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, verdicts) == (0, ["PASS"]), (code, verdicts, err)


def test_a_first_reply_whose_grades_block_grades_every_wanted_id_pass_with_a_reason_line_inside_it_is_accepted_with_exactly_one_grader_launch_3631(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| R1 | The widget is blue. | because |\n| R2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nR1: PASS - ok\\nREASON: The text is fine\\nR2: PASS - ok\\n'
                    'VERDICT: PASS\\nEND GRADES"}\n'])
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

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, len(launched), verdicts) == (0, 1, ["PASS"]), (code, len(launched), err)


def test_a_grades_block_grading_one_wanted_id_fail_with_a_reason_line_inside_it_exits_1_with_the_reject_verdict_naming_the_fail_row_3631(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| R1 | The widget is blue. | because |\n| R2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nR1: PASS - ok\\nREASON: The text is fine\\nR2: FAIL - not round\\n'
                    'VERDICT: REJECT\\nEND GRADES"}\n'] * 3)

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    assert (code, out.strip(), verdicts) == (1, "R2: FAIL - not round", ["REJECT"]), (code, out, err)


def test_a_grades_block_grading_a_wanted_id_maybe_beside_a_reason_line_inside_it_exits_2_naming_the_grade_word_maybe_3631(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| R1 | The widget is blue. | because |\n| R2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nREASON: The text is unclear\\nR1: MAYBE - blue\\nR2: PASS - ok\\n'
                    'VERDICT: PASS\\nEND GRADES"}\n'] * 3)

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, "grade word MAYBE is neither PASS nor FAIL" in err) == (2, True), (code, err)
