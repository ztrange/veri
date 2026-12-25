"""In-process cases for veri/conductor_pin.py, the fetch, pin and snapshot stages."""
import ast
import concurrent.futures
import fcntl
import importlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time

import pytest

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]
for path in (SCRIPTS, SCRIPTS / "veri"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture
def pin():
    return importlib.import_module("veri.conductor_pin")


@pytest.fixture
def main_tree(tmp_path, monkeypatch):
    main = pathlib.Path(os.path.realpath(tmp_path))
    (main / ".git").mkdir()
    monkeypatch.chdir(main)
    monkeypatch.setenv("VERI_HOME", str(main / "home"))
    return main


def git_table(pin, monkeypatch, answers):
    """conductor_common.git answers each call from <answers>, {args: [(returncode, stdout, stderr), ...]}, the last
    answer of a list repeating; answers the list of args it was called with."""
    calls = []

    def git(base, *args, **kwargs):
        calls.append(args)
        queue = answers[args]
        returncode, stdout, stderr = queue.pop(0) if len(queue) > 1 else queue[0]
        return subprocess.CompletedProcess(args, returncode, stdout, stderr)

    monkeypatch.setattr(pin.conductor_common, "git", git)
    return calls


ORIGIN = ("remote", "get-url", "origin")
FETCH = ("fetch", "-q", "origin")
LS_REMOTE = ("ls-remote", "--symref", "origin", "HEAD")
ORIGIN_HEAD = "refs/remotes/origin/HEAD"
ORIGIN_TRUNK = "refs/remotes/origin/trunk"
OK = (0, "", "")
NO = (1, "", "")


def verify(ref):
    return ("rev-parse", "-q", "--verify", ref)


def test_fetch_stage_takes_head_without_asking_git_anything_while_git_cannot_reach_origin(pin, monkeypatch):
    calls = git_table(pin, monkeypatch, {})

    assert (pin.fetch_stage("/b", True), calls) == (("HEAD", None), [])


def test_fetch_stage_takes_head_in_a_clone_with_no_origin(pin, monkeypatch):
    calls = git_table(pin, monkeypatch, {ORIGIN: [NO]})

    assert (pin.fetch_stage("/b", False), calls) == (("HEAD", None), [ORIGIN])


def test_fetch_stage_ends_the_launch_with_the_status_of_a_failed_fetch(pin, monkeypatch, capsys):
    git_table(pin, monkeypatch, {ORIGIN: [OK], FETCH: [(128, "", "fatal: unreachable\n")]})

    assert pin.fetch_stage("/b", False) == (None, 2)
    assert capsys.readouterr().err == (
        "fatal: unreachable\nrun-conductor: fetch of origin failed in '/b'"
        " — refusing to run a skill that may be stale\n")


def test_fetch_stage_takes_origins_head_when_it_verifies(pin, monkeypatch):
    git_table(pin, monkeypatch, {ORIGIN: [OK], FETCH: [OK], verify(ORIGIN_HEAD): [OK]})

    assert pin.fetch_stage("/b", False) == (ORIGIN_HEAD, None)


def test_fetch_stage_takes_the_default_branch_origin_names_when_origins_head_is_unset(pin, monkeypatch):
    git_table(pin, monkeypatch, {ORIGIN: [OK], FETCH: [OK], verify(ORIGIN_HEAD): [NO],
                                 LS_REMOTE: [(0, "ref: refs/heads/trunk\tHEAD\nabc\tHEAD\n", "")],
                                 verify(ORIGIN_TRUNK): [OK]})

    assert pin.fetch_stage("/b", False) == (ORIGIN_TRUNK, None)


@pytest.mark.parametrize("answers, why", [
    ({LS_REMOTE: [(128, "", "")]}, ""),
    ({LS_REMOTE: [(0, "abc\tHEAD\n", "")]}, "origin names no default branch"),
    ({LS_REMOTE: [(0, "ref: refs/heads/trunk\tHEAD\n", "")], verify(ORIGIN_TRUNK): [NO]},
     "origin's default branch 'trunk' has no refs/remotes/origin/trunk"),
])
def test_fetch_stage_exits_2_when_origin_gives_no_revision_to_pin(pin, monkeypatch, capsys, answers, why):
    git_table(pin, monkeypatch, {ORIGIN: [OK], FETCH: [OK], verify(ORIGIN_HEAD): [NO], **answers})
    refusal = ("run-conductor: refs/remotes/origin/HEAD is not set in '/b' and %s — refusing to run unpinned\n" % why
               if why else "")

    assert pin.fetch_stage("/b", False) == (None, 2)
    assert capsys.readouterr().err == refusal


def test_held_ref_lock_names_gits_two_wordings_of_a_held_ref_lock(pin):
    assert pin.HELD_REF_LOCK == ("cannot lock ref", "reference already exists")


def sleeps(monkeypatch, fake_processes, returncode=0):
    slept = []

    def sleep(line, **kwargs):
        slept.append(fake.argvs[-1])
        return returncode, "", ""

    fake = fake_processes.answers({"sleep ": sleep})
    monkeypatch.setenv("VERI_FETCH_RETRIES", "3")
    monkeypatch.setenv("VERI_FETCH_RETRY_SLEEP", "7")
    return slept


@pytest.mark.parametrize("wording", ["cannot lock ref", "reference already exists"])
def test_fetch_origin_retries_a_fetch_a_held_ref_lock_refused(
        pin, monkeypatch, fake_processes, capsys, wording):
    slept = sleeps(monkeypatch, fake_processes)
    calls = git_table(pin, monkeypatch, {FETCH: [(1, "", "error: %s\n" % wording), OK]})

    assert (pin.fetch_origin("/b"), calls, slept) == (None, [FETCH, FETCH], [["sleep", "7"]])
    assert capsys.readouterr().err == "error: %s\n" % wording


def test_fetch_origin_exits_2_naming_the_lock_once_the_retries_are_spent(pin, monkeypatch, fake_processes, capsys):
    slept = sleeps(monkeypatch, fake_processes)
    calls = git_table(pin, monkeypatch, {FETCH: [(1, "", "cannot lock ref\n")]})

    assert (pin.fetch_origin("/b"), len(calls), len(slept)) == (2, 3, 2)
    assert capsys.readouterr().err.endswith(
        "cannot lock ref\nrun-conductor: another process holds the ref lock\nrun-conductor: fetch of origin failed"
        " in '/b' — refusing to run a skill that may be stale\n")


def test_fetch_origin_exits_1_when_the_wait_between_retries_fails(pin, monkeypatch, fake_processes):
    sleeps(monkeypatch, fake_processes, returncode=1)
    calls = git_table(pin, monkeypatch, {FETCH: [(1, "", "cannot lock ref\n")]})

    assert (pin.fetch_origin("/b"), calls) == (1, [FETCH])


def test_verifies_holds_only_when_git_verifies_the_ref(pin, monkeypatch):
    calls = git_table(pin, monkeypatch, {verify("yes"): [OK], verify("no"): [NO]})

    assert (pin.verifies("/b", "yes"), pin.verifies("/b", "no")) == (True, False)
    assert calls == [verify("yes"), verify("no")]


def test_refuse_unpinned_says_why_and_answers_2(pin, capsys):
    assert pin.refuse_unpinned("/b", "because") == 2
    assert capsys.readouterr().err == (
        "run-conductor: refs/remotes/origin/HEAD is not set in '/b' and because — refusing to run unpinned\n")


def snapshot(pin, kind, commit="c" * 40, message="", code=0):
    return importlib.import_module("skill_pin").Snapshot(kind, commit, "", message, code)


def state_of(main):
    return {path.name: path.read_text() for path in (main / ".tdd").iterdir() if path.is_file()}


def test_pin_stage_of_a_refused_snapshot_seeds_the_gitignore_and_answers_its_message_and_code(
        pin, main_tree, capsys):
    status = pin.pin_stage("4242", snapshot(pin, "refused", None, "refused: no\n", 2))

    assert (status, capsys.readouterr().err) == (2, "refused: no\n")
    assert state_of(main_tree) == {".gitignore": pin.run_pins.gitignore_seed()}


def test_pin_stage_of_a_kept_snapshot_leaves_a_gitignore_already_there_and_writes_no_pin(pin, main_tree):
    (main_tree / ".tdd").mkdir()
    (main_tree / ".tdd" / ".gitignore").write_text("mine\n")

    assert pin.pin_stage("4242", snapshot(pin, "kept")) is None
    assert state_of(main_tree) == {".gitignore": "mine\n"}


def test_pin_stage_of_a_first_pin_records_the_commit_and_consumes_the_released_marker(pin, main_tree, monkeypatch):
    monkeypatch.setenv("VERI_SKIP_VERIFY", "beside")
    monkeypatch.setenv("VERI_BASELINE_FULL_TIER", "always")
    (main_tree / ".tdd").mkdir()
    (main_tree / ".tdd" / "issue-4242-released").write_text("")

    assert pin.pin_stage("4242", snapshot(pin, "first")) is None
    state = state_of(main_tree)
    assert (state["issue-4242-skill-commit"], "issue-4242-released" in state) == ("c" * 40 + "\n", False)
    assert (state["issue-4242" + pin.run_pins.SKIP_VERIFY],
            state["issue-4242" + pin.run_pins.BASELINE_FULL_TIER]) == ("beside\n", "always\n")
    assert not (main_tree / ".tdd" / "wt").exists()


def test_pin_stage_of_a_re_pin_logs_skill_repin_with_the_commit_in_the_runs_worktree(pin, main_tree):
    assert pin.pin_stage("4242", snapshot(pin, "repin")) is None

    log = main_tree / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()]
    assert [(e["event"], e["commit"]) for e in events] == [("skill-repin", "c" * 40)]


