"""In-process cases for veri/conductor_launch.py, the conductor's launch through its exit."""
import ast
import hashlib
import importlib
import json
import os
import pathlib
import select
import shutil
import signal
import stat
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
def launching():
    return importlib.import_module("veri.conductor_launch")


@pytest.fixture
def main_tree(tmp_path, monkeypatch):
    main = pathlib.Path(os.path.realpath(tmp_path))
    (main / ".git").mkdir()
    monkeypatch.chdir(main)
    monkeypatch.setenv("VERI_HOME", str(main / "home"))
    return main


def run_state_of(main):
    return main / ".tdd" / "wt" / "4242" / ".tdd"


def origin_carries(fake_processes, timeout):
    fake_processes.answers({"git show refs/veri/runs/4242:.tdd/issue-4242-timeout": (0, timeout, "")},
                           default=(0, "", ""))


def test_restore_carried_timeout_writes_the_carried_value_as_the_runs_pin(launching, main_tree, fake_processes):
    origin_carries(fake_processes, "900\n\n")

    launching.restore_carried_timeout("4242")

    assert (run_state_of(main_tree) / "issue-4242-timeout").read_text() == "900\n"


def test_restore_carried_timeout_leaves_a_pin_the_run_already_has(launching, main_tree, fake_processes):
    run_state_of(main_tree).mkdir(parents=True)
    (run_state_of(main_tree) / "issue-4242-timeout").write_text("60\n")
    origin_carries(fake_processes, "900\n")

    launching.restore_carried_timeout("4242")

    assert (run_state_of(main_tree) / "issue-4242-timeout").read_text() == "60\n"


def test_restore_carried_timeout_names_a_value_that_is_no_timeout_and_writes_no_pin(
        launching, main_tree, fake_processes, capsys):
    origin_carries(fake_processes, "soon\nlater\n")

    launching.restore_carried_timeout("4242")

    assert capsys.readouterr().err == ("run-conductor: the carried issue-4242-timeout holds 'soon later',"
                                       " not a whole number of seconds >= 1 — ignored\n")
    assert not (run_state_of(main_tree) / "issue-4242-timeout").exists()


def test_pinned_tmpdir_is_the_legs_pinned_tmpdir(launching):
    assert launching.pinned_tmpdir() == "/tmp"


@pytest.fixture
def empty_issue(launching, monkeypatch):
    monkeypatch.setattr(launching.github, "gh_issue_view", lambda issue, field: "")


def launched_claude(fake_processes, claude=(0, "", "")):
    return fake_processes.answers({"claude": claude}, default=(0, "", ""))


def claude_runs(fake):
    return [kwargs for argv, kwargs in fake.seen if argv[0] == "claude"]


@pytest.mark.parametrize("commit, pinned", [
    (None, ""),
    ("abc123", "\nPinned skill commit (name it in the plan comment): abc123\n"),
])
def test_prompt_is_the_skill_then_its_base_directory_the_pin_and_the_issue(
        launching, main_tree, monkeypatch, fake_processes, empty_issue, commit, pinned):
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    (main_tree / "SKILL.md").write_text("# skill\n\n\n")
    fake = launched_claude(fake_processes)

    launching.launch(str(main_tree), "4242", commit)

    assert [run["input"] for run in claude_runs(fake)] == [
        ("# skill\n\nBase directory for this skill: %s\n%s\nSolve issue #4242 by the procedure above.\n"
         % (main_tree, pinned)).encode()]


def test_prompt_names_a_skill_file_it_cannot_read_and_answers_none(
        launching, main_tree, fake_processes, empty_issue, capsys):
    fake = launched_claude(fake_processes)

    assert (launching.launch(str(main_tree), "4242", None), claude_runs(fake)) == (2, [])
    assert capsys.readouterr().err == "run-conductor: cannot read '%s'\n" % (main_tree / "SKILL.md")


def test_launch_refuses_a_malformed_requirement_row_id_with_2_before_reading_the_skill(
        launching, tmp_path, monkeypatch, capsys):
    body = "## Requirements\n\n### unit.md\n\n| ID | Requirement |\n|---|---|\n| X-? | It answers. |\n"
    monkeypatch.setattr(launching.github, "gh_issue_view", lambda issue, field: body)

    assert launching.launch(str(tmp_path), "4242", None) == 2
    assert capsys.readouterr().err == (
        "run-conductor.sh: Requirement row ID is none of <prefix><digits>, <prefix><next>"
        " or <prefix><digits><letters><reword>: X-?\n")


