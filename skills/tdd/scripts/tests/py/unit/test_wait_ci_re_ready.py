"""In-process cases for veri/wait_ci.py: re-readying a ready PR whose head has no run or only skipped checks."""
import importlib
import json

import pytest
from veri import ci_marks
from wait_ci_support import COMMITS, FULL_SHA, PR, PULL, check_run, make_fake_processes


@pytest.fixture
def fake_processes(fake_processes):
    return make_fake_processes(fake_processes)


@pytest.fixture
def wait_ci():
    return importlib.import_module("veri.wait_ci")


def ready_pr_checks(fake_processes, tmp_path, runs, draft=False):
    """Fakes the clock, 30 s on per read, and gh for a ready (a draft, given <draft>), mergeable PR whose
    head's check-run page answers runs["now"] (called with the clock's second when it is a function) and whose one
    workflow, ci.yml, triggers on pull_request; puts the clock at runs["clock"] and answers the working directory to
    call wait-ci.sh in."""
    import base64
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    pull = json.dumps({"number": 1, "state": "open", "draft": draft, "mergeable": True,
                       "head": {"sha": FULL_SHA}})
    clock = {"now": 1000}
    runs["clock"] = clock

    def answer(line, **_):
        if line == "date +%s":
            clock["now"] += 30
            return 0, f"{clock['now']}\n", ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line == PULL:
            return 0, pull, ""
        if line == f"{COMMITS}/status":
            return 0, json.dumps({"state": "pending", "sha": FULL_SHA, "total_count": 0, "statuses": []}), ""
        if line == f"{COMMITS}/check-runs?page=1":
            now = runs["now"](clock["now"]) if callable(runs["now"]) else runs["now"]
            return 0, json.dumps({"total_count": len(now), "check_runs": now}), ""
        if line.startswith(f"{COMMITS}/check-runs?page="):
            return 0, json.dumps({"total_count": 0, "check_runs": []}), ""
        if ".github/workflows/ci.yml" in line:
            return 0, json.dumps({"name": "ci.yml", "type": "file", "encoding": "base64",
                                  "content": base64.b64encode(b"on: pull_request\n").decode()}), ""
        if ".github/workflows" in line:
            return 0, json.dumps([{"name": "ci.yml", "type": "file", "path": ".github/workflows/ci.yml"}]), ""
        return 1, "", f"unexpected: {line}\n"

    fake_processes(answer)
    return work


def call_until_settled(run_cli, wait_ci, work):
    """Calls `wait-ci.sh <PR> 540 "" <FULL_SHA>` in <work> again on each exit 3, at most 20 times, as
    pr-ready-wait.sh does; answers the last exit code, the number of calls and the last stderr."""
    code, calls, err = 3, 0, ""
    while code == 3 and calls < 20:
        calls += 1
        code, _, err = run_cli(wait_ci, [PR, "540", "", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)
    return code, calls, err


def test_4992_a_ready_prs_head_whose_only_check_run_skipped_is_re_readied_and_exits_0_once_a_green_run_answers(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        runs["now"] = [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_ready_prs_head_whose_checks_stay_skipped_is_re_readied_no_more_than_the_bound_across_calls(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    re_readied = []

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]})
    code, calls, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, calls > 1, "still pending past the deadline" in err, len(re_readied)) == (2, True, True, 2)


def test_4992_a_ready_prs_head_with_no_run_for_the_no_run_wait_is_re_readied_and_exits_0_once_a_green_run_answers(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        runs["now"] = [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_ready_prs_head_still_without_a_run_after_the_bounded_re_readies_exits_2_naming_no_ci_run_for_it(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    re_readied = []

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, {"now": []})
    code, _, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, f"no CI run for {FULL_SHA}" in err, len(re_readied)) == (2, True, 2)


def test_4992_a_draft_prs_head_with_no_run_for_the_no_run_wait_inside_its_recorded_deadline_is_never_re_readied(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    re_readied = []

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, {"now": []}, draft=True)
    ci_marks.record(str(work), "deadline", FULL_SHA, 100000)
    code, _, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, f"no CI run for {FULL_SHA}" in err, re_readied) == (2, True, [])


def test_4992_a_draft_prs_head_whose_checks_stay_skipped_inside_its_recorded_deadline_is_never_re_readied(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    re_readied = []

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]},
                           draft=True)
    ci_marks.record(str(work), "deadline", FULL_SHA, 100000)
    code, calls, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, calls, re_readied) == (3, 20, [])


