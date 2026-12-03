"""In-process cases for veri/push_branch.py, the module push-branch.sh is a shim over."""
import importlib

import pytest


@pytest.fixture
def push_branch():
    return importlib.import_module("veri.push_branch")


@pytest.fixture(autouse=True)
def after_push(monkeypatch):
    """What runs after a push that lands, recorded instead of made: a case here fakes git's push only."""
    landed = []
    pointer_comment = importlib.import_module("veri.pointer_comment")
    monkeypatch.setattr(pointer_comment, "after_push", lambda: landed.append("pointer"), raising=False)
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.setattr(run_records, "after_push", lambda: None, raising=False)
    return landed


def test_main_keeps_exit_0_when_the_records_push_or_the_pointer_update_raises_any_exception_saying_each_on_one_line(
        tmp_path, monkeypatch, capsys, push_branch, fake_processes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "0")
    fake_processes(lambda line, **_: (0, "", ""))

    def raises(error):
        def call():
            raise error
        return call

    monkeypatch.setattr(importlib.import_module("veri.run_records"), "after_push", raises(KeyError("ledger")))
    monkeypatch.setattr(importlib.import_module("veri.pointer_comment"), "after_push", raises(ValueError("not JSON")))

    code = push_branch.main([])

    assert (code, len(capsys.readouterr().err.splitlines())) == (0, 2)


def test_main_updates_the_pointer_comment_after_a_push_that_lands_and_not_after_one_that_fails(tmp_path, monkeypatch, push_branch, fake_processes, events, after_push):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "0")
    fake_processes(lambda line, **_: (0, "", ""))
    landed = push_branch.main([])
    after_landing = list(after_push)
    fake_processes(lambda line, **_: (128, "fatal: unable to access origin\n", ""))
    events.refuse_event_sh()
    failed = push_branch.main([])

    assert (landed, after_landing, failed, after_push) == (0, ["pointer"], 0, ["pointer"])


def record(event, **fields):
    return dict({"issue": "", "actor": "", "phase": "", "step": "", "attempt": "", "skill_commit": ""},
                event=event, **fields)


def unstaged(events):
    """The records but the push stage's own `stage-start` and `stage-end` lines (#4230), which a case of its own pins."""
    return [r for r in events.records() if r["event"] not in ("stage-start", "stage-end")]


def merged(answer):
    """<answer>(line) -> (exit code, merged output), as the shared fake's answer."""
    return lambda line, **_: (*answer(line), "")


def test_main_with_one_retry_runs_a_failed_push_to_its_push_failed_event(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    def answer(line):
        if line == "git push --set-upstream origin HEAD":
            return 128, "fatal: unable to access origin\n"
        return 0, ""

    calls = fake_processes(merged(answer))
    events.refuse_event_sh()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "1")
    monkeypatch.setenv("VERI_PUSH_BACKOFF", "2")

    code = push_branch.main([])

    captured = capsys.readouterr()
    assert calls == [
        "git push --set-upstream origin HEAD",
        "sleep 2",
        "git push --set-upstream origin HEAD",
    ]
    assert unstaged(events) == [record("push-failed", error="fatal: unable to access origin", attempts="2")]
    assert (code, captured.out, captured.err) == (
        0, "", "push-branch.sh: push failed after 2 attempts; the branch is not on the remote\n")


def test_main_refuses_a_bogus_argument_with_its_usage_and_no_process(monkeypatch, capsys, push_branch, fake_processes):
    calls = fake_processes(lambda line, **_: (0, "", ""))
    monkeypatch.delenv("VERI_PUSH_RETRIES", raising=False)
    monkeypatch.delenv("VERI_PUSH_BACKOFF", raising=False)

    code = push_branch.main(["--bogus"])

    captured = capsys.readouterr()
    assert calls == []
    assert (code, captured.out, captured.err) == (
        2, "",
        "push-branch.sh: the only argument is --rebased-from=<sha>, got '--bogus'\n"
        "usage: push-branch.sh [--rebased-from=<sha>]\n")


