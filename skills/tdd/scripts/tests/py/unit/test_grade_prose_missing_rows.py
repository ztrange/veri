"""In-process cases for veri/grade_prose.py: the follow-up launch for the rows a reply left out."""
import importlib
import json

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_a_first_reply_leaving_out_one_requirement_id_is_followed_by_a_second_grader_launch_for_that_row_only_and_the_merged_passes_exit_0_2215(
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
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: FAIL - not blue\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: FAIL - not blue\\nVERDICT: REJECT\\nEND GRADES"}\n'])
    prompts = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        with open(argv[-1], encoding="utf-8") as f:
            prompts.append(f.read())
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    import json
    events = (tmp_path / ".tdd" / "events.jsonl")
    follow = prompts[1] if len(prompts) > 1 else ""
    assert (code, len(prompts), "painted a deep blue" in follow, "A2: The widget is round." in follow,
            "A1: The widget is blue." in follow or "A3: The widget is small." in follow,
            "PASS" in [json.loads(line).get("verdict")
                       for line in (events.read_text().splitlines() if events.exists() else [])]) == (
        0, 2, True, True, False, True), (code, len(prompts), err)


def test_a_follow_up_reply_leaving_the_missing_requirement_id_out_again_makes_grade_prose_exit_2_naming_it_after_two_launches_and_append_no_grading_event_2215(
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
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nVERDICT: PASS\\nEND GRADES"}\n'])
    empty = ('{"type":"result","subtype":"success","is_error":false,"result":'
             '"BEGIN GRADES\\nVERDICT: PASS\\nEND GRADES"}\n')
    launched = []

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        launched.append(argv)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, empty))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    assert (code, "missing" in err and "A2" in err, events.exists()) == (2, True, False), (code, err)


def test_a_first_reply_with_no_end_grades_leaving_out_a_requirement_id_is_followed_by_no_second_launch_and_exits_2_6537(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    replies = iter(['{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n'])
    launched = []

    def launch(line, **kwargs):
        launched.append(fake.argvs[-1])
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    assert (len(launched), code, "missing requirement IDs A2" in err, events.exists()) == (1, 2, True, False), (
        code, err)


def test_a_follow_up_reply_grading_the_missing_id_and_an_id_outside_its_list_keeps_the_merged_on_list_verdict_naming_the_off_list_id_3295(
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
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: PASS - ok\\nA9: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n'])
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
    assert (code, verdicts, "A9" in err, len(launched)) == (0, ["PASS"], True, 2), (code, err)


def test_a_fail_row_in_the_follow_up_reply_makes_the_merged_verdict_reject_with_that_row_printed_and_no_graded_line_2215(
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
                    '"BEGIN GRADES\\nA1: PASS - ok\\nA3: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n'])

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    import json
    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in events.read_text().splitlines()] if events.exists() else []
    assert (code, out.strip(), verdicts, (tmp_path / "GRADED").exists()) == (
        1, "A2: FAIL - not round", ["REJECT"], False), (code, out, err)


def test_a_fail_row_in_the_first_reply_makes_the_merged_verdict_reject_when_the_follow_up_passes_2215(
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
                    '"BEGIN GRADES\\nA1: FAIL - not blue\\nA3: PASS - ok\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: FAIL - not blue\\nVERDICT: REJECT\\nEND GRADES"}\n',
                    '{"type":"result","subtype":"success","is_error":false,"result":'
                    '"BEGIN GRADES\\nA1: FAIL - not blue\\nVERDICT: REJECT\\nEND GRADES"}\n'])

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(next(replies, ""))
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    import json
    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in events.read_text().splitlines()] if events.exists() else []
    assert (code, out.strip(), verdicts, (tmp_path / "GRADED").exists()) == (
        1, "A1: FAIL - not blue", ["REJECT"], False), (code, out, err)


def test_a_401_row_unit_whose_relaunch_spends_the_retries_and_omits_a_contiguous_run_is_asked_for_those_rows_only_and_exits_0_with_pass_3091(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    import re
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    ids = ["R%d" % n for n in range(1, 402)]
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        + "".join("| %s | Row %s holds. | because |\n" % (i, i) for i in ids))
    (tmp_path / ".tdd").mkdir()
    skipped = ids[77:99]
    calls = []

    def reply(lines):
        body = "BEGIN GRADES\n" + "".join(line + "\n" for line in lines) + "VERDICT: PASS\nEND GRADES"
        return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": body}) + "\n"

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        with open(argv[-1], encoding="utf-8") as f:
            asked = re.findall(r"^(R\d+): Row ", f.read(), re.M)
        calls.append(asked)
        if len(calls) == 1:
            out = reply(["%s: PASS - ok" % i for i in ids] + ["R1: PASS - ok"])
        elif len(calls) == 2:
            out = reply(["%s: PASS - ok" % i for i in ids if i not in skipped])
        else:
            out = reply(["%s: PASS - ok" % i for i in asked])
        (tmp_path / ".tdd" / "grade-prose.log").write_text(out)
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    events = tmp_path / ".tdd" / "events.jsonl"
    verdicts = [json.loads(line).get("verdict") for line in (events.read_text().splitlines() if events.exists() else [])]
    follow_ups = sorted(i for asked in calls[2:] for i in asked)
    assert (code, "PASS" in verdicts, follow_ups) == (0, True, sorted(skipped)), (code, err[:200])


def test_a_missing_rows_follow_up_after_the_relaunches_are_spent_that_still_leaves_rows_ungraded_exits_2_naming_them_and_saying_the_follow_up_was_tried_3091(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    import re
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    ids = ["R%d" % n for n in range(1, 31)]
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        + "".join("| %s | Row %s holds. | because |\n" % (i, i) for i in ids))
    (tmp_path / ".tdd").mkdir()
    skipped = ids[10:14]
    calls = []

    def reply(lines):
        body = "BEGIN GRADES\n" + "".join(line + "\n" for line in lines) + "VERDICT: PASS\nEND GRADES"
        return json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": body}) + "\n"

    def launch(line, **kwargs):
        argv = fake.argvs[-1]
        with open(argv[-1], encoding="utf-8") as f:
            asked = re.findall(r"^(R\d+): Row ", f.read(), re.M)
        calls.append(asked)
        if len(calls) == 1:
            out = reply(["%s: PASS - ok" % i for i in ids] + ["R1: PASS - ok"])
        elif len(calls) == 2:
            out = reply(["%s: PASS - ok" % i for i in ids if i not in skipped])
        else:
            out = reply([])
        (tmp_path / ".tdd" / "grade-prose.log").write_text(out)
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake = fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    assert (code, all(i in err for i in skipped), "follow-up" in err and "tried" in err) == (2, True, True), (code, err)
