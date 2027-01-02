"""In-process cases for the wait record a resumed veri/preflight.py call keeps, picks up and clears (#4023, #6346)."""
import importlib
import json
import os
import re

import pytest
from preflight_resume_support import (
    PRE,
    STRAY,
    Fake,
    _pid_file,
    _settled,
    default_branch_is_main,  # noqa: F401
    make_drive,
)

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


ONCE = ("resume-clean.sh", "rebase-onto-default.sh", "tests-frozen.sh", "push-branch.sh")


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_4023_called_again_after_an_exit_3_repeats_no_handed_back_call_and_still_reports_their_values(drive, tier):
    first_code, _, first = drive(ledger=True, handed_back=True,
                                 answers={**STRAY, ("detach-command.sh", "wait"): (3, "")} if tier == "fast" else STRAY,
                                 fake=None if tier == "fast" else _waiting_on_full(drive.wt))
    code, out, second = drive(answers=STRAY)

    made = [c[0] for c in first.calls + second.calls]
    assert (first_code, code) == (3, 0)
    assert [made.count(name) for name in ONCE] == [1, 1, 1, 1]
    assert [c for c in second.calls if c[0] == "event.sh"] == []
    assert _settled(drive)[-4:] == ["run=resume", "stray=src/a.py", "stray=notes.txt", "rebased_from=" + PRE]


