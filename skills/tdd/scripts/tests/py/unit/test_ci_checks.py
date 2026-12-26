"""In-process cases for veri/ci_checks.py, what a head's checks say."""
import importlib
import json

import pytest

SHA = "abc123" * 6 + "abc1"
PULL = "gh api repos/o/r/pulls/1"
PAGES = f"gh api repos/o/r/commits/{SHA}/check-runs?per_page=100&page="
STATUS = f"gh api repos/o/r/commits/{SHA}/status"
RERUN_AT = 1763300000


@pytest.fixture
def checks(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return importlib.import_module("veri.ci_checks")


def run(name, conclusion, status="completed", **fields):
    return dict(name=name, status=status, conclusion=conclusion, **fields)


def docs(runs, *states):
    return [{"check_runs": runs}, {"statuses": [{"state": s} for s in states]}]


def rerun_of(tmp_path, run_id):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"ts": RERUN_AT, "event": "ci-rerun", "head": SHA, "run": run_id}) + "\n")


def of_run(name, run_id, conclusion, completed_at):
    return run(name, conclusion, completed_at=completed_at,
               details_url="https://github.com/o/r/actions/runs/%s/job/1" % run_id)


def test_pr_head_answers_the_pulls_mergeability_head_and_draft_flag(checks, fake_processes):
    fake_processes.answers({PULL: (0, json.dumps({"mergeable": False, "draft": True, "head": {"sha": SHA}}), "")},
                           exact=True)

    assert checks.pr_head("o/r", "1") == (False, SHA, True)


def test_pr_head_of_an_unreadable_pull_writes_ghs_stderr_and_hands_it_to_on_limit(checks, fake_processes, capsys):
    fake_processes.answers({PULL: (1, "", "HTTP 502\n")}, exact=True)
    limited = []

    answer = checks.pr_head("o/r", "1", on_limit=lambda *args: limited.append(args))

    assert answer == (None, "", False)
    assert limited == [("HTTP 502\n", False)]
    assert capsys.readouterr().err == "HTTP 502\n"


def test_pr_head_raises_on_a_pull_with_no_head_sha_key(checks, fake_processes):
    fake_processes.answers({PULL: (0, json.dumps({"head": {}}), "")}, exact=True)

    with pytest.raises(KeyError, match="head.sha"):
        checks.pr_head("o/r", "1")


def test_since_rerun_keeps_every_check_run_with_no_rerun_of_the_head(checks, tmp_path):
    rerun_of(tmp_path, "9")
    journal = tmp_path / ".tdd" / "events.jsonl"
    journal.write_text(journal.read_text().replace(SHA, "f" * 40))
    runs = [of_run("gates", "9", "failure", "2000-01-01T00:00:00Z")]

    assert checks.since_rerun(SHA, runs) == (runs, False)


def test_since_rerun_drops_only_the_re_runs_checks_completed_before_it(checks, tmp_path):
    rerun_of(tmp_path, "9")
    old = of_run("gates", "9", "failure", "2000-01-01T00:00:00Z")
    new = of_run("gates", "9", "success", "2100-01-01T00:00:00Z")
    other = of_run("lint", "8", "failure", "2000-01-01T00:00:00Z")

    assert checks.since_rerun(SHA, [old, new, other]) == ([new, other], False)
    assert checks.since_rerun(SHA, [old, other]) == ([other], True)


def test_since_rerun_reads_the_journal_of_the_run_directory_RUN(checks, tmp_path, monkeypatch):
    rerun_of(tmp_path, "9")
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")
    monkeypatch.setattr(checks, "RUN", str(tmp_path))

    assert checks.since_rerun(SHA, [of_run("gates", "9", "failure", "2000-01-01T00:00:00Z")]) == ([], True)


@pytest.mark.parametrize("runs, states, answer", [
    ([], (), ("none", "", False)),
    ([run("a", "success"), run("b", "neutral")], ("success",), ("green", "", False)),
    ([run("a", "skipped")], (), ("skipped", "", False)),
    ([run("a", None, "queued")], (), ("pending", "", True)),
    ([run("a", None, "queued"), run("b", None, "in_progress")], (), ("pending", "", False)),
    ([run("a", "failure"), run("b", "cancelled")], (), ("red", "a,b", False)),
    ([run("a", "success")], ("error",), ("red", "", False)),
])
def test_classify_checks_reads_the_check_runs_and_statuses_to_a_state(checks, runs, states, answer):
    assert checks.classify_checks(SHA, docs(runs, *states), None) == answer


def test_classify_checks_adds_the_cancelled_runs_of_a_cancelled_only_head_to_the_callers_list(checks):
    cancelled = []
    stopped = run("b", "cancelled")

    answer = checks.classify_checks(SHA, docs([run("a", "success"), stopped]), cancelled)

    assert answer == ("cancelled", "b", False)
    assert cancelled == [stopped]


def test_classify_checks_reads_a_head_the_rerun_filter_emptied_as_pending(checks, tmp_path):
    rerun_of(tmp_path, "9")

    answer = checks.classify_checks(SHA, docs([of_run("gates", "9", "failure", "2000-01-01T00:00:00Z")]), None)

    assert answer == ("pending", "", False)