@pytest.mark.parametrize("tar_code, archive_code, answer", [(0, 0, 0), (0, 128, 128), (2, 128, 2)])
def test_extract_pipes_git_archive_of_the_commit_into_tar_and_answers_tars_failure_before_gits(
        pin, fake_processes, tar_code, archive_code, answer):
    started = []

    def answering(code):
        def answered(line, **kwargs):
            started.append(fake.argvs[-1])
            return code, "", ""
        return answered

    fake = fake_processes.answers({"git ": answering(archive_code), "tar ": answering(tar_code)})

    assert pin.extract("/b", "abc", "/snap") == answer
    assert started == [["git", "-C", "/b", "archive", "abc", "."], ["tar", "-x", "-C", "/snap"]]


@pytest.fixture
def scratch(main_tree, monkeypatch):
    directory = main_tree / "tmp"
    directory.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(directory))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "false")
    (main_tree / ".tdd").mkdir()
    return directory


def extracting(pin, monkeypatch, status):
    def extract(base, commit, snapshot):
        with io.open(os.path.join(snapshot, "SKILL.md"), "w") as skill:
            skill.write("# skill\n")
        return status

    monkeypatch.setattr(pin, "extract", extract)
    monkeypatch.setattr(pin.conductor_common, "is_registered_worktree", lambda issue: False)