def test_row_ids_accepted_says_they_are_unchecked_when_github_gives_no_body(
        launching, main_tree, monkeypatch, fake_processes, capsys):
    def no_answer(issue, field):
        raise launching.github.NoAnswer("")

    monkeypatch.setattr(launching.github, "gh_issue_view", no_answer)
    (main_tree / "SKILL.md").write_text("# skill\n")
    fake = launched_claude(fake_processes)

    assert (launching.launch(str(main_tree), "4242", None), len(claude_runs(fake))) == (0, 1)
    assert capsys.readouterr().err == "run-conductor.sh: issue body unavailable, Requirements row IDs unchecked\n"


def test_make_run_tmp_makes_a_directory_named_for_the_issues_run(
        launching, main_tree, monkeypatch, fake_processes, empty_issue):
    monkeypatch.setattr(tempfile, "tempdir", str(main_tree))
    (main_tree / "SKILL.md").write_text("# skill\n")
    seen = []

    def claude(line, env, **kwargs):
        made = pathlib.Path(env["TMPDIR"])
        seen.append((made.parent, made.is_dir(), made.name.startswith("veri-run-4242-")))
        return 0, "", ""

    launched_claude(fake_processes, claude)

    launching.launch(str(main_tree), "4242", None)

    assert seen == [(main_tree, True, True)]


def test_run_environment_adds_the_exports_the_state_label_issue_and_the_runs_tmpdir(
        launching, main_tree, monkeypatch, fake_processes, empty_issue):
    monkeypatch.setattr(tempfile, "tempdir", str(main_tree))
    (main_tree / "SKILL.md").write_text("# skill\n")
    fake = launched_claude(fake_processes)

    launching.launch(str(main_tree), "4242", None, launching.Handover(None, {"VERI_SKILL_COMMIT": "abc123"}))

    (env,) = [run["env"] for run in claude_runs(fake)]
    assert (env["VERI_SKILL_COMMIT"], env["VERI_STATE_LABEL_ISSUE"]) == ("abc123", "4242")
    assert env["TMPDIR"].startswith(str(main_tree / "veri-run-4242-"))


def test_sweep_dead_runs_removes_only_a_dead_runs_directory_and_names_an_unreadable_record(
        launching, main_tree, monkeypatch, fake_processes, empty_issue, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(main_tree))
    (main_tree / "SKILL.md").write_text("# skill\n")
    run_state = main_tree / ".tdd"
    run_state.mkdir()
    for pid in (11, 22):
        (main_tree / ("veri-run-%d" % pid)).mkdir()
        (run_state / ("issue-%d-tmpdir-skill-commit" % pid)).write_text(
            "%s %d\n" % (main_tree / ("veri-run-%d" % pid), pid))
    (run_state / "issue-33-tmpdir-skill-commit").write_text("garbage\n")

    def kill(pid, sig):
        if pid == 11:
            raise ProcessLookupError

    monkeypatch.setattr(os, "kill", kill)
    launched_claude(fake_processes)

    launching.launch(str(main_tree), "4242", None)

    assert [(main_tree / name).exists() for name in ("veri-run-11", "veri-run-22")] == [False, True]
    assert capsys.readouterr().err == ("run-conductor: cannot read '%s'; leaving its directory alone\n"
                                       % (run_state / "issue-33-tmpdir-skill-commit"))


def test_6128_sweep_dead_runs_removes_a_killed_launchers_baseline_tmpdir_with_its_scratch_and_leaves_a_live_runs(
        launching, main_tree, monkeypatch, fake_processes, empty_issue):
    monkeypatch.setattr(tempfile, "tempdir", str(main_tree))
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", lambda path, uid, gid: None)
    (main_tree / "SKILL.md").write_text("# skill\n")
    made = []

    def claude(line, env, **kwargs):
        made.extend(pathlib.Path(env[name]) for name in ("TMPDIR", "VERI_BASELINE_TMPDIR"))
        return 0, "", ""

    launched_claude(fake_processes, claude)
    for issue, pid in (("7", 11), ("8", 22)):
        with monkeypatch.context() as killed_outright:
            killed_outright.setattr(os, "getpid", lambda pid=pid: pid)
            killed_outright.setattr(shutil, "rmtree", lambda path, **kwargs: None)
            launching.launch(str(main_tree), issue, None)

    def kill(pid, sig):
        if pid == 11:
            raise ProcessLookupError

    monkeypatch.setattr(os, "kill", kill)

    launching.launch(str(main_tree), "9", None)

    assert [directory.exists() for directory in made[:4]] == [False, False, True, True]