def _waiting_on_full(wt):
    class FullWaits(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-full-12"):
                self.calls.append(("detach-command.sh", args, cwd, env))
                return 3, "", ""
            return super().__call__(name, *args, cwd=cwd, env=env)
    return FullWaits(wt, STRAY)


def test_4023_the_wait_record_names_the_conductor_by_the_pid_and_start_time_its_pid_file_held(drive):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    code, _, _ = drive(ledger=True, answers={("detach-command.sh", "wait"): (3, "")})

    record = json.loads((drive.wt / ".tdd" / "issue-12-preflight-wait").read_text())
    assert (code, record["conductor"]) == (3, {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"})


@pytest.mark.parametrize("second", ["222\nTue Nov 17 07:00:00 2026\n", "111\nTue Nov 17 08:00:00 2026\n", ""],
                         ids=["another pid", "another start time", "no pid file"])
def test_4023_called_under_another_conductor_it_discards_the_wait_record_and_starts_from_its_first_call(drive, second):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    drive(ledger=True, answers={("detach-command.sh", "wait"): (3, "")})
    if second:
        _pid_file(drive, second)
    else:
        (drive.wt / ".tdd" / "conductor.pid").unlink()
    code, out, fake = drive()

    assert code == 0
    assert fake.calls[0][:2] == ("git", ("rev-parse", "--is-inside-work-tree"))
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "start"] == [
        "preflight-fast-12", "preflight-full-12"]


def _red(tier, code=1):
    class Red(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-%s-12" % tier):
                self.calls.append(("detach-command.sh", args, cwd, env))
                return code, "1 failed\n", ""
            return super().__call__(name, *args, cwd=cwd, env=env)
    return Red


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_4023_a_red_tier_on_a_resume_stops_with_the_waits_code_and_runs_no_red_suite_path(drive, tier):
    code, out, fake = drive(ledger=True, handed_back=True, fake=_red(tier)(drive.wt))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 detach-command.sh wait")
    assert (fake.calls[-1][0], fake.calls[-1][1][:2]) == (
        "detach-command.sh",
        ("wait", "preflight-%s-12" % tier),
    )
    assert "suite-red-resume.sh" not in fake.names()
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("checkout",)]
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "start"] == [
        "preflight-%s-12" % t for t in ("fast", "full")[:("fast", "full").index(tier) + 1]]
    assert not (drive.wt / ".tdd" / "issue-12-preflight").exists()


@pytest.mark.parametrize("ends", ["green", "red"])
@pytest.mark.parametrize("tier", ["fast", "full"])
def test_a_picked_up_wait_whose_suite_ends_leaves_no_wait_record_6346(drive, tier, ends):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    waiting = (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
               else _waiting_on_full(drive.wt))
    first_code, _, _ = drive(fake=waiting)
    assert (first_code, record.exists()) == (3, True)

    code, _, _ = drive(fake=None if ends == "green" else _red(tier)(drive.wt))

    assert (code, record.exists()) == (0 if ends == "green" else 1, False)


def test_a_picked_up_fast_wait_whose_full_tier_time_is_reused_leaves_no_wait_record_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    first_code, _, _ = drive(answers={("detach-command.sh", "wait"): (3, "")})
    assert (first_code, record.exists()) == (3, True)

    code, _, second = drive(answers={("baseline-full-tier.sh", None): (0, "reuse 40\n")})

    started = [c[1][1] for c in second.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, second.calls[0][1][:2], started, record.exists()) == (
        0, ("wait", "preflight-fast-12"), [], False)


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_a_picked_up_wait_that_runs_out_again_keeps_the_record_for_a_third_call_6346(drive, tier):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    def waiting():
        return (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
                else _waiting_on_full(drive.wt))

    first_code, _, _ = drive(fake=waiting())
    second_code, _, _ = drive(fake=waiting())
    assert (first_code, second_code, record.exists()) == (3, 3, True)

    code, _, third = drive()

    started = [c[1][1] for c in third.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, third.calls[0][0], third.calls[0][1][:2]) == (
        0, "detach-command.sh", ("wait", "preflight-%s-12" % tier))
    assert started == (["preflight-full-12"] if tier == "fast" else [])


@pytest.mark.parametrize("tier", ["fast", "full"])
def test_a_picked_up_wait_whose_suite_gave_no_answer_stops_with_2_and_leaves_no_wait_record_6346(drive, tier):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    waiting = (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
               else _waiting_on_full(drive.wt))
    first_code, _, _ = drive(fake=waiting)
    assert (first_code, record.exists()) == (3, True)

    code, out, _ = drive(fake=_red(tier, code=2)(drive.wt))

    assert (code, out.splitlines()[-1], record.exists()) == (2, "stopped at 3 detach-command.sh wait", False)


@pytest.mark.parametrize("tier, failing, stopped_at", [
    ("fast", "baseline-full-tier.sh", "baseline-full-tier.sh 12 make test"),
    ("full", "full-tier-time.sh", "full-tier-time.sh --record 0 make test"),
], ids=["before the full tier starts", "after the full tier ended"])
def test_a_picked_up_wait_that_is_green_and_then_stopped_by_a_failing_call_leaves_no_wait_record_6346(
        drive, tier, failing, stopped_at):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"
    waiting = (Fake(drive.wt, {("detach-command.sh", "wait"): (3, "")}) if tier == "fast"
               else _waiting_on_full(drive.wt))
    first_code, _, _ = drive(fake=waiting)
    assert (first_code, record.exists()) == (3, True)

    code, out, second = drive(answers={(failing, None): (2, "")})

    assert second.calls[0][1][:2] == ("wait", "preflight-%s-12" % tier)
    assert (code, out.splitlines()[-1], record.exists()) == (2, "stopped at 3 " + stopped_at, False)


@pytest.mark.parametrize("ends", ["green", "red"])
def test_a_first_call_whose_baseline_suites_end_within_it_leaves_no_wait_record_6346(drive, ends):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, _, fake = drive(fake=None if ends == "green" else _red("fast")(drive.wt))

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, waited, record.exists()) == (
        (0, ["preflight-fast-12", "preflight-full-12"], False) if ends == "green"
        else (1, ["preflight-fast-12"], False))


def test_a_first_call_whose_full_suite_ends_red_after_a_green_fast_one_leaves_no_wait_record_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, _, fake = drive(fake=_red("full")(drive.wt))

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, waited, record.exists()) == (1, ["preflight-fast-12", "preflight-full-12"], False)


