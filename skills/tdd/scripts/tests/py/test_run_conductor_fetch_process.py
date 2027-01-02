"""Cases for run-conductor.sh's fetch of origin: the ref-lock retries and the refusal of any other failure."""
import importlib
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_clone_support import (
    caller_repository,
    clone_behind_origin,
    head_commit,
    load_run_conductor,
    skill_clone,
)
from run_conductor_process_support import (
    fake_claude_env,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    patch_process_boundary,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def fake_git(monkeypatch, fetch_code, fetch_err):
    """git faked as a process: origin exists, fetch answers as given, nothing else resolves."""
    calls = []

    def answer(args, *_, **kwargs):
        args = list(args)
        calls.append(args)
        code, out, err = 1, "", ""
        if args[:1] == ["git"] and args[3:] == ["remote", "get-url", "origin"]:
            code, out = 0, "https://example.invalid/skill.git\n"
        elif args[:1] == ["git"] and args[3:] == ["fetch", "-q", "origin"]:
            code, err = fetch_code, fetch_err
        elif args[:1] == ["git"] and "ls-remote" in args:
            code = 0
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out, err = out.encode(), err.encode()
        return subprocess.CompletedProcess(args, code, out, err)

    patch_process_boundary(monkeypatch, answer, lambda _name, *args, **kwargs: answer(*args, **kwargs))
    import time
    monkeypatch.setattr(time, "sleep", lambda *args: calls.append(["time.sleep", *args]))
    return calls


def test_main_fetches_origin_once_drops_a_successful_fetchs_stderr_and_refuses_a_failed_non_lock_fetch_with_its_stderr_then_the_stale_skill_line(
        tmp_path, monkeypatch, capfdbinary):
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "0")
    base = str(SCRIPTS.parent)
    run_conductor = importlib.import_module("veri.run_conductor")
    answers = []
    for fetch_code, fetch_err in ((0, "From origin\n * fetched quietly\n"),
                                  (128, "fatal: unable to access 'origin': no route\n")):
        cwd = tmp_path / str(fetch_code)
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        calls = fake_git(monkeypatch, fetch_code, fetch_err)
        code = run_conductor.main(["4242"])
        captured = capfdbinary.readouterr()
        fetches = [call for call in calls if call[3:4] == ["fetch"]]
        sleeps = [call for call in calls if call[:1] in (["sleep"], ["time.sleep"])]
        answers.append((code, captured.out, captured.err, fetches, sleeps,
                        sorted(str(p.relative_to(cwd)) for p in cwd.rglob("*")) if fetch_code else None))
    fetch = ["git", "-C", base, "fetch", "-q", "origin"]
    success, failure = answers
    assert (b"fetched quietly" in success[2], success[3], failure) == (False, [fetch], (
        2, b"",
        b"fatal: unable to access 'origin': no route\n"
        + ("run-conductor: fetch of origin failed in '%s' — refusing to run a skill that may be stale\n" % base).encode(),
        [fetch], [], []))


def test_cli_a_failed_fetch_of_origin_exits_2_before_any_conductor_is_launched_and_names_the_fetch_on_stderr(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "0")
    run_conductor = importlib.import_module("veri.run_conductor")
    calls = fake_git(monkeypatch, 128, "fatal: unable to access 'origin': no route\n")

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    launched = [call for call in calls if call[:1] == ["fake-claude"]]
    assert (code, launched, "fetch of origin failed" in stderr) == (2, [], True), stderr


def fake_locked_fetch(monkeypatch, sleep_code,
                      lock="error: cannot lock ref 'refs/remotes/origin/main': is at 1111111 but expected 2222222\n"):
    """git faked as a process whose every fetch fails on a ref lock; sleep a process exiting as given."""
    calls = []

    def answer(args, *_, **kwargs):
        args = list(args)
        calls.append(args)
        code, out, err = 1, "", ""
        if args[:1] == ["git"] and args[3:] == ["remote", "get-url", "origin"]:
            code, out = 0, "https://example.invalid/skill.git\n"
        elif args[:1] == ["git"] and args[3:] == ["fetch", "-q", "origin"]:
            err = lock
        elif args[:1] == ["sleep"]:
            code = sleep_code
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out, err = out.encode(), err.encode()
        return subprocess.CompletedProcess(args, code, out, err)

    patch_process_boundary(monkeypatch, answer, lambda _name, *args, **kwargs: answer(*args, **kwargs))
    import time
    monkeypatch.setattr(time, "sleep", lambda *args: calls.append(["time.sleep", *args]))
    return calls, lock