def test_4992_a_skipped_check_whose_readying_run_appears_on_the_next_read_is_never_re_readied_and_exits_0_on_that_run(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    skipped = check_run("gates", FULL_SHA, "completed", "skipped")

    def checks(now):
        if now < 1085:
            return [skipped]
        if now < 1300:
            return [skipped, check_run("gates", FULL_SHA, "in_progress", None)]
        return [skipped, check_run("gates", FULL_SHA, "completed", "success")]

    re_readied = []

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": checks})
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, re_readied) == (0, [])


def test_4992_a_re_readied_head_whose_new_run_finishes_past_the_first_deadline_exits_0_under_the_default_no_run_wait(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: ([check_run("gates", FULL_SHA, "in_progress", None)] if now < at + 400
                                   else [check_run("gates", FULL_SHA, "completed", "success")])

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.delenv("VERI_CI_NO_RUN_WAIT", raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, err = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied), "past the deadline" in err) == (0, 1, False)


def test_4992_a_re_readied_head_gets_a_fresh_no_run_wait_so_a_run_starting_inside_it_is_not_re_readied_again(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: [] if now < at + 120 else [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "300")
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_re_readied_head_polls_its_new_run_past_the_deadline_the_call_had_read_and_exits_0_on_it(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: ([check_run("gates", FULL_SHA, "in_progress", None)] if now < at + 90
                                   else [check_run("gates", FULL_SHA, "completed", "success")])

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, err = run_cli(wait_ci, [PR, "540", "120", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(re_readied), "past the deadline" in err) == (0, 1, False)


def test_4992_a_re_readied_head_still_skipped_only_on_its_next_read_restarts_the_grace_and_is_not_re_readied_again(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    skipped = check_run("gates", FULL_SHA, "completed", "skipped")
    runs = {"now": [skipped]}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: [skipped] if now < at + 45 else [skipped, check_run("gates", FULL_SHA,
                                                                                         "completed", "success")]

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, len(re_readied)) == (0, 1)


def test_4992_a_head_read_skipped_then_pending_then_skipped_again_restarts_the_grace_and_is_never_re_readied(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    skipped = check_run("gates", FULL_SHA, "completed", "skipped")

    def checks(now):
        if now < 1045:
            return [skipped]
        if now < 1200:
            return [skipped, check_run("gates", FULL_SHA, "in_progress", None)]
        if now < 1245:
            return [skipped]
        return [skipped, check_run("gates", FULL_SHA, "completed", "success")]

    re_readied = []

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", lambda *args, **kwargs: re_readied.append(args), raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, {"now": checks})
    code, _, _ = call_until_settled(run_cli, wait_ci, work)

    assert (code, re_readied) == (0, [])


def test_4992_a_no_run_re_ready_in_a_call_that_read_an_earlier_deadline_polls_its_new_run_past_that_deadline(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": []}
    re_readied = []

    def gh_pr_reready(*args, **kwargs):
        re_readied.append(args)
        at = runs["clock"]["now"]
        runs["now"] = lambda now: ([check_run("gates", FULL_SHA, "in_progress", None)] if now < at + 300
                                   else [check_run("gates", FULL_SHA, "completed", "success")])

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    monkeypatch.setenv("VERI_CI_NO_RUN_WAIT", "60")
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    ci_marks.record(str(work), "deadline", FULL_SHA, 1200)
    code, _, err = run_cli(wait_ci, [PR, "540", "540", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, len(re_readied), "past the deadline" in err) == (0, 1, False)


def test_4992_a_head_still_skipped_only_exactly_the_skipped_grace_after_its_first_sighting_is_re_readied_on_that_read(
        monkeypatch, tmp_path, wait_ci, fake_processes, run_cli):
    import veri.github_ready
    runs = {"now": [check_run("gates", FULL_SHA, "completed", "skipped")]}
    sighted, re_readied_at = [], []
    record = ci_marks.record

    def recording(run, kind, key, value):
        if kind == "skipped":
            sighted.append(value)
        return record(run, kind, key, value)

    def gh_pr_reready(*args, **kwargs):
        re_readied_at.append(runs["clock"]["now"])
        runs["now"] = [check_run("gates", FULL_SHA, "completed", "success")]

    monkeypatch.setattr(veri.github_ready, "gh_pr_reready", gh_pr_reready, raising=False)
    work = ready_pr_checks(fake_processes, tmp_path, runs)
    monkeypatch.setattr(ci_marks, "record", recording)
    code, _, _ = run_cli(wait_ci, [PR, "540", "540", FULL_SHA], env={"VERI_POLL": "0"}, cwd=work)

    assert (code, [at - sighted[0] for at in re_readied_at]) == (0, [wait_ci.SKIPPED_GRACE])