def test_sha_state_reads_the_check_run_pages_and_the_status_of_the_sha(checks, fake_processes):
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [run("a", "success")] * 100}), ""),
        PAGES + "2": (0, json.dumps({"check_runs": []}), ""),
        STATUS: (0, json.dumps({"statuses": [{"state": "failure"}]}), ""),
    }, exact=True)

    assert checks.sha_state("o/r", SHA) == ("red", "", False)


def test_sha_state_raises_no_answer_and_calls_on_limit_when_the_check_runs_cannot_be_read(checks, fake_processes):
    fake_processes.answers({PAGES + "1": (1, "", "HTTP 502\n")}, exact=True)
    limited = []

    with pytest.raises(checks.NoAnswer):
        checks.sha_state("o/r", SHA, on_limit=limited.append)

    assert limited == ["HTTP 502\n"]


@pytest.mark.parametrize("stderr, kind", [("HTTP 404\n", "permanent"), ("HTTP 403\n", ""), ("HTTP 429\n", ""),
                                          ("HTTP 502\n", "")])
def test_sha_state_marks_a_refused_status_read_permanent_only_for_a_4xx_but_403_and_429(
        checks, fake_processes, capsys, stderr, kind):
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": []}), ""),
        STATUS: (1, "", stderr),
    }, exact=True)
    limited = []

    with pytest.raises(checks.NoAnswer) as refused:
        checks.sha_state("o/r", SHA, on_limit=limited.append)

    assert refused.value.answer == kind
    assert limited == [stderr]
    assert capsys.readouterr().err == stderr


def test_sha_state_answers_unstarted_with_their_names_on_a_head_whose_only_failures_github_never_started_issue_6365(
        checks, fake_processes):
    annotation = [{"message": "The job was not started because an Actions budget is preventing further use."}]
    never_started = [run(name, "failure", id=number, output={"annotations_count": 1})
                     for number, name in ((7, "e2e"), (8, "lint"))]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [run("unit", "success", id=6)] + never_started}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(annotation), ""),
        "gh api repos/o/r/check-runs/8/annotations": (0, json.dumps(annotation), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("unstarted", "e2e,lint")


def test_sha_state_stays_red_on_a_failure_whose_annotations_do_not_say_github_never_started_it_issue_6365(
        checks, fake_processes):
    annotation = [{"message": "Process completed with exit code 1."}]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [run("unit", "failure", id=7, output={"annotations_count": 1})]}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(annotation), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("red", "unit")


def test_sha_state_stays_red_naming_every_check_when_a_never_started_one_sits_beside_a_failed_one_issue_6365(
        checks, fake_processes):
    never_started = [{"message": "The job was not started because an Actions budget is preventing further use."}]
    failed = [{"message": "Process completed with exit code 1."}]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [
            run(name, "failure", id=number, output={"annotations_count": 1})
            for number, name in ((7, "e2e"), (8, "unit"))]}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(never_started), ""),
        "gh api repos/o/r/check-runs/8/annotations": (0, json.dumps(failed), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("red", "e2e,unit")


def test_sha_state_stays_red_on_a_never_started_check_beside_a_failure_commit_status_issue_6365(
        checks, fake_processes):
    annotation = [{"message": "The job was not started because an Actions budget is preventing further use."}]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [run("e2e", "failure", id=7, output={"annotations_count": 1})]}), ""),
        STATUS: (0, json.dumps({"statuses": [{"state": "failure"}]}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(annotation), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("red", "e2e")


def test_sha_state_is_pending_on_a_never_started_check_while_another_check_run_has_not_completed_issue_6365(
        checks, fake_processes):
    annotation = [{"message": "The job was not started because an Actions budget is preventing further use."}]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [
            run("e2e", "failure", id=7, output={"annotations_count": 1}),
            run("unit", None, status="in_progress", id=8)]}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(annotation), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("pending", "")


def test_sha_state_is_pending_on_a_never_started_check_while_a_commit_status_is_pending_issue_6365(
        checks, fake_processes):
    annotation = [{"message": "The job was not started because an Actions budget is preventing further use."}]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [run("e2e", "failure", id=7, output={"annotations_count": 1})]}), ""),
        STATUS: (0, json.dumps({"statuses": [{"state": "pending"}]}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(annotation), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("pending", "")


def test_sha_state_answers_unstarted_naming_both_on_a_never_started_check_beside_a_cancelled_one_issue_6365(
        checks, fake_processes):
    annotation = [{"message": "The job was not started because an Actions budget is preventing further use."}]
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [
            run("e2e", "failure", id=7, output={"annotations_count": 1}),
            run("unit", "cancelled", id=8)]}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (0, json.dumps(annotation), ""),
    })

    assert checks.sha_state("o/r", SHA)[:2] == ("unstarted", "e2e,unit")


def test_sha_state_raises_no_answer_and_calls_on_limit_when_a_failures_annotations_cannot_be_read_issue_6365(
        checks, fake_processes):
    fake_processes.answers({
        PAGES + "1": (0, json.dumps({"check_runs": [run("e2e", "failure", id=7, output={"annotations_count": 1})]}), ""),
        STATUS: (0, json.dumps({"statuses": []}), ""),
        "gh api repos/o/r/check-runs/7/annotations": (1, "", "HTTP 502\n"),
    })
    limited = []

    with pytest.raises(checks.NoAnswer):
        checks.sha_state("o/r", SHA, on_limit=limited.append)

    assert limited == ["HTTP 502\n"]