def test_main_retries_a_cannot_lock_ref_fetch_through_a_sleep_process_at_most_60_fetches_and_59_sleeps_then_refuses_and_returns_1_when_sleep_fails(
        tmp_path, monkeypatch, capfdbinary):
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    base = str(SCRIPTS.parent)
    run_conductor = importlib.import_module("veri.run_conductor")
    refusal = "run-conductor: fetch of origin failed in '%s' — refusing to run a skill that may be stale\n" % base
    answers = []
    for retry_sleep, sleep_code in (("7", 0), (None, 0), ("", 1), (None, 1)):
        cwd = tmp_path / ("%s-%d" % (retry_sleep, sleep_code))
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        if retry_sleep is None:
            monkeypatch.delenv("VERI_FETCH_RETRY_SLEEP", raising=False)
        else:
            monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", retry_sleep)
        calls, lock = fake_locked_fetch(monkeypatch, sleep_code)
        code = run_conductor.main(["4242"])
        captured = capfdbinary.readouterr()
        fetches = [call for call in calls if call[:1] == ["git"] and call[3:4] == ["fetch"]]
        sleeps = [call for call in calls if call[:1] in (["sleep"], ["time.sleep"])]
        answers.append((code, captured.out, captured.err, len(fetches), sleeps, list(cwd.iterdir())))
    assert answers == [
        (2, b"", (lock * 60 + "run-conductor: another process holds the ref lock\n" + refusal).encode(), 60, [["sleep", "7"]] * 59, []),
        (2, b"", (lock * 60 + "run-conductor: another process holds the ref lock\n" + refusal).encode(), 60, [["sleep", "1"]] * 59, []),
        (1, b"", lock.encode(), 1, [["sleep", "1"]], []),
        (1, b"", lock.encode(), 1, [["sleep", "1"]], []),
    ]


def test_main_retries_git_2_53_reference_already_exists_fetch_as_a_held_ref_lock_at_most_60_fetches_and_59_sleeps_then_refuses_issue_1306(
        tmp_path, monkeypatch, capfdbinary):
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.delenv("VERI_FETCH_RETRY_SLEEP", raising=False)
    monkeypatch.chdir(tmp_path)
    base = str(SCRIPTS.parent)
    run_conductor = importlib.import_module("veri.run_conductor")
    refusal = "run-conductor: fetch of origin failed in '%s' — refusing to run a skill that may be stale\n" % base
    calls, lock = fake_locked_fetch(
        monkeypatch, 0, "error: fetching ref refs/remotes/origin/master failed: reference already exists\n")

    code = run_conductor.main(["4242"])

    captured = capfdbinary.readouterr()
    fetches = [call for call in calls if call[:1] == ["git"] and call[3:4] == ["fetch"]]
    sleeps = [call for call in calls if call[:1] in (["sleep"], ["time.sleep"])]
    assert (code, captured.out, captured.err, len(fetches), sleeps, list(tmp_path.iterdir())) == (
        2, b"", (lock * 60 + "run-conductor: another process holds the ref lock\n" + refusal).encode(),
        60, [["sleep", "1"]] * 59, [])


def test_4816_main_retries_a_held_ref_lock_fetch_at_most_the_fetches_VERI_FETCH_RETRIES_sets_then_refuses(
        tmp_path, monkeypatch, capfdbinary):
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.setenv("VERI_FETCH_RETRIES", "3")
    monkeypatch.delenv("VERI_FETCH_RETRY_SLEEP", raising=False)
    monkeypatch.chdir(tmp_path)
    base = str(SCRIPTS.parent)
    run_conductor = importlib.import_module("veri.run_conductor")
    refusal = "run-conductor: fetch of origin failed in '%s' — refusing to run a skill that may be stale\n" % base
    calls, lock = fake_locked_fetch(monkeypatch, 0)

    code = run_conductor.main(["4242"])

    captured = capfdbinary.readouterr()
    fetches = [call for call in calls if call[:1] == ["git"] and call[3:4] == ["fetch"]]
    sleeps = [call for call in calls if call[:1] in (["sleep"], ["time.sleep"])]
    assert (code, captured.err, len(fetches), sleeps) == (
        2, (lock * 3 + "run-conductor: another process holds the ref lock\n" + refusal).encode(), 3, [["sleep", "1"]] * 2)