def test_prepare_environment_moves_the_oauth_token_into_a_private_file_and_remove_token_file_takes_it_away(
        launching, main_tree, monkeypatch):
    monkeypatch.setattr(importlib.import_module("leaf_launch_env"), "cloud_oauth_token", lambda env: None)
    env = {"VERI_OAUTH_TOKEN": "secret", "VERI_EVENT_STRICT": "1", "VERI_NEW_SKILL": "1",
           "FORCE_PROMPT_CACHING_5M": "1"}

    launching.prepare_environment(env, "4242")

    token = pathlib.Path(env[launching.redaction.OAUTH_TOKEN_FILE])
    repository = hashlib.sha256(os.fsencode(main_tree)).hexdigest()[:16]
    assert token == main_tree / "home" / "tokens" / repository / "oauth-token-4242"
    assert (token.read_text(), stat.S_IMODE(token.stat().st_mode)) == ("secret", 0o600)
    assert not {"VERI_OAUTH_TOKEN", "VERI_EVENT_STRICT", "VERI_NEW_SKILL", "FORCE_PROMPT_CACHING_5M"} & set(env)
    launching.remove_token_file("4242")
    launching.remove_token_file("4242")
    assert not token.exists()


def test_token_file_removed_on_error_removes_the_token_file_and_reraises(launching, main_tree):
    token = pathlib.Path(launching.write_token_file("4242", "secret"))

    with pytest.raises(KeyboardInterrupt):
        with launching.token_file_removed_on_error("4242"):
            raise KeyboardInterrupt

    assert not token.exists()


def test_exit_on_sigterm_exits_with_128_plus_the_signal(launching):
    with pytest.raises(SystemExit) as raised:
        launching.exit_on_sigterm()

    assert raised.value.code == 128 + signal.SIGTERM


def test_install_handlers_records_a_broken_pipe_and_a_termination_and_answers_the_handlers_it_replaced(
        launching, monkeypatch):
    installed = {}
    monkeypatch.setattr(signal, "signal", lambda sig, handler: installed.update({sig: handler}) or "before")
    collectors, terminated = launching.Collectors([], [], [], []), []

    previous = launching.install_handlers(collectors, terminated)
    installed[signal.SIGPIPE](signal.SIGPIPE, None)
    after_broken_pipe = (list(collectors.unread), list(terminated))
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        installed[sig](sig, None)

    assert previous == dict.fromkeys((signal.SIGPIPE, signal.SIGTERM, signal.SIGINT, signal.SIGHUP), "before")
    assert after_broken_pipe == ([True], [])
    assert (collectors.unread, terminated) == ([True], [True])


def test_conduct_answers_127_and_names_a_claude_binary_that_is_not_there(
        launching, main_tree, monkeypatch, capsys):
    monkeypatch.setattr(signal, "signal", lambda sig, handler: signal.SIG_DFL)
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "no-claude")
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)
    monkeypatch.setattr(launching, "past_preflight", lambda issue: True)

    def missing(*_):
        raise FileNotFoundError

    monkeypatch.setattr(launching, "launch_and_relay", missing)

    assert launching.conduct(b"", "4242", {}) == 127
    assert capsys.readouterr().err == "run-conductor: no-claude: command not found\n"


@pytest.mark.parametrize("code, terminated, unread, expected", [
    (0, [], [], 0),
    (7, [], [], 7),
    (-9, [], [], 137),
    (0, [], [True], 141),
    (0, [True], [], 128 + signal.SIGTERM),
])
def test_exit_status_maps_the_conductors_ending_to_the_runs(
        launching, monkeypatch, code, terminated, unread, expected):
    monkeypatch.setattr(launching, "past_preflight", lambda issue: True)
    monkeypatch.setattr(launching, "handle_verdict", lambda issue, result: None)

    assert launching.exit_status("4242", code, launching.Collectors(unread, [], [], []), terminated) == expected


def test_exit_status_drops_the_skill_commit_record_of_a_run_that_never_passed_preflight(
        launching, main_tree, monkeypatch):
    record = main_tree / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text("abc123\n")
    monkeypatch.setattr(launching, "past_preflight", lambda issue: False)

    launching.exit_status("4242", 1, launching.Collectors([], [], [], []), [])

    assert not record.exists()


def test_handle_verdict_bails_needs_user_quoting_the_last_paragraph_when_no_verdict_was_posted(
        launching, main_tree, monkeypatch):
    run_state_of(main_tree).parent.mkdir(parents=True)
    marks, labels, comments = [], [], []
    monkeypatch.setattr(launching, "closed", lambda issue: False)
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: False)
    monkeypatch.setattr(launching.event, "mark_at", lambda place, name, fields: marks.append((name, fields)) or 0)
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: labels.append((event, issue)))
    monkeypatch.setattr(launching.github, "gh_issue_comment", lambda issue, body: comments.append((issue, body)))

    assert launching.handle_verdict("4242", "first\n\nWhich one?\n\n") is None
    assert (marks, labels) == ([("bail", ["cause=needs-user"])], [(b"bail", "4242")])
    assert comments == [("4242", launching.github.published(
        "needs-user: the conductor stopped without a verdict.\n\n> Which one?"))]