def test_a_first_call_whose_fast_suite_is_green_and_full_tier_time_is_reused_leaves_no_wait_record_6346(drive):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, _, fake = drive(answers={("baseline-full-tier.sh", None): (0, "reuse 40\n")})

    ran = [c[1][:2] for c in fake.calls if c[0] == "detach-command.sh"]
    assert (code, ran, record.exists()) == (
        0, [("start", "preflight-fast-12"), ("wait", "preflight-fast-12")], False)


@pytest.mark.parametrize("failing, stopped_at, waits", [
    ("baseline-full-tier.sh", "baseline-full-tier.sh 12 make test", ["preflight-fast-12"]),
    ("full-tier-time.sh", "full-tier-time.sh --record 0 make test", ["preflight-fast-12", "preflight-full-12"]),
], ids=["before the full tier starts", "after the full tier ended"])
def test_a_first_call_whose_fast_suite_is_green_and_then_stopped_by_a_failing_call_leaves_no_wait_record_6346(
        drive, failing, stopped_at, waits):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, out, fake = drive(answers={(failing, None): (2, "")})

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, out.splitlines()[-1], waited, record.exists()) == (2, "stopped at 3 " + stopped_at, waits, False)


@pytest.mark.parametrize("tier, waits", [("fast", ["preflight-fast-12"]),
                                         ("full", ["preflight-fast-12", "preflight-full-12"])], ids=["fast", "full"])
def test_a_first_call_whose_baseline_suite_gave_no_answer_stops_with_2_and_leaves_no_wait_record_6346(
        drive, tier, waits):
    record = drive.wt / ".tdd" / "issue-12-preflight-wait"

    code, out, fake = drive(fake=_red(tier, code=2)(drive.wt))

    waited = [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "wait"]
    assert (code, out.splitlines()[-1], waited, record.exists()) == (
        2, "stopped at 3 detach-command.sh wait", waits, False)