def test_main_refuses_a_fetch_failing_with_neither_ref_lock_wording_at_once_without_naming_the_ref_lock_issue_1306(
        tmp_path, monkeypatch, capfdbinary):
    monkeypatch.setenv("VERI_BASH_MAJOR", "5")
    monkeypatch.setenv("VERI_PYTHON_VERSION", "3.12.0")
    monkeypatch.delenv("VERI_FETCH_RETRY_SLEEP", raising=False)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    calls = fake_git(monkeypatch, 128, "fatal: couldn't find remote ref refs/heads/main\n")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err
    fetches = [call for call in calls if call[:1] == ["git"] and call[3:4] == ["fetch"]]
    sleeps = [call for call in calls if call[:1] in (["sleep"], ["time.sleep"])]
    assert (code, len(fetches), sleeps, b"lock" in err) == (2, 1, [], False), err


def fetch_faked_run(tmp_path, monkeypatch):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "0")
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_env(monkeypatch, True, True, None)
    answer, calls = subprocess.run, []
    cwd = tmp_path / "caller"
    cwd.mkdir()
    return run_conductor, launches, answer, calls, cwd


def run_with_the_first_fetches_losing_a_ref_lock(locked_fetches, tmp_path, monkeypatch, run_cli, interval="0"):
    run_conductor, launches, answer, calls, cwd = fetch_faked_run(tmp_path, monkeypatch)
    if interval is None:
        monkeypatch.delenv("VERI_FETCH_RETRY_SLEEP", raising=False)
    lock = "error: cannot lock ref 'refs/remotes/origin/main': is at 1111111 but expected 2222222\n"
    tip, prompts = "3333333333333333333333333333333333333333", []

    def lock_held_for_the_first_fetches(args, *rest, **kwargs):
        args = list(args)
        calls.append(args)
        if args[3:] == ["fetch", "-q", "origin"] and len([c for c in calls if c[3:4] == ["fetch"]]) <= locked_fetches:
            return subprocess.CompletedProcess(args, 1, "", lock)
        if args[3:] == ["rev-parse", "refs/remotes/origin/HEAD"]:
            return subprocess.CompletedProcess(args, 0, tip + "\n", "")
        if args[:1] == ["sleep"]:
            return subprocess.CompletedProcess(args, 0)
        if args[:1] == ["fake-claude"]:
            prompts.append(kwargs["input"].decode())
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", lock_held_for_the_first_fetches)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    fetches = [call for call in calls if call[3:4] == ["fetch"]]
    sleeps = [call for call in calls if call[:1] == ["sleep"]]
    assert (code, len(fetches), sleeps, len(launches), "fetch of origin failed" in stderr) == (
        0, locked_fetches + 1, [["sleep", interval or "1"]] * locked_fetches, 1, False), stderr
    assert ["Pinned skill commit (name it in the plan comment): %s" % tip in prompt for prompt in prompts] == [True]


def test_cli_a_fetch_of_origin_that_loses_a_ref_lock_held_by_another_process_is_retried_once_the_lock_is_released_and_the_conductor_starts_886(
        tmp_path, monkeypatch, run_cli):
    run_with_the_first_fetches_losing_a_ref_lock(1, tmp_path, monkeypatch, run_cli)


def test_cli_with_veri_fetch_retry_sleep_unset_a_locked_fetch_is_retried_after_waiting_1_s_the_default_interval_900(
        tmp_path, monkeypatch, run_cli):
    run_with_the_first_fetches_losing_a_ref_lock(1, tmp_path, monkeypatch, run_cli, interval=None)


def test_cli_a_fetch_of_origin_whose_ref_lock_is_still_held_when_the_second_fetch_runs_keeps_retrying_until_the_lock_is_released_and_the_conductor_starts_886(
        tmp_path, monkeypatch, run_cli):
    run_with_the_first_fetches_losing_a_ref_lock(2, tmp_path, monkeypatch, run_cli)


def run_with_the_one_fetch_failing(fetch_stderr, tmp_path, monkeypatch, run_cli):
    run_conductor, launches, answer, calls, cwd = fetch_faked_run(tmp_path, monkeypatch)

    def fetch_fails_with_no_lock(args, *rest, **kwargs):
        args = list(args)
        calls.append(args)
        if args[3:] == ["fetch", "-q", "origin"]:
            return subprocess.CompletedProcess(args, 128, "", fetch_stderr)
        if args[:1] == ["sleep"]:
            return subprocess.CompletedProcess(args, 0)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", fetch_fails_with_no_lock)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    fetches = [call for call in calls if call[3:4] == ["fetch"]]
    sleeps = [call for call in calls if call[:1] == ["sleep"]]
    assert (code, len(fetches), sleeps, launches, "fetch of origin failed" in stderr) == (
        2, 1, [], [], True), stderr