TRACKING = "git rev-parse --verify --quiet refs/remotes/origin/b^{commit}"
ANCESTOR = "git merge-base --is-ancestor def5678 abc1234"


def rebased_push(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events, tracking, ancestor):
    """push-branch.sh --rebased-from=abc1234 on branch b, origin's tracking ref answering <tracking> and the ancestor
    check <ancestor>: (exit code, calls, stderr, events)."""
    answers = {"git rev-parse --abbrev-ref HEAD": (0, "b\n"), TRACKING: tracking, ANCESTOR: (ancestor, "")}
    calls = fake_processes(merged(lambda line: answers.get(line, (0, ""))))
    events.refuse_event_sh()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "0")
    monkeypatch.delenv("VERI_PUSH_BACKOFF", raising=False)
    code = push_branch.main(["--rebased-from=abc1234"])
    return code, calls, capsys.readouterr().err, unstaged(events)


def test_5049_a_rebased_push_leases_on_the_tracking_ref_its_pre_rebase_history_holds(
        tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    code, calls, err, records = rebased_push(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events,
                                             (0, "def5678\n"), 0)

    assert (code, calls, err, records) == (0, ["git rev-parse --abbrev-ref HEAD", TRACKING, ANCESTOR,
                                               "git push --force-with-lease=b:def5678 --set-upstream origin HEAD"],
                                           "", [])


def test_5049_a_rebased_push_with_no_tracking_ref_leases_on_the_branch_being_absent(
        tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    code, calls, err, records = rebased_push(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events,
                                             (1, ""), 0)

    assert (code, calls, err, records) == (0, ["git rev-parse --abbrev-ref HEAD", TRACKING,
                                               "git push --force-with-lease=b: --set-upstream origin HEAD"], "", [])


def test_5049_a_rebased_push_whose_tracking_ref_is_not_in_the_pre_rebase_history_is_refused_with_no_push(
        tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    code, calls, err, records = rebased_push(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events,
                                             (0, "def5678\n"), 1)

    assert (code, calls, err, records) == (
        1, ["git rev-parse --abbrev-ref HEAD", TRACKING, ANCESTOR],
        "push refused: origin/b at def5678 is not in the pre-rebase history abc1234; another writer moved the branch\n",
        [record("push-rejected", remote_sha="def5678", error="origin/b not in the pre-rebase history abc1234")])


def test_main_reports_a_non_fast_forward_rejection_once_and_records_push_rejected(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    rejected = " ! [rejected]        HEAD -> feature (non-fast-forward)"

    def answer(line):
        if line == "git push --set-upstream origin HEAD":
            return 1, rejected + "\n"
        if line == "git rev-parse --abbrev-ref HEAD":
            return 0, "feature\n"
        if line == "git ls-remote origin refs/heads/feature":
            return 0, "abc1234def\trefs/heads/feature\n"
        return 0, ""

    calls = fake_processes(merged(answer))
    events.refuse_event_sh()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_PUSH_RETRIES", raising=False)
    monkeypatch.delenv("VERI_PUSH_BACKOFF", raising=False)

    code = push_branch.main([])

    captured = capsys.readouterr()
    assert calls == [
        "git push --set-upstream origin HEAD",
        "git rev-parse --abbrev-ref HEAD",
        "git ls-remote origin refs/heads/feature",
    ]
    assert (code, captured.out, captured.err, unstaged(events)) == (
        1, "", "push rejected (non-fast-forward): origin/feature is at abc1234def\n",
        [record("push-rejected", remote_sha="abc1234def", error=rejected)])


def test_main_reads_retries_and_backoff_with_leading_zeros_as_decimal_and_records_push_failed_issue_776(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    push = "git push --set-upstream origin HEAD"

    def failing(line):
        return (128, "fatal: unable to access origin\n") if line == push else (0, "")

    def run_with(retries, backoff):
        calls = fake_processes(merged(failing))
        events.refuse_event_sh()
        work = tmp_path / f"{retries}-{backoff}"
        work.mkdir()
        monkeypatch.chdir(work)
        monkeypatch.setenv("VERI_PUSH_RETRIES", retries)
        monkeypatch.setenv("VERI_PUSH_BACKOFF", backoff)
        code = push_branch.main([])
        sleeps = [line for line in calls if line.startswith("sleep ")]
        return code, calls.count(push), sleeps[1:], unstaged(events), capsys.readouterr().err

    def failed_record(attempts):
        return [record("push-failed", error="fatal: unable to access origin", attempts=attempts)]

    failed = "push-branch.sh: push failed after {} attempts; the branch is not on the remote\n"
    observed = (run_with("007", "0"), run_with("08", "0"), run_with("2", "09"))

    assert observed == (
        (0, 8, ["sleep 0"] * 6, failed_record("8"), failed.format(8)),
        (0, 9, ["sleep 0"] * 7, failed_record("9"), failed.format(9)),
        (0, 3, ["sleep 18"], failed_record("3"), failed.format(3)),
    )


def test_main_lands_a_lease_push_silently_and_records_the_last_attempts_merged_output(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    runs = []

    def run_with(argv, answers, retries="0"):
        calls = fake_processes(lambda line, **_: answers[line].pop(0) if line in answers else (0, "", ""))
        events.refuse_event_sh()
        runs.append(tmp_path / str(len(runs)))
        runs[-1].mkdir()
        monkeypatch.chdir(runs[-1])
        monkeypatch.setenv("VERI_PUSH_RETRIES", retries)
        monkeypatch.setenv("VERI_PUSH_BACKOFF", "0")
        code = push_branch.main(argv)
        captured = capsys.readouterr()
        return code, calls, captured.out, captured.err, unstaged(events)

    lease = "--rebased-from=abc1234"
    leased_push = "git push --force-with-lease=feature: --set-upstream origin HEAD"
    push = "git push --set-upstream origin HEAD"
    remote = {
        "git rev-parse --abbrev-ref HEAD": [(0, "feature\n", "")],
        "git ls-remote origin refs/heads/feature": [(0, "def5678\trefs/heads/feature\n", "")],
    }
    fetch_first = " ! [rejected]  HEAD -> feature (fetch first)"
    stale_info = " ! [rejected]  HEAD -> feature (stale info)"

    observed = (
        run_with([lease], {leased_push: [(0, "To origin\n", "  new branch \n")],
                           "git rev-parse --abbrev-ref HEAD": [(0, "feature\n", "")],
                           "git rev-parse --verify --quiet refs/remotes/origin/feature^{commit}": [(1, "", "")]}),
        run_with([], {push: [(1, "", "  To origin\n" + fetch_first + "  \n\n")], **remote})[4],
        run_with([lease], {leased_push: [(1, "", stale_info + "\n")],
                           "git rev-parse --verify --quiet refs/remotes/origin/feature^{commit}": [(1, "", "")],
                           "git rev-parse --abbrev-ref HEAD": [(0, "feature\n", ""), (0, "feature\n", "")],
                           "git ls-remote origin refs/heads/feature": [(0, "def5678\trefs/heads/feature\n", "")]})[::3],
        run_with([], {push: [(128, "first out\n", "first err\n"),
                             (128, "  last out \n", "  last err \n\n")]}, retries="1")[4],
    )

    assert observed == (
        (0, ["git rev-parse --abbrev-ref HEAD", "git rev-parse --verify --quiet refs/remotes/origin/feature^{commit}",
             leased_push], "", "", []),
        [record("push-rejected", remote_sha="def5678", error=f"  To origin\n{fetch_first}  ")],
        (1, "push rejected (non-fast-forward): origin/feature is at def5678\n"),
        [record("push-failed", error="  last out \n  last err ", attempts="2")],
    )


def test_main_returns_2_on_a_failed_event_write_bad_tunable_or_bad_argument_and_1_with_an_empty_remote_sha(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    push = "git push --set-upstream origin HEAD"
    rejected = " ! [rejected]        HEAD -> feature (non-fast-forward)"
    bad_argument = "push-branch.sh: the only argument is --rebased-from=<sha>, got '{}'\n" \
                   "usage: push-branch.sh [--rebased-from=<sha>]\n"

    runs = []

    def run_with(argv, push_answer, event_fails=False, ls_remote_code=0, retries="0", backoff="0"):
        def answer(line):
            if line.startswith("git push "):
                return push_answer
            if line == "git rev-parse --abbrev-ref HEAD":
                return 0, "feature\n"
            if line == "git ls-remote origin refs/heads/feature":
                return (0, "abc1234def\trefs/heads/feature\n") if ls_remote_code == 0 else (128, "")
            return 0, ""

        calls = fake_processes(merged(answer))
        events.refuse_event_sh()
        runs.append(tmp_path / str(len(runs)))
        runs[-1].mkdir()
        if event_fails:
            events.unappendable(runs[-1])
        monkeypatch.chdir(runs[-1])
        monkeypatch.setenv("VERI_PUSH_RETRIES", retries)
        monkeypatch.setenv("VERI_PUSH_BACKOFF", backoff)
        code = push_branch.main(argv)
        return code, calls, capsys.readouterr().err, unstaged(events)

    unreachable = (128, "fatal: unable to access origin\n")
    observed = (
        run_with([], unreachable, event_fails=True)[::2],
        run_with([], (1, rejected + "\n"), event_fails=True)[::2],
        run_with([], (1, rejected + "\n"), ls_remote_code=128),
        run_with([], unreachable, retries="x"),
        run_with([], unreachable, backoff="-1"),
        run_with(["--rebased-from=abc1234", "extra"], unreachable),
        run_with(["--rebased-from=HEAD"], unreachable),
    )

    assert observed == (
        (2, "push-branch.sh: push failed after 1 attempts; the branch is not on the remote\n"),
        (2, "push rejected (non-fast-forward): origin/feature is at abc1234def\n"),
        (1, [push, "git rev-parse --abbrev-ref HEAD", "git ls-remote origin refs/heads/feature"],
         "push rejected (non-fast-forward): origin/feature is at \n",
         [record("push-rejected", remote_sha="", error=rejected)]),
        (2, [], "push-branch.sh: VERI_PUSH_RETRIES must be a non-negative integer, got 'x'\n", []),
        (2, [], "push-branch.sh: VERI_PUSH_BACKOFF must be a non-negative integer, got '-1'\n", []),
        (2, [], bad_argument.format("--rebased-from=abc1234 extra"), []),
        (2, [], bad_argument.format("--rebased-from=HEAD"), []),
    )


def test_main_retries_an_unreachable_origin_doubling_its_backoff_and_returns_2_on_a_bad_tunable_or_failed_event_write(tmp_path, monkeypatch, capsys, push_branch, fake_processes, events):
    push = "git push --set-upstream origin HEAD"
    rejected = " ! [rejected]        HEAD -> feature (non-fast-forward)"
    unreachable = (128, "fatal: unable to access origin\n")

    runs = []

    def run_with(env, push_answers, event_fails=False):
        answers = list(push_answers)

        def answer(line):
            if line == push:
                return answers.pop(0) if len(answers) > 1 else answers[0]
            if line == "git rev-parse --abbrev-ref HEAD":
                return 0, "feature\n"
            if line == "git ls-remote origin refs/heads/feature":
                return 0, "abc1234def\trefs/heads/feature\n"
            return 0, ""

        calls = fake_processes(merged(answer))
        events.refuse_event_sh()
        runs.append(tmp_path / str(len(runs)))
        runs[-1].mkdir()
        if event_fails:
            events.unappendable(runs[-1])
        monkeypatch.chdir(runs[-1])
        for name in ("VERI_PUSH_RETRIES", "VERI_PUSH_BACKOFF"):
            if name in env:
                monkeypatch.setenv(name, env[name])
            else:
                monkeypatch.delenv(name, raising=False)
        code = push_branch.main([])
        return code, calls, capsys.readouterr().err, [r["event"] for r in unstaged(events)]

    two_retries = run_with({"VERI_PUSH_RETRIES": "2", "VERI_PUSH_BACKOFF": "0"}, [unreachable])
    default_retries = run_with({"VERI_PUSH_BACKOFF": "0"}, [unreachable])
    second_lands = run_with({"VERI_PUSH_BACKOFF": "0"}, [unreachable, (0, "")])
    backoff = run_with({"VERI_PUSH_RETRIES": "3", "VERI_PUSH_BACKOFF": "1"}, [unreachable])

    observed = (
        (two_retries[0], two_retries[1].count(push), two_retries[3], two_retries[2]),
        default_retries[1].count(push),
        (second_lands[0], second_lands[1], second_lands[2], second_lands[3]),
        [line for line in backoff[1] if line.startswith("sleep ")],
        run_with({"VERI_PUSH_RETRIES": "abc", "VERI_PUSH_BACKOFF": "0"}, [unreachable])[:2],
        run_with({"VERI_PUSH_RETRIES": "0", "VERI_PUSH_BACKOFF": "1.5"}, [unreachable])[:2],
        run_with({"VERI_PUSH_RETRIES": "0", "VERI_PUSH_BACKOFF": "0"}, [unreachable], event_fails=True)[0],
        run_with({"VERI_PUSH_RETRIES": "0", "VERI_PUSH_BACKOFF": "0"}, [(1, rejected + "\n")], event_fails=True)[0],
    )

    assert observed == (
        (0, 3, ["push-failed"], "push-branch.sh: push failed after 3 attempts; the branch is not on the remote\n"),
        4,
        (0, [push, "sleep 0", push], "", []),
        ["sleep 1", "sleep 2", "sleep 4"],
        (2, []),
        (2, []),
        2,
        2,
    )


def test_main_refuses_a_retries_or_backoff_that_is_not_a_non_negative_whole_number_naming_it_issue_776(monkeypatch, capsys, push_branch, fake_processes):
    def run_with(name, value):
        calls = fake_processes(lambda line, **_: (128, "fatal: unable to access origin\n", ""))
        monkeypatch.setenv("VERI_PUSH_RETRIES", "0")
        monkeypatch.setenv("VERI_PUSH_BACKOFF", "0")
        monkeypatch.setenv(name, value)
        code = push_branch.main([])
        return code, calls, capsys.readouterr().err

    bad = ("+3", " 3", "3 ", "1_0", "1e3", "0x10", "٣")
    names = ("VERI_PUSH_RETRIES", "VERI_PUSH_BACKOFF")
    observed = [run_with(name, value) for name in names for value in bad]

    assert observed == [
        (2, [], f"push-branch.sh: {name} must be a non-negative integer, got '{value}'\n")
        for name in names for value in bad
    ]


@pytest.mark.parametrize("push_answer, code", [((0, ""), 0), ((1, " ! [rejected]        HEAD -> feature (non-fast-forward)\n"), 1)],
                         ids=["landed", "rejected"])
def test_4230_push_branch_runs_as_stage_push_of_the_runs_issue_ending_with_its_exit_code(
        tmp_path, monkeypatch, push_branch, fake_processes, events, push_answer, code):
    def answer(line):
        if line.startswith("git push "):
            return push_answer
        return (0, "abc1234def\trefs/heads/feature\n") if "ls-remote" in line else (0, "feature\n")

    fake_processes(merged(answer))
    events.refuse_event_sh()
    (tmp_path / ".tdd").mkdir()  # a run worktree's
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "0")
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "12")

    returned = push_branch.main([])

    stages = [(r["event"], r["stage"], r.get("status"), r["issue"]) for r in events.records() if "stage" in r]
    assert (returned, stages) == (code, [("stage-start", "push", None, "12"), ("stage-end", "push", str(code), "12")])


def test_main_with_git_operations_named_in_the_outage_file_runs_no_push_and_records_push_deferred(
        tmp_path, monkeypatch, push_branch, fake_processes, events):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "github-outage").write_text("Git down\tGit Operations\t2026-11-16 05:30\t30\n")
    calls = fake_processes(lambda line, **_: (0, "", ""))
    events.refuse_event_sh()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_PUSH_RETRIES", "0")

    code = push_branch.main([])

    assert ([c for c in calls if c.startswith("git push")], [r["event"] for r in unstaged(events)], code) == (
        [], ["push-deferred"], 0)