def launching(pin, monkeypatch, probe):
    launches = []

    def launch(base, issue, commit, **kwargs):
        launches.append((issue, commit, kwargs))
        return probe(base)

    monkeypatch.setattr(pin.conductor_launch, "launch", launch)
    return launches


PINNED = {"VERI_SKILL_CLONE": "/b", "VERI_SKILL_COMMIT": "abc"}


def test_snapshot_run_stage_launches_from_the_snapshot_with_the_pin_exported_and_removes_it(
        pin, scratch, monkeypatch, capsys):
    extracting(pin, monkeypatch, 0)
    seen = []
    launches = launching(pin, monkeypatch, lambda base: seen.append(sorted(os.listdir(base))) or 3)

    assert pin.snapshot_run_stage("4242", "claim", PINNED) == 3
    assert (launches, seen) == ([("4242", "abc", {"claim": "claim", **PINNED})], [[".veri-snapshot", "SKILL.md"]])
    assert (os.listdir(scratch), capsys.readouterr().err) == ([], "")


@pytest.mark.parametrize("extracted, answer", [(1, 1), (3, 3), (128, 2)])
def test_snapshot_run_stage_launches_nothing_from_a_snapshot_it_could_not_extract(
        pin, scratch, monkeypatch, extracted, answer):
    extracting(pin, monkeypatch, extracted)
    launches = launching(pin, monkeypatch, lambda base: 0)

    assert pin.snapshot_run_stage("4242", None, PINNED) == answer
    assert (launches, os.listdir(scratch)) == ([], [])