def test_handle_verdict_answers_2_and_writes_no_bail_when_the_comments_cannot_be_read(
        launching, main_tree, monkeypatch, capsys):
    run_state_of(main_tree).parent.mkdir(parents=True)
    marks, labels, comments = [], [], []
    monkeypatch.setattr(launching, "closed", lambda issue: False)
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: None)
    monkeypatch.setattr(launching.event, "mark_at", lambda place, name, fields: marks.append((name, fields)) or 0)
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: labels.append((event, issue)))
    monkeypatch.setattr(launching.github, "gh_issue_comment", lambda issue, body: comments.append((issue, body)))

    assert (launching.handle_verdict("4242", "result"), marks, labels, comments) == (2, [], [], [])
    assert capsys.readouterr().err == ("run-conductor: no answer reading the comments of issue #4242;"
                                       " no needs-user bail written\n")


def test_6367_handle_verdict_neither_bails_labels_nor_comments_when_the_runs_worktree_is_gone(
        launching, main_tree, monkeypatch):
    marks, labels, comments = [], [], []
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: False)
    monkeypatch.setattr(launching.event, "mark_at", lambda place, name, fields: marks.append((name, fields)) or 0)
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: labels.append((event, issue)))
    monkeypatch.setattr(launching.github, "gh_issue_comment", lambda issue, body: comments.append((issue, body)))

    launching.handle_verdict("4242", "all done")

    assert (marks, labels, comments) == ([], [], [])


def test_6367_conduct_leaves_a_worktree_removed_under_the_session_gone_with_no_event_label_or_comment(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    (main_tree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    run_state_of(main_tree).mkdir(parents=True)
    worktree = run_state_of(main_tree).parent
    labels, comments = [], []
    monkeypatch.delenv("VERI_STATE_LABEL_ISSUE", raising=False)
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: False)
    monkeypatch.setattr(launching.run_mirror, "state_labels",
                        lambda event, issue: issue and labels.append((event, issue)))
    monkeypatch.setattr(launching.github, "gh_issue_comment", lambda issue, body: comments.append(issue))

    def claude_whose_worktree_is_removed(line, **kwargs):
        shutil.rmtree(worktree)
        labels.clear()
        usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                               "cache_creation_input_tokens"), 5)
        record = {"type": "result", "result": "all done", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 1,
                  "total_cost_usd": 0.5, "usage": usage}
        os.write(1, json.dumps(record).encode() + b"\n")
        return 0, "", ""

    fake_processes.answers({"claude": claude_whose_worktree_is_removed}, default=(0, "", ""))

    launching.conduct(b"the prompt", "4242", {})

    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    events = [json.loads(line)["event"] for line in journal.read_text().splitlines()] if journal.exists() else []
    assert (worktree.exists(), events, labels, comments) == (False, [], [], [])


def test_6367_conduct_bails_needs_user_labels_and_comments_when_the_session_ends_with_its_worktree_still_there(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    (main_tree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    run_state_of(main_tree).mkdir(parents=True)
    labels, comments = [], []
    monkeypatch.delenv("VERI_STATE_LABEL_ISSUE", raising=False)
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: False)
    monkeypatch.setattr(launching.run_mirror, "state_labels",
                        lambda event, issue: issue and labels.append((event, issue)))
    monkeypatch.setattr(launching.github, "gh_issue_comment", lambda issue, body: comments.append((issue, body)))

    def claude_that_ends_without_a_verdict(line, **kwargs):
        labels.clear()
        usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                               "cache_creation_input_tokens"), 5)
        record = {"type": "result", "result": "all done", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 1,
                  "total_cost_usd": 0.5, "usage": usage}
        os.write(1, json.dumps(record).encode() + b"\n")
        return 0, "", ""

    fake_processes.answers({"claude": claude_that_ends_without_a_verdict}, default=(0, "", ""))

    launching.conduct(b"the prompt", "4242", {})

    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    events = [(row["event"], row.get("cause")) for row in map(json.loads, journal.read_text().splitlines())]
    assert (events, labels, comments) == (
        [("usage", None), ("bail", "needs-user")], [(b"bail", "4242")],
        [("4242", launching.github.published("needs-user: the conductor stopped without a verdict.\n\n> all done"))])


def assistant_record(message_id, **session):
    usage = {"input_tokens": 100000, "output_tokens": 10000, "cache_read_input_tokens": 1000000}
    return dict(session, type="assistant",
                message={"id": message_id, "model": "claude-opus-5-5", "content": [], "usage": usage})


