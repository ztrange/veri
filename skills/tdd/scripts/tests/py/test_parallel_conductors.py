"""In-process cases for veri/parallel_conductors.py, the module parallel-conductors.sh is a shim over."""
import importlib
import json
import pathlib
import shutil
import subprocess
import time

import pytest

from parallel_conductors_support import _boundaries

TUNABLES = ("VERI_PARALLEL", "VERI_MAX_ISSUES", "VERI_CONDUCTOR_CTX_BUDGET", "VERI_RUN_TIMEOUT",
            "VERI_POLL", "VERI_HEARTBEAT", "VERI_TIMEOUT", "VERI_STUCK_RETRIES", "VERI_GH_JSON")


@pytest.fixture
def parallel_conductors():
    return importlib.import_module("veri.parallel_conductors")


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_an_assistant_event_the_conductor_writes_in_two_pieces_still_prints_one_context_line_for_the_whole_event(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps(
        [{"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://github.com/o/r/pull/70"}]))
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    work.mkdir()
    monkeypatch.chdir(work)
    log = work / ".tdd" / "conductor-7.log"
    head = b'{"type":"assistant","message":{"role":"assistant",'
    tail = b'"usage":{"input_tokens":7,"cache_creation_input_tokens":3438,"cache_read_input_tokens":50000,"output_tokens":120}}}\n'
    sleeps_after_head = []

    def on_launch(sup):
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_bytes(head)

    def on_sleep(supervisors):
        if not supervisors or supervisors[-1].returncode is not None:
            return
        sleeps_after_head.append(time.monotonic())
        if len(sleeps_after_head) == 1:
            with open(log, "ab") as f:
                f.write(tail)
        elif len(sleeps_after_head) == 2:
            supervisors[-1].exit(0)

    _boundaries(monkeypatch, tmp_path, on_launch, on_sleep)

    code = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert len(sleeps_after_head) == 2
    assert [line for line in out.splitlines() if line.startswith("context ")] == ["context 7 53438"]
    assert code in (0, 1, 2, 3)


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_listing_with_no_labelled_open_issue_stops_with_nothing_solvable_and_returns_3(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    work.mkdir()
    monkeypatch.chdir(work)

    def on_launch(sup):
        raise AssertionError("nothing should launch when no labelled issue is open")

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(3, ""))

    code = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert code == 3
    assert "stopped: nothing solvable" in out.splitlines()


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_a_failing_removal_of_the_run_s_scratch_directory_at_exit_returns_2_and_leaves_parallel_exit_holding_the_code_written_before_it(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)
    monkeypatch.chdir(work)
    real_rmtree = shutil.rmtree
    removals = []

    def failing_rmtree(path, *args, **kwargs):
        removals.append(str(path))
        raise OSError("rm: %s: cannot remove" % path)

    def on_launch(sup):
        raise AssertionError("nothing should launch when no labelled issue is open")

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(3, ""))
    monkeypatch.setattr(shutil, "rmtree", failing_rmtree)

    code = parallel_conductors.main([])
    capsys.readouterr()
    monkeypatch.undo()
    for path in removals:
        real_rmtree(path, ignore_errors=True)

    assert code == 2
    assert removals, "the run's scratch directory was never removed"
    assert (work / ".tdd" / "parallel.exit").read_text() == "3\n"


@pytest.mark.parametrize("env, info, before, git_status, code, after", [
    ({}, None, None, 0, 3, ".tdd/*\n"),
    ({}, "dir", "", 0, 3, ".tdd/*\n"),
    ({}, "dir", "a\nb", 0, 3, "a\nb\n.tdd/*\n"),
    ({}, "dir", "a\nb\n", 0, 3, "a\nb\n.tdd/*\n"),
    ({}, "dir", "x.tdd/*\n.tdd/*x\n", 0, 3, "x.tdd/*\n.tdd/*x\n.tdd/*\n"),
    ({}, "dir", "a\n.tdd/*\nb", 0, 3, "a\n.tdd/*\nb"),
    ({"VERI_PARALLEL": "0"}, None, None, 0, 2, ".tdd/*\n"),
    ({"VERI_CONDUCTOR_CTX_BUDGET": "-1"}, "dir", "a", 0, 2, "a"),
    ({}, "dir", "a", 128, 2, "a"),
], ids=["no-info-dir", "empty", "no-final-newline", "final-newline", "not-a-whole-line",
        "present-already", "refused-tunable", "refused-budget", "git-128"])