def test_snapshot_run_stage_exits_2_when_the_snapshot_changed_during_the_run(
        pin, main_tree, scratch, monkeypatch, capsys):
    extracting(pin, monkeypatch, 0)

    def add_a_file(base):
        os.chmod(base, 0o700)
        with open(os.path.join(base, "stray"), "w"):
            pass
        return 0

    launching(pin, monkeypatch, add_a_file)

    assert pin.snapshot_run_stage("4242", None, PINNED) == 2
    assert capsys.readouterr().err == "run-conductor: the skill snapshot changed during the run\n"
    log = main_tree / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines()]
    assert [(e["event"], e["path"]) for e in events] == [("snapshot-changed", "stray")]
    assert os.listdir(scratch) == []


def test_snapshot_run_stage_of_a_relaunch_waits_out_the_earlier_launch_and_keeps_its_own_snapshot_6379(
        pin, scratch, monkeypatch, capsys):
    conductor_ended, removing, release = threading.Event(), threading.Event(), threading.Event()
    second_thread = threading.current_thread()
    seen, waits = [], []

    def extract(base, commit, snapshot):
        with io.open(os.path.join(snapshot, "SKILL.md"), "w") as skill:
            skill.write(commit)
        return 0

    def launch(base, issue, commit, **kwargs):
        if commit == "first":
            conductor_ended.set()
            return 3
        release.set()
        concurrent.futures.wait([first], 5)
        seen.append((sorted(os.listdir(base)), pathlib.Path(base, "SKILL.md").read_text()))
        return 4

    def pause_before_the_first_removal(path):
        if threading.current_thread() is not second_thread and conductor_ended.is_set():
            removing.set()
            release.wait(5)
        return real_remove(path)

    def run(commit):
        try:
            return pin.snapshot_run_stage("4242", None, {**PINNED, "VERI_SKILL_COMMIT": commit})
        except OSError as error:
            return type(error).__name__

    real_remove = pin.pinned_scripts.remove_tree
    monkeypatch.setattr(pin, "extract", extract)
    monkeypatch.setattr(pin.conductor_common, "is_registered_worktree", lambda issue: False)
    monkeypatch.setattr(pin.conductor_launch, "launch", launch)
    monkeypatch.setattr(pin.pinned_scripts, "remove_tree", pause_before_the_first_removal)
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        first = pool.submit(run, "first")
        assert removing.wait(5)

        def let_the_first_launch_finish(seconds):
            waits.append(seconds)
            assert len(waits) < 100
            release.set()
            concurrent.futures.wait([first], 5)

        monkeypatch.setattr(time, "sleep", let_the_first_launch_finish)
        second = run("second")
        release.set()
        codes = (first.result(5), second)

    assert (codes, seen, capsys.readouterr().err) == ((3, 4), [([".veri-snapshot", "SKILL.md"], "second")], "")