@pytest.mark.parametrize("answer", [3, 0], ids=["still running", "already ended"])
def test_the_call_after_one_killed_in_the_fast_wait_waits_on_that_suite_and_starts_no_second_one_6346(drive, answer):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")

    class Killed(BaseException):
        pass

    class KilledWaiting(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
                raise Killed
            return super().__call__(name, *args, cwd=cwd, env=env)

    with pytest.raises(Killed):
        drive(ledger=True, handed_back=True, fake=KilledWaiting(drive.wt))

    code, _, second = drive(answers={("detach-command.sh", "wait"): (answer, "")})

    set_up = {"ready-check.sh", "issue-worktree.sh", "worktree-setup.sh", "resume-clean.sh",
              "rebase-onto-default.sh", "requirements-preflight.sh"}
    started = [c[1][1] for c in second.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, second.calls[0][1][:2], set_up & set(second.names()), "preflight-fast-12" in started) == (
        answer, ("wait", "preflight-fast-12"), set(), False)


@pytest.mark.parametrize("answer", [3, 0], ids=["still running", "already ended"])
def test_the_call_after_one_killed_in_the_full_wait_waits_on_that_suite_and_starts_no_second_one_6346(drive, answer):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")

    class Killed(BaseException):
        pass

    class KilledWaiting(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "preflight-full-12"):
                raise Killed
            return super().__call__(name, *args, cwd=cwd, env=env)

    with pytest.raises(Killed):
        drive(ledger=True, handed_back=True, fake=KilledWaiting(drive.wt))

    code, _, second = drive(answers={("detach-command.sh", "wait"): (answer, "")})

    set_up = {"ready-check.sh", "issue-worktree.sh", "worktree-setup.sh", "resume-clean.sh",
              "rebase-onto-default.sh", "requirements-preflight.sh"}
    started = [c[1][1] for c in second.calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert (code, second.calls[0][1][:2], set_up & set(second.names()), started) == (
        answer, ("wait", "preflight-full-12"), set(), [])


def test_5515_a_resumed_fast_wait_passes_the_alone_command_the_first_call_saved_without_detecting_it_again(drive):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    drive(ledger=True, answers={("detach-command.sh", "wait"): (3, "")})
    code, out, fake = drive()

    wait = next(i for i, c in enumerate(fake.calls) if c[0] == "detach-command.sh" and c[1][:1] == ("wait",))
    detected_alone = [c for c in fake.calls[:wait] if c[0] == "detect-test-command.sh" and "one test file" in c[1]]
    assert (code, fake.calls[wait][1], detected_alone) == (
        0, ("wait", "preflight-fast-12", "--alone", "make test TESTS=$1"), [])


def test_5515_a_resumed_full_wait_passes_the_alone_command_its_pending_record_holds(drive):
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    first_code, _, _ = drive(ledger=True, fake=_waiting_on_full(drive.wt))
    code, out, fake = drive()

    waits = [c[1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("wait",)]
    assert (first_code, code, waits) == (3, 0, [("wait", "preflight-full-12", "--alone", "make test TESTS=$1")])


@pytest.mark.parametrize("below", [(), ("skills", "deep")], ids=["worktree", "below"])
def test_6664_a_second_call_from_the_runs_worktree_resumes_the_recorded_baseline_wait(
        monkeypatch, run_cli, tmp_path, below):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "conductor.pid").write_text("4321\nstarted\n")
    gitdir = tmp_path / ".git" / "worktrees" / "12"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    (wt / ".git").write_text("gitdir: %s\n" % gitdir)
    inside = wt.joinpath(*below)
    inside.mkdir(parents=True, exist_ok=True)

    def call_from(directory):
        fake = Fake(wt, {("detach-command.sh", "wait"): (3, "")})
        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", fake)
        code, out, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(directory))
        return (code, out.splitlines()[-1]), fake

    first, _ = call_from(tmp_path)
    assert first == (3, "waiting on preflight-fast-12")

    second, fake = call_from(inside)

    assert [(name, args[:2], cwd) for name, args, cwd, _ in fake.calls] == [
        ("detach-command.sh", ("wait", "preflight-fast-12"), str(wt))]
    assert second == call_from(tmp_path)[0]


@pytest.mark.parametrize("below", [(".tdd", "wt", "12"), (".tdd", "wt", "12", "skills"), ("skills", "deep")],
                         ids=["worktree", "below-worktree", "below-main"])
def test_6664_with_no_wait_recorded_a_call_from_below_the_main_tree_runs_as_from_the_main_tree(
        monkeypatch, run_cli, tmp_path, below):
    preflight = importlib.import_module("veri.preflight")

    def call_from(main, parts):
        wt = main / ".tdd" / "wt" / "12"
        (wt / ".tdd").mkdir(parents=True)
        (wt / ".tdd" / "conductor.pid").write_text("4321\nstarted\n")
        gitdir = main / ".git" / "worktrees" / "12"
        gitdir.mkdir(parents=True)
        (gitdir / "commondir").write_text("../..\n")
        (wt / ".git").write_text("gitdir: %s\n" % gitdir)
        directory = main.joinpath(*parts)
        directory.mkdir(parents=True, exist_ok=True)
        fake, made = Fake(wt), []

        def normal(text):
            text = re.sub(r"\S*veri-preflight-body-\w+", "<body>", str(text))
            return text.replace(os.path.realpath(main), "<main>")

        def run_script(name, *args, cwd=None, env=None):
            made.append((os.path.basename(name), tuple(normal(a) for a in args),
                         normal(os.path.realpath(cwd or os.getcwd()))))
            return fake(name, *args, cwd=cwd, env=env)

        monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
        code, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(directory))
        return code, made, (directory / ".tdd" / "wt").exists() and directory != main

    expected = call_from(tmp_path / "from-main", ())
    observed = call_from(tmp_path / "from-below", below)

    assert observed == expected