@pytest.fixture
def turn_lines_before_exit(launching, main_tree, monkeypatch, capfd, fake_processes):
    (main_tree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    run_state_of(main_tree).mkdir(parents=True)
    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: True)
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)

    def turn_lines():
        rows = map(json.loads, journal.read_text().splitlines()) if journal.exists() else []
        return [row for row in rows if row["event"] == "conductor-turn"]

    def conducted(records, awaited_session):
        seen = []

        def claude_that_waits_for_its_turn_line(line, **kwargs):
            os.write(1, b"".join(json.dumps(record).encode() + b"\n" for record in records))
            deadline = time.monotonic() + 1
            while (awaited_session not in [row.get("session") for row in turn_lines()]
                   and time.monotonic() < deadline):
                threading.Event().wait(0.005)
            seen.extend(turn_lines())
            return 0, "", ""

        fake_processes.answers({"claude": claude_that_waits_for_its_turn_line}, default=(0, "", ""))
        launching.conduct(b"the prompt", "4242", {})
        return seen

    return conducted


def test_6604_conduct_journals_a_conductor_turn_line_for_an_assistant_message_while_the_stream_is_still_open(
        turn_lines_before_exit):
    seen = turn_lines_before_exit([assistant_record("msg_1", session_id="4d1a")], "4d1a")

    assert [(row["actor"], row["session"], int(row["num_turns"]), float(row["total_cost_usd"]))
            for row in seen] == [("conductor", "4d1a", 1, pytest.approx(0.8))]


def test_6604_conduct_journals_no_conductor_turn_line_for_an_assistant_record_naming_no_session_id(
        turn_lines_before_exit, monkeypatch):
    monkeypatch.delenv("VERI_EVENT_STRICT")
    seen = turn_lines_before_exit([assistant_record("msg_1"), assistant_record("msg_2", session_id="4d1a")], "4d1a")

    assert [row.get("session") for row in seen] == ["4d1a"]


def test_6604_conduct_journals_each_later_assistant_message_with_its_sessions_running_totals_across_a_result_record(
        turn_lines_before_exit):
    usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens"), 5)
    result = {"type": "result", "session_id": "4d1a", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 1,
              "total_cost_usd": 0.5, "usage": usage}

    seen = turn_lines_before_exit(
        [assistant_record("msg_1", session_id="4d1a"), result, assistant_record("msg_2", session_id="4d1a"),
         assistant_record("msg_3", session_id="last")], "last")

    assert [(int(row["num_turns"]), float(row["total_cost_usd"])) for row in seen if row["session"] == "4d1a"] == [
        (1, pytest.approx(0.8)), (2, pytest.approx(1.6))]


def test_6604_conduct_journals_each_sessions_own_totals_when_one_stream_holds_two_session_ids(
        turn_lines_before_exit):
    seen = turn_lines_before_exit(
        [assistant_record("msg_1", session_id="4d1a"), assistant_record("msg_2", session_id="4d1a"),
         assistant_record("msg_3", session_id="9b7e"), assistant_record("msg_4", session_id="last")], "last")

    assert [(row["session"], int(row["num_turns"]), float(row["total_cost_usd"]))
            for row in seen if row["session"] != "last"] == [
        ("4d1a", 1, pytest.approx(0.8)), ("4d1a", 2, pytest.approx(1.6)), ("9b7e", 1, pytest.approx(0.8))]


def test_record_conductor_usage_marks_the_last_usage_with_the_first_turns_cache_figures(
        launching, main_tree, monkeypatch):
    run_state_of(main_tree).parent.mkdir(parents=True)
    marks = []
    monkeypatch.setattr(launching.harvest_usage, "usage_pairs", lambda record: ["output_tokens=5"])
    monkeypatch.setattr(launching.event, "mark_at", lambda place, name, fields: marks.append((name, fields)))

    launching.record_conductor_usage("4242", [], [])
    launching.record_conductor_usage("4242", [{"usage": {}}], [{"cache_read_input_tokens": 3}])

    assert marks == [("usage", ["output_tokens=5", "first_turn_cache_read_input_tokens=3"])]


def test_the_conductors_closing_usage_line_carries_the_session_of_its_result_record_and_a_leafs_gains_no_key(
        launching, main_tree, fake_processes):
    fake_processes.answers({}, default=(0, "", ""))
    run_state_of(main_tree).parent.mkdir(parents=True)
    usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens"), 5)
    record = {"type": "result", "session_id": "4d1a", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 1,
              "total_cost_usd": 0.5, "usage": usage}

    launching.record_conductor_usage("4242", [record], [])

    written = (run_state_of(main_tree) / "events.jsonl").read_text().splitlines()
    closing = [(row["event"], row.get("session")) for row in map(json.loads, written)]
    leaf_keys = [pair.partition("=")[0] for pair in launching.harvest_usage.usage_pairs(record)]
    assert (closing, "session" in leaf_keys) == ([("usage", "4d1a")], False)


@pytest.mark.parametrize("registered, branches, passed", [
    (True, "", True),
    (False, "refs/heads/tdd/4242-slug\n", True),
    (False, "", False),
])
def test_past_preflight_holds_for_a_registered_worktree_or_a_run_branch(
        launching, main_tree, monkeypatch, fake_processes, registered, branches, passed):
    monkeypatch.setattr(launching.conductor_common, "is_registered_worktree", lambda issue: registered)
    fake_processes.answers({"git for-each-ref --format=%(refname) refs/heads/tdd/4242-*": (0, branches, "")},
                           exact=True)

    assert launching.past_preflight("4242") is passed


