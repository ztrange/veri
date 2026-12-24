"""In-process cases for veri/ci_wait_bound.py, how long wait-ci.sh waits."""
import importlib
import json

import pytest

LISTING = "gh run list --repo o/r --workflow CI --status %s --limit 5 --json databaseId,conclusion,startedAt,updatedAt"


@pytest.fixture
def bound():
    return importlib.import_module("veri.ci_wait_bound")


@pytest.fixture
def workflows(tmp_path, monkeypatch):
    """write(file, text) puts a workflow in the case's own working directory."""
    monkeypatch.chdir(tmp_path)

    def write(file, text="name: CI\non: [pull_request]\njobs: {}\n"):
        directory = tmp_path / ".github" / "workflows"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / file).write_text(text)

    return write


def runs(*seconds, first_id=1):
    return json.dumps([{"databaseId": first_id + i, "conclusion": "success", "startedAt": "2026-01-01T00:00:00Z",
                        "updatedAt": "2026-01-01T00:%02d:%02dZ" % divmod(s, 60)} for i, s in enumerate(seconds)])


def gh_lists(fake_processes, success, failure=(0, "[]", "")):
    return fake_processes.answers({LISTING % "success": success, LISTING % "failure": failure}, exact=True)


@pytest.mark.parametrize("text, value", [("", 0), (" 42 ", 42), ("-42", -42), ("010", 8), ("0x1f", 31), ("limit", 7)])
def test_arith_reads_a_word_as_the_shell_does(bound, text, value):
    assert bound.arith(text, {"limit": "7"}) == value


@pytest.mark.parametrize("text, error, message", [
    ("08", "ArithError", "value too great for base"),
    ("1.5", "ArithError", "syntax error: invalid arithmetic operator"),
    ("unset", None, "unset: unbound variable"),
])
def test_arith_refuses_a_word_the_shell_cannot_evaluate(bound, text, error, message):
    with pytest.raises(getattr(bound, error) if error else NameError, match=message):
        bound.arith(text, {})


def test_capped_keeps_the_text_up_to_the_cap_and_answers_the_cap_above_it(bound):
    assert [bound.capped(v, 600, {}) for v in ("599", "600", "601")] == ["599", "600", 600]


@pytest.mark.parametrize("ceiling, seconds", [(600, "540"), (1800, "1800"), (90, "90")])
def test_fall_back_bounds_the_wait_at_540_or_a_non_default_ceiling_and_says_why(bound, capsys, ceiling, seconds):
    assert bound.fall_back("no answer", ceiling) == seconds
    assert capsys.readouterr().err == "wait-ci.sh: no answer; bounding the wait at %s s\n" % seconds


def test_pull_request_workflow_name_is_the_one_triggered_on_pull_request(bound, workflows):
    workflows("push.yml", "name: Push\non: [push]\njobs: {}\n")
    workflows("checks.yml", "name: \"Checks\"\non: [pull_request]\njobs: {}\n")

    assert bound.pull_request_workflow_name() == "Checks"


@pytest.mark.parametrize("files, found", [([], r"0 workflows .*\(none\)"), (["a.yml", "b.yml"], "2 workflows")])
def test_pull_request_workflow_name_refuses_other_than_one_workflow(bound, workflows, files, found):
    for file in files:
        workflows(file)

    with pytest.raises(bound.WorkflowNotFound, match=found):
        bound.pull_request_workflow_name()


def test_ci_bound_is_twice_the_mean_of_the_last_runs_of_both_conclusions(bound, workflows, fake_processes):
    workflows("ci.yml")
    gh_lists(fake_processes, (0, runs(900, 100, 100, 100), ""), (0, runs(200, 300, first_id=5), ""))

    assert bound.ci_bound("o/r") == "320"


def test_ci_bound_lists_no_run_when_no_workflow_is_triggered_on_pull_request(bound, workflows, fake_processes, capsys):
    calls = fake_processes.answers({})

    assert bound.ci_bound("o/r", 1800) == "1800"
    assert calls.calls == []
    assert "no workflow is triggered on pull_request" in capsys.readouterr().err


@pytest.mark.parametrize("answer, said", [
    ((0, runs(100, 100, 100, 100), ""), "fewer than 5 success or failure runs of workflow CI found"),
    ((1, "", "HTTP 502\n"), "HTTP 502\nwait-ci.sh: gh run list could not answer"),
])
def test_ci_bound_falls_back_when_the_runs_cannot_bound_the_wait(bound, workflows, fake_processes, capsys, answer, said):
    workflows("ci.yml")
    gh_lists(fake_processes, answer)

    assert bound.ci_bound("o/r") == "540"
    assert said in capsys.readouterr().err


def test_ci_bound_raises_workflow_not_found_when_gh_knows_no_such_workflow(bound, workflows, fake_processes):
    workflows("ci.yml")
    gh_lists(fake_processes, (1, "", "could not find any workflows named CI\n"))

    with pytest.raises(bound.WorkflowNotFound, match="^could not find any workflows named CI$"):
        bound.ci_bound("o/r")


def test_wait_total_caps_a_given_total_at_the_ceiling_and_lists_no_run(bound, fake_processes):
    calls = fake_processes.answers({})

    assert [bound.wait_total("o/r", total, 600, "540") for total in ("60", "1500")] == ["60", 600]
    assert calls.calls == []


@pytest.mark.parametrize("set_ceiling, total", [(None, "800"), ("700", "700")])
def test_wait_total_caps_the_computed_bound_only_when_ci_ceiling_is_set(
        bound, workflows, fake_processes, monkeypatch, set_ceiling, total):
    if set_ceiling:
        monkeypatch.setenv("VERI_CI_CEILING", set_ceiling)
    workflows("ci.yml")
    gh_lists(fake_processes, (0, runs(400, 400, 400, 400, 400), ""))

    assert bound.wait_total("o/r", "", int(set_ceiling or 600), "540") == total


def test_wait_total_is_none_with_a_warning_when_the_workflow_cannot_be_looked_up(bound, workflows, fake_processes, capsys):
    workflows("a.yml")
    workflows("b.yml")
    fake_processes.answers({})

    assert bound.wait_total("o/r", "", 600, "540") is None
    assert capsys.readouterr().err.startswith(
        "wait-ci.sh: cannot find the pull_request workflow: 2 workflows are triggered on pull_request")


def test_wait_total_is_the_span_and_prints_the_traceback_when_ci_bound_crashes(bound, workflows, fake_processes, capsys):
    workflows("ci.yml")
    gh_lists(fake_processes, (0, "not json", ""))

    assert bound.wait_total("o/r", "", 600, "123") == "123"
    assert "Traceback (most recent call last)" in capsys.readouterr().err