def test_snapshot_run_stage_of_a_launch_arriving_before_the_first_locks_its_snapshot_waits_for_it_6379(
        pin, scratch, monkeypatch, capsys):
    made, release = threading.Event(), threading.Event()
    seen = {}
    waits = []

    def extract(base, commit, snapshot):
        with io.open(os.path.join(snapshot, "SKILL.md"), "w") as skill:
            skill.write(commit)
        return 0

    def launch(base, issue, commit, **kwargs):
        seen[commit] = (sorted(os.listdir(base)), pathlib.Path(base, "SKILL.md").read_text())
        return 0

    def pause_after_the_first_snapshot_is_made(worktree):
        snapshot = real_make(worktree)
        if not made.is_set():
            made.set()
            release.wait(5)
        return snapshot

    def run(commit):
        try:
            return pin.snapshot_run_stage("4242", None, {**PINNED, "VERI_SKILL_COMMIT": commit})
        except OSError as error:
            return type(error).__name__

    real_make = pin.pinned_scripts.make_snapshot
    monkeypatch.setattr(pin, "extract", extract)
    monkeypatch.setattr(pin.conductor_common, "is_registered_worktree", lambda issue: False)
    monkeypatch.setattr(pin.conductor_launch, "launch", launch)
    monkeypatch.setattr(pin.pinned_scripts, "make_snapshot", pause_after_the_first_snapshot_is_made)
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        first = pool.submit(run, "first")
        assert made.wait(5)

        def let_the_first_launch_finish(seconds):
            waits.append(seconds)
            assert len(waits) < 100
            release.set()
            concurrent.futures.wait([first], 5)

        monkeypatch.setattr(time, "sleep", let_the_first_launch_finish)
        second = run("second")
        release.set()
        codes = (first.result(5), second)

    complete = [".veri-snapshot", "SKILL.md"]
    assert (codes, seen, capsys.readouterr().err) == (
        (0, 0), {"first": (complete, "first"), "second": (complete, "second")}, "")


@pytest.mark.parametrize("paused", ["before its try at a lock an ended launch held", "after it saw the lock free"])
def test_snapshot_run_stage_of_two_launches_that_both_see_the_lock_free_leaves_each_its_own_snapshot_6379(
        pin, scratch, monkeypatch, capsys, paused):
    arrived, release, second_ended = threading.Event(), threading.Event(), threading.Event()
    second_thread = threading.current_thread()
    seen, waits, started, tried = {}, [], [], set()

    def extract(base, commit, snapshot):
        with io.open(os.path.join(snapshot, "SKILL.md"), "w") as skill:
            skill.write(commit)
        return 0

    def launch(base, issue, commit, **kwargs):
        seen[commit] = (sorted(os.listdir(base)), pathlib.Path(base, "SKILL.md").read_text())
        if commit == "first":
            arrived.set()
            release.wait(5)
        else:
            release.set()
            if "first" in seen:
                concurrent.futures.wait(started, 5)
        return 0

    def let_the_other_launch_finish(seconds):
        waits.append(seconds)
        assert len(waits) < 100
        if threading.current_thread() is second_thread:
            release.set()
            concurrent.futures.wait(started, 5)
        else:
            arrived.set()
            second_ended.wait(5)

    def run(commit):
        try:
            return pin.snapshot_run_stage("4242", None, {**PINNED, "VERI_SKILL_COMMIT": commit})
        except OSError as error:
            return type(error).__name__

    def let_the_first_launch_in():
        if not started:
            started.append(pool.submit(run, "first"))
            assert arrived.wait(5)

    def flock(handle, operation):
        if threading.current_thread() is second_thread:
            if paused == "before its try at a lock an ended launch held" and not started:
                os.rmdir(snapshot)
                let_the_first_launch_in()
            tried.add(handle)
        return real_flock(handle, operation)

    def close(handle):
        real_close(handle)
        if threading.current_thread() is second_thread and handle in tried:
            tried.remove(handle)
            let_the_first_launch_in()

    real_flock, real_close = fcntl.flock, os.close
    snapshot = pin.pinned_scripts.snapshot_path(pin.run_worktree("4242"))
    os.mkdir(snapshot)
    monkeypatch.setattr(pin, "extract", extract)
    monkeypatch.setattr(pin.conductor_common, "is_registered_worktree", lambda issue: False)
    monkeypatch.setattr(pin.conductor_launch, "launch", launch)
    monkeypatch.setattr(time, "sleep", let_the_other_launch_finish)
    monkeypatch.setattr(fcntl, "flock", flock)
    monkeypatch.setattr(os, "close", close)
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        second = run("second")
        second_ended.set()
        release.set()
        codes = (started[0].result(5), second)

    complete = [".veri-snapshot", "SKILL.md"]
    assert (codes, seen, capsys.readouterr().err) == (
        (0, 0), {"first": (complete, "first"), "second": (complete, "second")}, "")


