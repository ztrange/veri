"""In-process cases for veri/grade_prose.py: a grader stopped by a safeguard is launched once and named so."""
import importlib

import pytest


@pytest.fixture
def grade_prose():
    return importlib.import_module("veri.grade_prose")


def test_5439_a_grader_stream_carrying_a_safeguard_stop_notice_and_no_grades_block_makes_grade_prose_exit_2_naming_the_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()

    def launch(line, **kwargs):
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"system","subtype":"informational","level":"notice","content":'
            '"Sonnet 5.5\'s safeguards stopped the response above · continuing once with that noted"}\n'
            '{"type":"result","subtype":"success","is_error":false,"result":"A1: PASS — blue"}\n')
        return (0, "", "")

    monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)

    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)

    named = any(line.startswith("grade-prose.sh: safeguard stop:") for line in err.splitlines())
    assert (code, named, "the reply has no BEGIN GRADES block" in err) == (2, True, False), (code, err)


def _grade_through_a_stream(tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream, retries=None,
                            exit_code=0):
    """Run grade-prose.sh on a one-row unit whose stub grader leaves `stream` as its log and exits `exit_code`;
    return (code, err, launches)."""
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        launched.append(line)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(stream)
        return (exit_code, "", "")

    if retries is None:
        monkeypatch.delenv("VERI_NO_VERDICT_RETRIES", raising=False)
    else:
        monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", retries)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)
    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)
    return code, err, launched


def test_5439_a_grader_stream_carrying_a_safety_classifier_stop_and_no_grades_block_makes_grade_prose_exit_2_naming_the_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    stream = ('{"type":"system","subtype":"informational","level":"notice","content":'
              '"This turn was stopped by a safety classifier"}\n'
              '{"type":"result","subtype":"success","is_error":false,"result":"A1: PASS — blue"}\n')

    code, err, launched = _grade_through_a_stream(tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream)

    named = any(line.startswith("grade-prose.sh: safeguard stop:") for line in err.splitlines())
    assert (code, named, "the reply has no BEGIN GRADES block" in err) == (2, True, False), (code, err)


def test_5439_a_grader_stream_carrying_a_reasoning_extraction_error_and_no_grades_block_makes_grade_prose_exit_2_naming_the_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    stream = ('{"type":"result","subtype":"error_during_execution","is_error":true,"result":'
              '"API Error: 400 Sonnet 5.5\'s safeguards flagged this message [reasoning_extraction]"}\n')

    code, err, launched = _grade_through_a_stream(tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream)

    named = any(line.startswith("grade-prose.sh: safeguard stop:") for line in err.splitlines())
    assert (code, named, "the reply has no BEGIN GRADES block" in err) == (2, True, False), (code, err)


def test_5439_with_three_retries_a_grader_stream_carrying_a_safeguard_stop_and_no_grades_block_is_launched_once(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes):
    stream = ('{"type":"system","subtype":"informational","level":"notice","content":'
              '"Sonnet 5.5\'s safeguards stopped the response above"}\n')

    code, err, launched = _grade_through_a_stream(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream, retries="3")

    assert (code, len(launched)) == (2, 1), (code, len(launched), err)


# The shapes #5387's stopped grader left in .tdd/grade-prose.log, whose supervised leaf exited 1.
_NOTICE = ('{"type":"system","subtype":"informational","level":"notice","content":'
           '"Sonnet 5.5\'s safeguards stopped the response above \u00b7 continuing once with that noted"}\n')


_CLASSIFIER = ('{"type":"user","message":{"role":"user","content":[{"type":"text","text":"Your response above was '
               'stopped by a safety classifier \u2014 this is not a tool or API error."}]}}\n')


_REFUSAL = ('{"type":"system","subtype":"model_refusal_no_fallback","original_model":"claude-sonnet-5-5",'
            '"api_refusal_category":"reasoning_extraction"}\n'
            '{"type":"result","subtype":"success","is_error":true,"stop_reason":"refusal","total_cost_usd":0.63,'
            '"result":"API Error: Sonnet 5.5\'s safeguards flagged this message.\\n\\nDetails: `[reasoning_extraction]`"}\n'
            '\nAPI Error: Sonnet 5.5\'s safeguards flagged this message.\n\nDetails: `[reasoning_extraction]`\n')


@pytest.mark.parametrize("stream", [_REFUSAL, _CLASSIFIER, _NOTICE], ids=["reasoning-extraction", "classifier", "notice"])
def test_5439_a_safeguard_stopped_grader_leaf_that_exits_non_zero_is_launched_once_and_named_a_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream):
    code, err, launched = _grade_through_a_stream(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream, retries="3", exit_code=1)

    named = any(line.startswith("grade-prose.sh: safeguard stop:") for line in err.splitlines())
    assert (code, len(launched), named, "exited non-zero" in err) == (2, 1, True, False), (code, len(launched), err)


def _follow_up_through_a_safeguard_stop(tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, first, stream):
    """Run grade-prose.sh on a two-row unit: the first grader leaves `first`, every later launch leaves `stream` and
    exits 1; VERI_NO_VERDICT_RETRIES=3. Return (code, err, launches)."""
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A1 | The widget is blue. | because |\n| A2 | The widget is round. | because |\n")
    (tmp_path / ".tdd").mkdir()
    launched = []

    def launch(line, **kwargs):
        launched.append(line)
        (tmp_path / ".tdd" / "grade-prose.log").write_text(first if len(launched) == 1 else stream)
        return (0, "", "") if len(launched) == 1 else (1, "", "")

    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "3")
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    fake_processes.answers({}, default=launch)
    code, out, err = run_cli(grade_prose, ["REQUIREMENTS.md", "unit.md"], cwd=tmp_path)
    return code, err, launched


@pytest.mark.parametrize("stream", [_REFUSAL, _CLASSIFIER, _NOTICE], ids=["reasoning-extraction", "classifier", "notice"])
def test_5439_a_safeguard_stopped_failed_rows_re_grade_is_launched_once_and_named_a_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream):
    first = ('{"type":"result","subtype":"success","is_error":false,"result":'
             '"BEGIN GRADES\\nA1: PASS - ok\\nA2: FAIL - not round\\nVERDICT: REJECT\\nEND GRADES"}\n')

    code, err, launched = _follow_up_through_a_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, first, stream)

    named = any(line.startswith("grade-prose.sh: safeguard stop:") for line in err.splitlines())
    assert (code, len(launched), named, "no verdict obtained" in err) == (2, 2, True, False), (code, len(launched), err)


@pytest.mark.parametrize("stream", [_REFUSAL, _CLASSIFIER, _NOTICE], ids=["reasoning-extraction", "classifier", "notice"])
def test_5439_a_safeguard_stopped_missing_rows_follow_up_is_launched_once_and_named_a_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, stream):
    first = ('{"type":"result","subtype":"success","is_error":false,"result":'
             '"BEGIN GRADES\\nA1: PASS - ok\\nVERDICT: PASS\\nEND GRADES"}\n')

    code, err, launched = _follow_up_through_a_safeguard_stop(
        tmp_path, monkeypatch, run_cli, grade_prose, fake_processes, first, stream)

    named = any(line.startswith("grade-prose.sh: safeguard stop:") for line in err.splitlines())
    assert (code, len(launched), named, "no verdict obtained" in err) == (2, 2, True, False), (code, len(launched), err)
