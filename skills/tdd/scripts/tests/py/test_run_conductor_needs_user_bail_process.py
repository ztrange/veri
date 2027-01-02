"""Cases for the needs-user bail and state labels run-conductor.sh writes around a conductor's run, and the events it carries."""
import importlib
import json
import os
import shutil
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_clone_support import (
    base_directories,
    caller_repository,
    clone_behind_origin,
    git_as_veri,
    head_commit,
    load_run_conductor,
    skill_clone,
)
from run_conductor_process_support import (
    conductor_that_prints,
    events_named,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    result_record,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


@pytest.fixture
def reaches_state_label_boundary():
    """Named by a case that exercises the launch's state-label clearing itself: it gets the real gh boundary."""


@pytest.mark.process("real git clone, fetch and archive of a scratch skill clone whose origin has moved on, and the real event.sh and supervise.sh run from the snapshot in a real caller repository")
@pytest.mark.tree_audit("every directory under scripts/ but tests/")
def test_cli_every_event_a_launched_run_writes_carries_origins_tip_as_skill_commit_and_the_prompt_names_it(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_events_remote", {"SKILL.md": "# the committed procedure\n"},
                            directory="remote", commit=False)
    shutil.copytree(SCRIPTS, remote / "scripts", symlinks=True, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("tests", "__pycache__", "run_conductor.py"))
    subprocess.run(["git", "init", "-q", str(remote)], check=True)
    subprocess.run(git_as_veri(remote) + ["add", "-A"], check=True)
    subprocess.run(git_as_veri(remote) + ["commit", "-q", "-m", "the skill commit"], check=True)
    clone = clone_behind_origin(tmp_path, remote, "scripts/supervise.sh")
    tip = head_commit(remote)
    run_conductor = load_run_conductor("run_conductor_events_clone", clone)
    caller = caller_repository(tmp_path)
    run, prompts = subprocess.run, []

    def claude_writes_events_from_its_base(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        stdin = kwargs.get("input")
        prompts.append(stdin.decode() if isinstance(stdin, bytes) else stdin)
        (base,) = base_directories(stdin)
        env = dict(kwargs.get("env") or os.environ, VERI_POLL="0.02")
        run([base + "/scripts/event.sh", "conductor-mark"], cwd=caller, env=env, capture_output=True)
        run([base + "/scripts/supervise.sh", "develop-red", "echo", "ok"], cwd=caller, env=env, capture_output=True)
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_writes_events_from_its_base)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    log = caller / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log.read_text().splitlines() if line.strip()] if log.exists() else []
    assert code == 0, stderr
    assert [event["event"] for event in events][:1] == ["conductor-mark"]
    assert len(events) > 1
    assert [(event["event"], event.get("skill_commit")) for event in events if event.get("skill_commit") != tip] == []
    assert len(prompts) == 1 and tip in prompts[0]