@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_exclude_gains_tdd_once_as_a_whole_line_before_any_tunable_is_validated_and_git_failing_returns_2_with_no_parallel_exit(
        env, info, before, git_status, code, after, capsys, monkeypatch, tmp_path, parallel_conductors):
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    work.mkdir()
    monkeypatch.chdir(work)

    def on_launch(sup):
        raise AssertionError("nothing should launch when no labelled issue is open")

    _boundaries(monkeypatch, tmp_path, on_launch, lambda supervisors: None, solvable=(3, ""))
    exclude = tmp_path / "repo" / ".git" / "info" / "exclude"
    if info is None:
        shutil.rmtree(exclude.parent)
    if before is not None:
        exclude.write_bytes(before.encode())
    faked_run, faked_check_output = subprocess.run, subprocess.check_output

    def git_failing(args):
        return pathlib.Path(args[0]).name == "git" and git_status

    def run(args, *rest, **kwargs):
        if not git_failing(args):
            return faked_run(args, *rest, **kwargs)
        if kwargs.get("check"):
            raise subprocess.CalledProcessError(git_status, args)
        text = kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")
        return subprocess.CompletedProcess(args, git_status, "" if text else b"", "" if text else b"")

    def check_output(args, *rest, **kwargs):
        if git_failing(args):
            raise subprocess.CalledProcessError(git_status, args)
        return faked_check_output(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "check_output", check_output)

    returned = parallel_conductors.main([])
    capsys.readouterr()

    written = exclude.read_bytes().decode() if exclude.is_file() else None
    assert (returned, written) == (code, after)
    assert (work / ".tdd" / "parallel.exit").is_file() == (git_status == 0)


@pytest.mark.process("a faked supervise.sh over a VERI_GH_JSON listing, with the start of solvable-issues.sh refused")
def test_the_full_answer_is_the_same_when_starting_solvable_issues_sh_as_a_process_is_refused(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text(json.dumps([
        {"isCrossRepository": False, "body": "Closes #7", "isDraft": False, "url": "https://example.test/pull/7"}]))
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "7\n"))
    answered = subprocess.run

    def refusing(args, *rest, **kwargs):
        if pathlib.Path(args[0]).name == "solvable-issues.sh":
            raise PermissionError("starting %s is refused" % args[0])
        return answered(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", refusing)

    code, out, err = run_cli(parallel_conductors, [], cwd=work, env={"VERI_RUN_TIMEOUT": "60", "VERI_GH_JSON": str(gh)})

    assert (code, out.splitlines(), err) == (
        0, ["#7 — done https://example.test/pull/7", "stopped: nothing solvable"], "")


@pytest.mark.parametrize("name", ["VERI_LABEL", "VERI_PRIORITY_LABEL"])
@pytest.mark.process("a faked supervise.sh over a VERI_GH_JSON listing, with the start of solvable-issues.sh refused")
def test_an_empty_label_is_a_selection_that_could_not_answer_when_starting_solvable_issues_sh_as_a_process_is_refused(
        name, monkeypatch, tmp_path, parallel_conductors, run_cli):
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    work = tmp_path / "repo"
    (work / ".tdd").mkdir(parents=True)

    _boundaries(monkeypatch, tmp_path, lambda sup: sup.exit(0), lambda supervisors: None, solvable=(0, "7\n"))
    answered = subprocess.run

    def refusing(args, *rest, **kwargs):
        if pathlib.Path(args[0]).name == "solvable-issues.sh":
            raise PermissionError("starting %s is refused" % args[0])
        return answered(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", refusing)

    code, out, err = run_cli(parallel_conductors, [], cwd=work, env={"VERI_GH_JSON": str(gh), name: ""})

    assert (code, out.splitlines(), err, (work / ".tdd" / "parallel.exit").read_text()) == (
        2, ["stopped: solvable-issues.sh could not answer"],
        "solvable-issues: %s is set but empty: name a label or leave it unset\n" % name, "2\n")


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_the_log_is_followed_as_bytes_waiting_veri_poll_seconds_for_it_joining_a_partial_line_reading_once_after_supervise_dies_and_dropping_an_unterminated_last_line(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.setenv("VERI_POLL", "3")
    gh = tmp_path / "gh"
    gh.mkdir()
    (gh / "prs.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(gh))
    work = tmp_path / "repo"
    work.mkdir()
    monkeypatch.chdir(work)
    log = work / ".tdd" / "conductor-7.log"

    def assistant(read, creation):
        return (b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":%d,'
                b'"cache_read_input_tokens":%d}}}' % (creation, read))

    first = assistant(100, 1)
    ticks = [0]

    def on_sleep(supervisors):
        sup = supervisors[-1]
        if sup.returncode is not None:
            return
        ticks[0] += 1
        if ticks[0] == 1:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_bytes(b'{"type":"system","text":"\xff\xfe caf\xe9"}\n' + first[:20])
        elif ticks[0] == 2:
            with open(log, "ab") as f:
                f.write(first[20:] + b"\n" + assistant(200, 2) + b"\n" + assistant(300, 3))
            sup.exit(0)

    _boundaries(monkeypatch, tmp_path, lambda sup: None, on_sleep)
    faked_sleep = time.sleep
    slept = []

    def recording_sleep(seconds):
        slept.append(float(seconds))
        faked_sleep(seconds)

    monkeypatch.setattr(time, "sleep", recording_sleep)

    code = parallel_conductors.main([])
    out, _ = capsys.readouterr()

    assert (slept, [line for line in out.splitlines() if line.startswith("context ")]) == (
        [3.0, 3.0], ["context 7 101", "context 7 202"])
    assert code in (0, 1, 2, 3)


@pytest.mark.process("solvable-issues.sh started for real over a VERI_GH_JSON listing")
def test_help_prints_a_usage_line_naming_continue_on_bail_as_its_one_argument_and_no_repo(parallel_conductors, run_cli):
    assert run_cli(parallel_conductors, ["--help"]) == (0, "usage: parallel-conductors.sh [--continue-on-bail]\n", "")