def test_launch_and_relay_runs_claude_on_the_prompt_and_removes_the_token_file(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    monkeypatch.setenv("VERI_MODEL_CONDUCTOR", "some-model")
    monkeypatch.setattr(launching, "relay", lambda stream, terminal, collectors: stream.close())
    fake = fake_processes.answers({"claude": (3, "", "")})
    token = pathlib.Path(launching.write_token_file("4242", "secret"))
    relaying = launching.Relaying(launching.Start(), "claude", launching.Collectors([], [], [], []))

    assert launching.launch_and_relay(b"the prompt", "4242", {"A": "1"}, relaying) == 3
    (argv, kwargs), = fake.seen
    assert (argv[0], argv[-1], kwargs["input"], kwargs["env"]) == ("claude", "some-model", b"the prompt", {"A": "1"})
    assert not token.exists()


def test_conductor_launch_never_imports_run_conductor():
    tree = ast.parse((SCRIPTS / "veri" / "conductor_launch.py").read_text())
    imported = [alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names]
    imported += [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]

    assert [name for name in imported if "run_conductor" in name] == []


def test_6604_conduct_journals_nothing_and_counts_nothing_for_a_stream_line_repeating_an_assistant_message_id(
        turn_lines_before_exit):
    seen = turn_lines_before_exit(
        [assistant_record("msg_1", session_id="4d1a"), assistant_record("msg_1", session_id="4d1a"),
         assistant_record("msg_2", session_id="4d1a"), assistant_record("msg_3", session_id="last")], "last")

    assert [(int(row["num_turns"]), float(row["total_cost_usd"])) for row in seen if row["session"] == "4d1a"] == [
        (1, pytest.approx(0.8)), (2, pytest.approx(1.6))]


def test_6604_conduct_journals_one_turn_line_for_an_assistant_message_id_repeated_after_a_result_record(
        turn_lines_before_exit):
    usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens"), 5)
    result = {"type": "result", "session_id": "4d1a", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 1,
              "total_cost_usd": 0.5, "usage": usage}

    seen = turn_lines_before_exit(
        [assistant_record("msg_1", session_id="4d1a"), result, assistant_record("msg_1", session_id="4d1a"),
         assistant_record("msg_2", session_id="last")], "last")

    assert [(int(row["num_turns"]), float(row["total_cost_usd"])) for row in seen if row["session"] == "4d1a"] == [
        (1, pytest.approx(0.8))]


def test_6604_conduct_journals_a_turn_on_a_model_with_no_known_price_as_one_more_turn_and_no_more_dollars(
        turn_lines_before_exit):
    unpriced = assistant_record("msg_2", session_id="4d1a")
    unpriced["message"]["model"] = "claude-unlisted-1"

    seen = turn_lines_before_exit(
        [assistant_record("msg_1", session_id="4d1a"), unpriced, assistant_record("msg_3", session_id="last")], "last")

    assert [(int(row["num_turns"]), float(row["total_cost_usd"])) for row in seen if row["session"] == "4d1a"] == [
        (1, pytest.approx(0.8)), (2, pytest.approx(0.8))]


def test_6604_conduct_journals_no_turn_line_and_leaves_the_worktree_gone_for_a_message_after_its_removal(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    (main_tree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    run_state_of(main_tree).mkdir(parents=True)
    worktree = run_state_of(main_tree).parent
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)

    def claude_that_speaks_after_its_worktree_is_removed(line, **kwargs):
        shutil.rmtree(worktree)
        os.write(1, json.dumps(assistant_record("msg_1", session_id="4d1a")).encode() + b"\n")
        return 0, "", ""

    fake_processes.answers({"claude": claude_that_speaks_after_its_worktree_is_removed}, default=(0, "", ""))

    launching.conduct(b"the prompt", "4242", {})

    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    events = [json.loads(line)["event"] for line in journal.read_text().splitlines()] if journal.exists() else []
    assert (worktree.exists(), "conductor-turn" in events) == (False, False)


def test_6604_conduct_relays_and_journals_the_later_messages_and_keeps_its_exit_code_when_a_turn_line_fails(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    (main_tree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    git_dir = run_state_of(main_tree).parent / ".git"
    git_dir.mkdir(parents=True)
    (git_dir / "HEAD").write_text("ref: refs/heads/tdd/4242-slug\n")
    (git_dir / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)
    append_once = launching.journal_files.append_once
    short_writes, pushes = [], []

    def append_once_short_on_the_first_turn_line(path, data):
        if b'"conductor-turn"' in data and not short_writes:
            short_writes.append(path)
            sys.exit(2)
        append_once(path, data)

    def push_that_raises(top, issue):
        pushes.append(issue)
        raise OSError("push failed")

    monkeypatch.setattr(launching.journal_files, "append_once", append_once_short_on_the_first_turn_line)
    monkeypatch.setattr(importlib.import_module("run_records"), "push", push_that_raises)
    records = [assistant_record("msg_%d" % number, session_id="4d1a") for number in (1, 2, 3)]
    stream = "".join(json.dumps(record) + "\n" for record in records + [{"type": "system"}])

    def claude_that_exits_3(line, **kwargs):
        os.write(1, stream.encode())
        return 3, "", ""

    fake_processes.answers({"claude": claude_that_exits_3}, default=(0, "", ""))

    code = launching.conduct(b"the prompt", "4242", {})

    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    rows = map(json.loads, journal.read_text().splitlines()) if journal.exists() else []
    turns = [int(row["num_turns"]) for row in rows if row["event"] == "conductor-turn"]
    assert (capfd.readouterr().out, turns, len(short_writes), pushes, code) == (
        stream, [2, 3], 1, ["4242", "4242"], 3)


@pytest.mark.parametrize("blocked_on", ["write", "publish"])
def test_6604_conduct_relays_the_later_lines_to_the_terminal_while_a_turn_line_is_blocked(
        launching, main_tree, monkeypatch, fake_processes, blocked_on):
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    git_dir = run_state_of(main_tree).parent / ".git"
    git_dir.mkdir(parents=True)
    (git_dir / "HEAD").write_text("ref: refs/heads/tdd/4242-slug\n")
    for config in (git_dir / "config", main_tree / ".git" / "config"):
        config.write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)
    blocked, released = threading.Event(), threading.Event()

    def block_once():
        if not blocked.is_set():
            blocked.set()
            released.wait(5)

    append_once = launching.journal_files.append_once

    def append_once_that_can_block(path, data):
        if blocked_on == "write" and b'"conductor-turn"' in data:
            block_once()
        append_once(path, data)

    monkeypatch.setattr(launching.journal_files, "append_once", append_once_that_can_block)
    monkeypatch.setattr(importlib.import_module("run_records"), "push",
                        lambda top, issue: block_once() if blocked_on == "publish" else None)
    records = [assistant_record("msg_%d" % number, session_id="4d1a") for number in (1, 2, 3)]
    stream = "".join(json.dumps(record) + "\n" for record in records + [{"type": "system"}]).encode()
    terminal_read, terminal_write = os.pipe()
    seen = []

    def claude_that_reads_the_terminal_while_the_turn_line_is_blocked(line, **kwargs):
        os.write(1, stream)
        reached = b""
        if blocked.wait(1):
            deadline = time.monotonic() + 1
            while len(reached) < len(stream) and select.select(
                    [terminal_read], [], [], max(0, deadline - time.monotonic()))[0]:
                reached += os.read(terminal_read, 65536)
        seen.append((blocked.is_set(), reached))
        released.set()
        return 0, "", ""

    fake_processes.answers({"claude": claude_that_reads_the_terminal_while_the_turn_line_is_blocked},
                           default=(0, "", ""))
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: True)
    stdout = os.dup(1)
    os.dup2(terminal_write, 1)
    try:
        launching.conduct(b"the prompt", "4242", {})
    finally:
        os.dup2(stdout, 1)
        for descriptor in (stdout, terminal_read, terminal_write):
            os.close(descriptor)

    assert seen == [(True, stream)]


def test_6604_conduct_journals_a_turn_line_still_being_written_at_stream_end_ahead_of_the_closing_usage_line(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    (main_tree / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    run_state_of(main_tree).mkdir(parents=True)
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: True)
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)
    released, held_past_stream_end = threading.Event(), []
    append_once, relay = launching.journal_files.append_once, launching.relay

    def append_once_that_blocks_a_turn_line(path, data):
        if b'"conductor-turn"' in data:
            released.wait(5)
        append_once(path, data)

    def relay_that_releases_the_write_after_the_stream_ends(stream, terminal, collectors):
        relay(stream, terminal, collectors)
        held_past_stream_end.append(not released.is_set())
        threading.Timer(0.05, released.set).start()

    monkeypatch.setattr(launching.journal_files, "append_once", append_once_that_blocks_a_turn_line)
    monkeypatch.setattr(launching, "relay", relay_that_releases_the_write_after_the_stream_ends)
    usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens"), 5)
    result = {"type": "result", "session_id": "4d1a", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 1,
              "total_cost_usd": 0.5, "usage": usage}
    records = [assistant_record("msg_1", session_id="4d1a"), result]

    def claude_that_ends_its_stream(line, **kwargs):
        os.write(1, b"".join(json.dumps(record).encode() + b"\n" for record in records))
        return 0, "", ""

    fake_processes.answers({"claude": claude_that_ends_its_stream}, default=(0, "", ""))

    launching.conduct(b"the prompt", "4242", {})

    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    events = [json.loads(line)["event"] for line in journal.read_text().splitlines()]
    assert (held_past_stream_end, [name for name in events if name in ("conductor-turn", "usage")]) == (
        [True], ["conductor-turn", "usage"])


@pytest.mark.parametrize("blocked_on", ["write", "publish"])
def test_6604_conduct_stops_waiting_for_a_turn_line_still_blocked_at_session_end_and_keeps_its_exit_code(
        launching, main_tree, monkeypatch, capfd, fake_processes, blocked_on):
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    git_dir = run_state_of(main_tree).parent / ".git"
    git_dir.mkdir(parents=True)
    (git_dir / "HEAD").write_text("ref: refs/heads/tdd/4242-slug\n")
    for config in (git_dir / "config", main_tree / ".git" / "config"):
        config.write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)
    monkeypatch.setattr(launching, "TURN_WAIT_SECONDS", 0.05, raising=False)
    released, unblocked = threading.Event(), threading.Event()

    def block():
        released.wait(1)
        unblocked.set()

    append_once = launching.journal_files.append_once

    def append_once_that_can_block(path, data):
        if blocked_on == "write" and b'"conductor-turn"' in data:
            block()
        append_once(path, data)

    monkeypatch.setattr(launching.journal_files, "append_once", append_once_that_can_block)
    monkeypatch.setattr(importlib.import_module("run_records"), "push",
                        lambda top, issue: block() if blocked_on == "publish" else None)

    def claude_that_exits_3(line, **kwargs):
        os.write(1, json.dumps(assistant_record("msg_1", session_id="4d1a")).encode() + b"\n")
        return 3, "", ""

    fake_processes.answers({"claude": claude_that_exits_3}, default=(0, "", ""))

    threads_before = set(threading.enumerate())

    code = launching.conduct(b"the prompt", "4242", {})
    returned_while_blocked = not unblocked.is_set()
    released.set()
    for thread in set(threading.enumerate()) - threads_before:
        thread.join(1)

    assert (returned_while_blocked, unblocked.wait(1), code) == (True, True, 3)


def test_6604_conduct_never_writes_the_turn_lines_queued_behind_one_it_gave_up_on(
        launching, main_tree, monkeypatch, capfd, fake_processes):
    monkeypatch.setenv("VERI_RUN_RECORDS_INTERVAL", "60")
    git_dir = run_state_of(main_tree).parent / ".git"
    git_dir.mkdir(parents=True)
    (git_dir / "HEAD").write_text("ref: refs/heads/tdd/4242-slug\n")
    for config in (git_dir / "config", main_tree / ".git" / "config"):
        config.write_text('[remote "origin"]\n\turl = https://github.com/o/r.git\n')
    monkeypatch.setattr(launching, "prepare_environment", lambda env, issue: None)
    monkeypatch.setattr(launching.tunables, "claude_bin", lambda: "claude")
    monkeypatch.setattr(launching.run_mirror, "state_labels", lambda event, issue: None)
    monkeypatch.setattr(launching, "TURN_WAIT_SECONDS", 0.05)
    blocked, released = threading.Event(), threading.Event()

    def push_that_blocks_once(top, issue):
        if not blocked.is_set():
            blocked.set()
            released.wait(5)

    monkeypatch.setattr(importlib.import_module("run_records"), "push", push_that_blocks_once)
    usage = dict.fromkeys(("input_tokens", "output_tokens", "cache_read_input_tokens",
                           "cache_creation_input_tokens"), 5)
    result = {"type": "result", "session_id": "4d1a", "duration_ms": 1, "duration_api_ms": 1, "num_turns": 3,
              "total_cost_usd": 0.5, "usage": usage}
    records = [assistant_record("msg_%d" % number, session_id="4d1a") for number in (1, 2, 3)] + [result]

    def claude_that_ends_its_session(line, **kwargs):
        os.write(1, b"".join(json.dumps(record).encode() + b"\n" for record in records))
        return 0, "", ""

    fake_processes.answers({"claude": claude_that_ends_its_session}, default=(0, "", ""))
    monkeypatch.setattr(launching, "verdict_posted", lambda issue: True)
    threads_before = set(threading.enumerate())

    launching.conduct(b"the prompt", "4242", {})
    released.set()
    for thread in set(threading.enumerate()) - threads_before:
        thread.join(1)

    journal = main_tree / "home" / "runs" / "o-r" / "4242.jsonl"
    rows = map(json.loads, journal.read_text().splitlines())
    assert [(row["event"], row.get("num_turns")) for row in rows if row["event"] in ("conductor-turn", "usage")] == [
        ("conductor-turn", "1"), ("usage", "3")]