def test_cli_a_conductor_that_exits_0_with_a_result_ending_on_a_question_and_events_ending_in_no_done_bail_or_stop_gets_a_needs_user_bail_appended_1866(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, ["phase-start"],
                          result_record("Options A, B or C.\n\nWhich option do you want?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    records = events_named(tmp_path)
    assert (code, records[-1].get("event"), records[-1].get("cause")) == (0, "bail", "needs-user"), stderr


@pytest.mark.parametrize("closing", ["done", "bail", "stop"])
def test_cli_a_conductor_that_exits_0_with_a_result_ending_on_a_question_but_events_already_ending_in_done_bail_or_stop_gets_no_bail_appended_1866(
        closing, tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [closing], result_record("Which option do you want?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, [r.get("event") for r in events_named(tmp_path)]) == (0, [closing]), stderr


def test_cli_a_conductor_exiting_0_over_a_preflight_refused_run_writes_no_needs_user_bail_and_no_bailed_label_4505(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["preflight-refused"],
                                     result_record("The tree is dirty.\n\nShall I stash it?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    labelled = ["api", "repos/{owner}/{repo}/issues/4242/labels", "-f", "labels[]=bailed"] in gh_calls
    assert (code, [r.get("event") for r in events_named(tmp_path)], labelled) == (0, ["preflight-refused"], False), stderr


@pytest.mark.parametrize("answer, log_events, bails", [
    ((True, "bailed", {"event": "bail"}), ["phase-start"], False),
    ((True, "unknown", {}), ["done"], True),
])
def test_cli_a_run_is_closed_by_what_run_end_answers_and_not_by_the_events_log_2009(
        answer, log_events, bails, tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.setattr(run_conductor.run_end, "run_end", lambda run_dir: answer)
    conductor_that_prints(monkeypatch, tmp_path, log_events, result_record("Which option do you want?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    records = events_named(tmp_path)
    appended = records[-1].get("event") == "bail" and records[-1].get("cause") == "needs-user"
    assert (code, appended) == (0, bails), stderr


@pytest.mark.parametrize("code, stdout", [(1, result_record("Which option do you want?")), (0, "")])
def test_cli_a_conductor_failing_or_silent_over_bail_resume_launch_gets_no_bail_appended_and_keeps_its_exit_code_2009(
        code, stdout, tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, ["bail", "resume", "launch"], stdout, code=code)

    got, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (got, [r.get("event") for r in events_named(tmp_path)]) == (code, ["bail", "resume", "launch"]), stderr


def test_cli_a_conductor_that_exits_0_with_a_result_not_ending_on_a_question_and_events_ending_in_no_done_bail_or_stop_gets_a_needs_user_bail_appended_1866(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, ["phase-start"], result_record("I will stop here and wait for you."))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    records = events_named(tmp_path)
    assert (code, records[-1].get("event"), records[-1].get("cause")) == (0, "bail", "needs-user"), stderr


def test_cli_a_conductors_exit_is_handled_the_same_when_the_metrics_files_directory_is_not_writable_4204(
        tmp_path_factory, monkeypatch, run_cli):
    """The needs-user bail conductor_launch.py writes is an event that rewrites the metrics file (PRD 035.2, MF9)."""
    import tempfile
    real_mkstemp = tempfile.mkstemp
    seen = {}
    for writable in (True, False):
        root = tmp_path_factory.mktemp("writable" if writable else "unwritable")
        monkeypatch.setenv("VERI_HOME", str(root / "home"))
        past_the_guards(monkeypatch)
        scratch_tmpdir(root, monkeypatch)
        worktree = root / ".tdd" / "wt" / "4242"
        (worktree / ".git").mkdir(parents=True)
        (worktree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/acme/widgets.git\n')
        runs = root / "home" / "runs" / "acme-widgets"
        runs.mkdir(parents=True)
        (runs / "4242.jsonl").write_text(json.dumps({"ts": 1, "issue": "4242", "event": "phase-start"}) + "\n")

        def refused(*args, _runs=runs, _writable=writable, **kwargs):
            if not _writable and os.path.realpath(kwargs.get("dir") or "") == os.path.realpath(_runs):
                raise PermissionError(13, "Permission denied", str(_runs))
            return real_mkstemp(*args, **kwargs)

        monkeypatch.setattr(tempfile, "mkstemp", refused)
        run_conductor = importlib.import_module("veri.run_conductor")
        gh_calls = conductor_that_prints(monkeypatch, root, ["phase-start"], result_record("I will stop here and wait for you."))

        code, out, stderr = run_cli(run_conductor, ["4242"], cwd=root)

        journal = [json.loads(line) for line in (runs / "4242.jsonl").read_text().splitlines()]
        seen[writable] = (code, out, [(r.get("event"), r.get("cause")) for r in events_named(root)],
                          [(r.get("event"), r.get("cause")) for r in journal], gh_calls,
                          (runs / "4242.metrics.json").exists())
        if not writable:
            assert len([line for line in stderr.splitlines() if "metrics file" in line]) == 1, stderr

    assert seen[True][-1] is True and seen[False][-1] is False
    assert seen[True][:-1] == seen[False][:-1]
    assert seen[False][2][-1] == ("bail", "needs-user") and seen[False][3][-1] == ("bail", "needs-user")


def test_cli_a_run_whose_last_non_blank_event_is_done_after_an_open_one_and_before_blank_lines_is_closed_and_gets_no_bail_appended_1977(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "phase-start", "ts": 1}\n{"event": "done", "ts": 2}\n\n  \n')

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, [line for line in log.read_text().splitlines() if line.strip()]) == (
        0, ['{"event": "phase-start", "ts": 1}', '{"event": "done", "ts": 2}']), stderr


def test_cli_a_run_whose_last_non_blank_event_is_bail_after_an_open_one_and_before_blank_lines_is_closed_and_gets_no_bail_appended_1977(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "phase-start", "ts": 1}\n{"event": "bail", "ts": 2}\n\n  \n')

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, [line for line in log.read_text().splitlines() if line.strip()]) == (
        0, ['{"event": "phase-start", "ts": 1}', '{"event": "bail", "ts": 2}']), stderr


def test_cli_a_run_whose_last_non_blank_event_is_stop_after_an_open_one_and_before_blank_lines_is_closed_and_gets_no_bail_appended_1977(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "phase-start", "ts": 1}\n{"event": "stop", "ts": 2}\n\n  \n')

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, [line for line in log.read_text().splitlines() if line.strip()]) == (
        0, ['{"event": "phase-start", "ts": 1}', '{"event": "stop", "ts": 2}']), stderr


def test_cli_a_run_whose_last_non_blank_event_is_neither_done_bail_nor_stop_even_after_a_closing_one_is_open_and_gets_a_needs_user_bail_appended_1977(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "done", "ts": 1}\n{"event": "phase-start", "ts": 2}\n\n  \n')

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, [line for line in log.read_text().splitlines() if line.strip()]) == (
        0, ['{"event": "done", "ts": 1}', '{"event": "phase-start", "ts": 2}']), stderr


def test_cli_a_run_whose_events_are_bail_then_resume_then_launch_is_open_and_gets_a_needs_user_bail_appended_2009(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "bail", "ts": 1}\n{"event": "resume", "ts": 2}\n{"event": "launch", "ts": 3}\n')

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    records = [json.loads(line) for line in log.read_text().splitlines() if line.strip()]
    assert (code, records[-1].get("event"), records[-1].get("cause")) == (0, "bail", "needs-user"), stderr


def test_cli_a_run_whose_last_non_blank_line_is_not_json_after_a_done_event_is_open_and_gets_a_needs_user_bail_appended_1977(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, [], result_record("Which option do you want?"))
    log = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"event": "done", "ts": 1}\nnot json at all\n\n  \n')

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    last = [line for line in log.read_text().splitlines() if line.strip()][-1]
    record = json.loads(last)
    assert (code, record.get("event"), record.get("cause")) == (0, "bail", "needs-user"), stderr


@pytest.mark.parametrize("stdout, expected", [(result_record("Which option do you want?"), 3), ("", 0)])
def test_cli_a_conductor_that_exits_non_zero_or_exits_0_without_a_result_record_gets_no_bail_appended_1866(
        stdout, expected, tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, ["phase-start"], stdout, code=expected)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, [r.get("event") for r in events_named(tmp_path)]) == (expected, ["phase-start"]), stderr


def test_cli_hands_the_conductor_veri_state_label_issue_naming_the_issue_it_runs(tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, ["done"], result_record("Done."))
    started, seen = subprocess.run, []

    def spy(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            seen.append((kwargs.get("env") or {}).get("VERI_STATE_LABEL_ISSUE"))
        return started(args, *a, **kwargs)
    monkeypatch.setattr(subprocess, "run", spy)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, seen) == (0, ["4242"]), stderr


def test_cli_a_needs_user_bail_labels_the_issue_bailed(tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    gh_calls = conductor_that_prints(monkeypatch, tmp_path, ["phase-start"],
                                     result_record("Options A, B or C.\n\nWhich option do you want?"))

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    assert (code, ["api", "repos/{owner}/{repo}/issues/4242/labels", "-f", "labels[]=bailed"] in gh_calls) == (0, True), stderr


def test_cli_takes_the_bailed_and_pr_ready_labels_off_the_issue_before_the_conductor_starts(
        tmp_path, monkeypatch, run_cli, reaches_state_label_boundary):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    conductor_that_prints(monkeypatch, tmp_path, ["done"], result_record("Done."))
    started, order = subprocess.run, []

    def spy(args, *a, **kwargs):
        order.append("conductor" if list(args)[:1] == ["fake-claude"] else list(args)[1:])
        return started(args, *a, **kwargs)
    monkeypatch.setattr(subprocess, "run", spy)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=tmp_path)

    deletes = [["api", "-X", "DELETE", "repos/{owner}/{repo}/issues/4242/labels/" + name] for name in ("bailed", "pr-ready")]
    assert (code, [call for call in order if call in deletes or call == "conductor"]) == (0, deletes + ["conductor"]), stderr