def test_cli_a_fetch_of_origin_that_fails_for_a_reason_other_than_a_ref_lock_is_refused_with_exit_2_after_one_fetch_without_waiting_for_any_retry_1012(
        tmp_path, monkeypatch, run_cli):
    run_with_the_one_fetch_failing(
        "fatal: unable to access 'x': Could not resolve host: origin.invalid\n", tmp_path, monkeypatch, run_cli)


def clone_behind_origin_holding_a_ref_lock(tmp_path, monkeypatch, name):
    remote, _ = skill_clone(tmp_path, monkeypatch, name + "_remote", {"SKILL.md": "# the committed procedure\n"},
                            directory="remote")
    clone = clone_behind_origin(tmp_path, remote, "SKILL.md")
    branch = subprocess.run(["git", "-C", str(remote), "symbolic-ref", "--short", "HEAD"], capture_output=True,
                            text=True, check=True).stdout.strip()
    lock = clone / ".git" / "refs" / "remotes" / "origin" / (branch + ".lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.touch()
    return head_commit(remote), lock, load_run_conductor(name + "_clone", clone), caller_repository(tmp_path)


@pytest.mark.process("a real ref lock file held against the skill clone's real git fetch of a real origin, released by the sleep between retries, and git archive and tar materialising origin's tip")
def test_cli_a_ref_lock_that_outlives_five_back_to_back_fetches_and_is_released_only_while_the_run_waits_between_retries_still_lets_the_conductor_start_pinned_to_origins_tip_886(
        tmp_path, monkeypatch, run_cli):
    tip, lock, run_conductor, caller = clone_behind_origin_holding_a_ref_lock(tmp_path, monkeypatch, "run_conductor_lock")
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "0")
    run, prompts = subprocess.run, []

    def sleep_releases_the_lock(args, *a, **kwargs):
        args = list(args)
        if args[:1] == ["sleep"]:
            lock.unlink()
            return subprocess.CompletedProcess(args, 0)
        if args[:1] == ["fake-claude"]:
            prompts.append(kwargs["input"].decode())
            return subprocess.CompletedProcess(args, 0, None, None)
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", sleep_releases_the_lock)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, len(prompts), bool(prompts) and tip in prompts[0]) == (0, 1, True), stderr


def real_git_with_a_fake_claude_and_instant_sleep(monkeypatch, after_fetch=lambda fetches: None):
    run, prompts, fetches = subprocess.run, [], []

    def fake_claude_and_instant_sleep(args, *a, **kwargs):
        args = list(args)
        if args[:1] == ["sleep"]:
            return subprocess.CompletedProcess(args, 0)
        if args[:1] == ["fake-claude"]:
            prompts.append(kwargs["input"].decode())
            return subprocess.CompletedProcess(args, 0, None, None)
        done = run(args, *a, **kwargs)
        if args[3:4] == ["fetch"]:
            fetches.append(args)
            after_fetch(fetches)
        return done

    monkeypatch.setattr(subprocess, "run", fake_claude_and_instant_sleep)
    return prompts, fetches


@pytest.mark.process("a real ref lock file held against the skill clone's real git fetch of a real origin until the fifth fetch has run, and git archive and tar materialising origin's tip")
def test_cli_a_ref_lock_still_held_when_the_fifth_fetch_runs_and_released_only_after_it_lets_the_conductor_start_pinned_to_origins_tip_1012(
        tmp_path, monkeypatch, run_cli):
    tip, lock, run_conductor, caller = clone_behind_origin_holding_a_ref_lock(tmp_path, monkeypatch, "run_conductor_fifth_fetch")
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "0")
    prompts, fetches = real_git_with_a_fake_claude_and_instant_sleep(
        monkeypatch, lambda fetches: len(fetches) >= 5 and lock.unlink(missing_ok=True))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, len(prompts), bool(prompts) and tip in prompts[0]) == (0, 1, True), stderr


@pytest.mark.process("a real ref lock file held and never released against the skill clone's real git fetch of a real origin, whichever wording the installed git gives it")
def test_cli_a_ref_lock_that_is_never_released_makes_the_launch_refuse_with_exit_2_once_the_retry_bound_past_five_fetches_is_reached_launching_no_conductor_and_naming_the_ref_lock_whichever_wording_git_used_1012_1306(
        tmp_path, monkeypatch, run_cli):
    _, _, run_conductor, caller = clone_behind_origin_holding_a_ref_lock(tmp_path, monkeypatch, "run_conductor_never_released")
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "0")
    monkeypatch.setenv("VERI_FETCH_RETRIES", "6")
    prompts, fetches = real_git_with_a_fake_claude_and_instant_sleep(monkeypatch)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, prompts, len(fetches) > 5, "run-conductor: another process holds the ref lock" in stderr) == (
        2, [], True, True), stderr