def test_snapshot_run_stage_gives_up_on_an_earlier_launch_that_never_finishes_after_60_seconds_6379(
        pin, scratch, monkeypatch, capsys):
    extracting(pin, monkeypatch, 0)
    launches = launching(pin, monkeypatch, lambda base: 0)
    path = pin.pinned_scripts.snapshot_path(pin.run_worktree("4242"))
    os.mkdir(path)
    pathlib.Path(path, "SKILL.md").write_text("earlier")
    held = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    fcntl.flock(held, fcntl.LOCK_EX)
    now = [1000.0]

    class StillWaiting(Exception):
        pass

    def advance(seconds):
        now[0] += seconds
        if now[0] > 1600.0:
            raise StillWaiting

    monkeypatch.setattr(time, "sleep", advance)
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    monkeypatch.setattr(time, "time", lambda: now[0])
    try:
        status = pin.snapshot_run_stage("4242", None, PINNED)
    except StillWaiting:
        status = "still waiting"
    finally:
        os.close(held)
    lines = capsys.readouterr().err.splitlines()

    assert (status, launches, pathlib.Path(path, "SKILL.md").read_text(), len(lines)) == (2, [], "earlier", 1)
    assert 60 <= now[0] - 1000.0 <= 61
    assert "waited" in lines[0] and "earlier launch of run 4242 to finish with its snapshot" in lines[0]
    assert path in lines[0]


def test_snapshot_run_stage_removes_a_killed_launchs_leftover_snapshot_without_waiting_6379(
        pin, scratch, monkeypatch, capsys):
    path = pathlib.Path(pin.pinned_scripts.snapshot_path(pin.run_worktree("4242")))
    path.mkdir()
    (path / "stray").write_text("")
    pin.pinned_scripts.make_read_only(str(path))
    extracting(pin, monkeypatch, 0)
    seen, waits = [], []
    launching(pin, monkeypatch, lambda base: seen.append(sorted(os.listdir(base))) or 3)
    monkeypatch.setattr(pin.time, "sleep", waits.append)

    assert pin.snapshot_run_stage("4242", None, PINNED) == 3
    assert (seen, waits) == ([[".veri-snapshot", "SKILL.md"]], [])
    assert (os.listdir(scratch), capsys.readouterr().err) == ([], "")


@pytest.mark.parametrize("module, call", [(os, "open"), (fcntl, "flock")])
def test_hold_snapshot_makes_the_snapshot_again_when_it_is_removed_before_it_is_held_6379(
        pin, scratch, monkeypatch, module, call):
    path = pin.pinned_scripts.snapshot_path(pin.run_worktree("4242"))
    real, removed = getattr(module, call), []

    def remove_then_call(*args):
        if not removed:
            removed.append(os.rmdir(path))
        return real(*args)

    monkeypatch.setattr(module, call, remove_then_call)
    snapshot, held = pin.hold_snapshot(pin.run_worktree("4242"))
    kept = os.path.samestat(os.fstat(held), os.lstat(snapshot))
    os.close(held)

    assert (snapshot, kept, len(removed)) == (path, True, 1)


@pytest.mark.parametrize("target", ["elsewhere", "nowhere"])
def test_hold_snapshot_refuses_a_symlink_at_the_snapshot_path_6379(pin, scratch, target):
    (scratch / "elsewhere").mkdir()
    (scratch / "elsewhere" / "kept").write_text("")
    os.symlink(scratch / target, pin.pinned_scripts.snapshot_path(pin.run_worktree("4242")))

    with pytest.raises(NotADirectoryError):
        pin.hold_snapshot(pin.run_worktree("4242"))
    assert os.listdir(scratch / "elsewhere") == ["kept"]


def test_conductor_pin_never_imports_run_conductor():
    tree = ast.parse((SCRIPTS / "veri" / "conductor_pin.py").read_text())
    imported = [alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names]
    imported += [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]

    assert [name for name in imported if "run_conductor" in name] == []
