"""veri.launch_gates, called directly: each name of the module that decides whether a leaf may launch."""
import json
import os

import pytest
from veri import launch_gates, supervise

from conftest import SCRIPTS, fake_clock

HEAD = "git -C"
REFUSING = "supervise: refusing to launch {}: {}"
ROLE = "VERI_ACTOR=developer VERI_PHASE=red VERI_ATTEMPT=2"


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    """A work tree (a `.git` directory, never a real repository) with an empty `.tdd/`, the case run in it."""
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({HEAD: (0, "abc\n", "")})
    return tmp_path


def ledger_of(root, *lines):
    (root / ".tdd" / "issue-7.md").write_text("".join(f"- [ ] {line}\n" for line in lines))


def events_of(root, *records):
    (root / ".tdd" / "events.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records))


def journalled(root):
    return [json.loads(line) for line in (root / ".tdd" / "events.jsonl").read_text().splitlines()]


def test_here_is_the_scripts_directory_and_verdict_prefix_names_the_unwatched_leaves():
    assert (launch_gates.HERE, launch_gates.VERDICT_PREFIX) == (str(SCRIPTS), "verdict-")


def test_write_line_replaces_the_file_with_the_value_and_a_newline(tmp_path):
    path = tmp_path / "x.exit"
    path.write_text("old\nolder\n")

    launch_gates.write_line(str(path), 2)

    assert path.read_text() == "2\n"


def test_tolerated_runs_the_operation_and_reports_an_oserror_without_raising(capsys):
    ran = []

    def fail():
        raise FileNotFoundError(2, "No such file or directory")

    launch_gates.tolerated("x", "note", "there", ran.append, "done")
    launch_gates.tolerated("x", "create", ".tdd", fail)

    assert (ran, capsys.readouterr().err) == (["done"], "supervise[x]: could not create .tdd: No such file or directory\n")


def test_mark_writes_one_event_under_the_role_and_nothing_without_one(work_tree):
    launch_gates.mark("", {}, "launch-refused", "name=x", "reason=why")
    assert not (work_tree / ".tdd" / "events.jsonl").exists()

    launch_gates.mark(ROLE, {}, "launch-refused", "name=x", "reason=why")

    assert [(r["event"], r["actor"], r["phase"], r["name"]) for r in journalled(work_tree)] == [
        ("launch-refused", "developer", "red", "x")]


def test_a_refusal_performs_its_exit_file_its_event_and_its_lines(work_tree, capsys):
    refusal = launch_gates.Refusal("one", "two", exit_file=".tdd/x.exit", journal=(ROLE, {}, ("launch-refused", "name=x", "reason=why")))

    code = refusal.perform()

    assert (code, refusal.code, capsys.readouterr().err) == (2, 2, "one\ntwo\n")
    assert (work_tree / ".tdd" / "x.exit").read_text() == "2\n"
    assert [r["event"] for r in journalled(work_tree)] == ["launch-refused"]


@pytest.mark.parametrize("role, journalled_as", [("", "actor=supervisor"), (ROLE, ROLE)], ids=["no-role", "role"])
def test_launch_refused_names_the_leaf_its_exit_file_and_the_event_it_journals(role, journalled_as):
    env = {"A": "b"}

    refusal = launch_gates.launch_refused(role, env, "x", "why")

    assert (refusal.lines, refusal.exit_file) == ((REFUSING.format("x", "why"),), ".tdd/x.exit")
    assert refusal.journal == (journalled_as, env, ("launch-refused", "name=x", "reason=why"))


@pytest.mark.parametrize("records, awaits", [
    ([("launch", "red")], True),
    ([("launch", "red"), ("verdict", "red", "PASS")], False),
    ([("launch", "red"), ("verdict", "red", "PASS"), ("launch", "red")], True),
    ([("launch", "red"), ("verdict", "pin", "REJECT")], True),
    ([("verdict", "red", "REJECT")], False),
    ([], False),
], ids=["no-verdict", "passed", "relaunched", "pin-rejected", "verdict-alone", "no-events"])
def test_red_awaits_pass_reads_the_steps_latest_red_leaf(work_tree, records, awaits):
    events_of(work_tree, *[dict(zip(("event", "phase", "verdict"), record, strict=False), step="1") for record in records])

    assert launch_gates.red_awaits_pass("1") is awaits


def test_ledger_step_and_step_text_answer_the_step_a_reference_names(work_tree):
    ledger_of(work_tree, "first", "second")

    assert launch_gates.ledger_step("7", "2").text == "second"
    assert launch_gates.ledger_step("7", "sec", text_matches=launch_gates.starts_with).text == "second"
    assert [launch_gates.step_text("7", ref) for ref in ("1", "second", "3", "²")] == ["first", "second", None, None]
    assert launch_gates.step_text("8", "1") is None
    with pytest.raises(OSError):
        launch_gates.ledger_step("8", "1")


def test_starts_with_asks_whether_the_text_starts_with_the_reference():
    assert [launch_gates.starts_with(ref, "second") for ref in ("se", "cond", "seconds")] == [True, False, False]


def test_ci_repair_step_reads_the_mark_of_the_step_a_number_or_a_text_names(work_tree):
    ledger_of(work_tree, "first", "second ⟦ci-repair⟧")

    assert [launch_gates.ci_repair_step("7", ref)
            for ref in ("1", "2", "second ⟦ci-repair⟧", "first", "gone ⟦ci-repair⟧")] == [False, True, True, False, False]
    assert launch_gates.ci_repair_step("8", "2") is False


def test_whole_number_refusal_refuses_what_is_not_ascii_digits():
    assert launch_gates.whole_number_refusal("VERI_X", "12") is None
    assert launch_gates.whole_number_refusal("VERI_X", "1.5").lines == ("supervise: VERI_X is not a number: '1.5'",)


def test_argument_refusal_is_gates_1_and_2_with_the_usage_line_supervise_holds():
    usage = "usage: supervise.sh <name> <cmd> [args...]"
    assert supervise.USAGE == usage
    assert [launch_gates.argument_refusal(argv).lines for argv in ([], [""], ["x"])] == [
        (usage,), (usage,), ("supervise: missing <cmd>", usage)]
    assert launch_gates.argument_refusal(["x", "true"]) is None


def test_settled_timeout_is_the_environments_the_runs_pin_or_the_default(work_tree, monkeypatch, fake_processes):
    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{work_tree}\n", "")})
    default = launch_gates.settled_timeout("")
    (work_tree / ".tdd" / "issue-7-timeout").write_text("45\n")

    assert default == "900"
    assert launch_gates.settled_timeout("7") == "45"

    monkeypatch.setenv("VERI_TIMEOUT", "60")
    assert launch_gates.settled_timeout("7") == "60"


def test_kill_poll_and_whole_number_settings_answer_the_values_or_the_first_refusal(monkeypatch):
    monkeypatch.setenv("VERI_KILL_POLL", "0.5")
    for var, value in (("VERI_HEARTBEAT", "30"), ("VERI_TOOL_IDLE", "40"), ("VERI_STUCK_RETRIES", "3")):
        monkeypatch.setenv(var, value)

    assert (launch_gates.kill_poll_setting(), launch_gates.whole_number_settings()) == (0.5, ["30", "40", "3"])

    monkeypatch.setenv("VERI_KILL_POLL", "x")
    monkeypatch.setenv("VERI_TOOL_IDLE", "y")
    assert launch_gates.kill_poll_setting().lines == ("supervise: VERI_KILL_POLL must be a non-negative number: x",)
    assert launch_gates.whole_number_settings().lines == ("supervise: VERI_TOOL_IDLE is not a number: 'y'",)


def test_input_refusal_passes_a_good_input_and_refuses_a_pending_stop(work_tree):
    argv = ["develop-red", "true"]
    assert launch_gates.input_refusal(argv, "1", ROLE, {}) is None

    (work_tree / ".tdd" / "stop").write_text("now\n")

    assert launch_gates.input_refusal(argv, "1", ROLE, {}).lines == (
        REFUSING.format("develop-red", "a stop (now) is pending"),)


def test_evidence_refusal_holds_a_verifier_to_a_current_pass_marker(work_tree, monkeypatch):
    ledger_of(work_tree, "first")
    asked = []
    monkeypatch.setattr(launch_gates, "work_tree_hash", lambda: "tree")
    monkeypatch.setattr(launch_gates, "pass_marker_current", lambda text: asked.append(text) or len(asked) > 1)

    refused = launch_gates.evidence_refusal("verify-red", "1", "7", ".tdd/verify-red.exit")

    assert (refused.lines, refused.exit_file, refused.journal) == (
        (REFUSING.format("verify-red", "step 1 has no current check-earlier pass marker"
                                       " (run tests-frozen.sh check-earlier first)"),), ".tdd/verify-red.exit", None)
    assert launch_gates.evidence_refusal("verify-red", "1", "7", ".tdd/verify-red.exit") is None
    assert asked == ["first", "first"]


@pytest.mark.parametrize("leaf, exit_file", [("revise-red", ".tdd/revise-red.exit"), ("develop-red", None)],
                         ids=["other-leaf", "same-name"])
def test_owner_refusal_refuses_a_live_owner_and_writes_no_exit_for_its_own_name(work_tree, monkeypatch, leaf, exit_file):
    fake_clock(monkeypatch)
    owner = work_tree / ".tdd" / "leaf.owner"
    assert launch_gates.owner_refusal(leaf, str(owner), exit_file) is None
    owner.write_text(f"{os.getpid()} develop-red\n")

    refused = launch_gates.owner_refusal(leaf, str(owner), f".tdd/{leaf}.exit")

    assert (refused.lines, refused.exit_file) == (
        (REFUSING.format(leaf, f"leaf develop-red (pid {os.getpid()}) is still alive in this worktree"),), exit_file)


def test_snapshot_change_and_snapshot_refusal_judge_the_directory_here_is_in(work_tree, monkeypatch):
    snapshot = work_tree / "veri-snapshot-x"
    assert (launch_gates.snapshot_change("7"), launch_gates.snapshot_refusal("7", "x", ROLE, {})) == (None, None)

    monkeypatch.setattr(launch_gates, "HERE", str(snapshot / "scripts"))
    reason = (f"the skill snapshot {snapshot} has no recorded digest "
              f"{work_tree / '.tdd' / 'issue-7-snapshot-digest'}")

    assert launch_gates.snapshot_change("7") == reason
    assert launch_gates.snapshot_refusal("7", "x", ROLE, {}).lines == (REFUSING.format("x", reason),)


@pytest.mark.parametrize("name, watched, role", [
    ("revise-red-2", True, ROLE),
    ("verdict-red", False, ""),
], ids=["watched", "verdict"])
def test_leaf_setup_answers_watched_role_model_and_environment(tmp_path, monkeypatch, fake_processes, name, watched, role):
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    monkeypatch.setenv("VERI_MODEL", "some-model")
    monkeypatch.delenv("PYTEST_LEG_LOCK_WAIT_MARKER", raising=False)
    fake = fake_processes.answers({HEAD: (0, "abc\n", "")})

    got_watched, got_role, model, env = launch_gates.leaf_setup(name)

    assert (got_watched, got_role, model) == (watched, role, "some-model" if watched else "")
    assert (env["VERI_LEAF_MODEL"], env["VERI_SKILL_COMMIT"]) == (model, "abc")
    assert env["PYTEST_LEG_LOCK_WAIT_MARKER"].endswith(f".wait-{os.getpid()}")
    assert fake.calls == [f"git -C {launch_gates.HERE} rev-parse HEAD"]


def test_launch_plan_answers_a_refusal_or_a_launch(work_tree, monkeypatch):
    monkeypatch.setattr(launch_gates, "HERE", str(work_tree))
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    refused = launch_gates.launch_plan(["develop-red"])

    plan = launch_gates.launch_plan(["develop-red", "true", "x"])

    assert isinstance(refused, launch_gates.Refusal) and isinstance(plan, launch_gates.Launch)
    assert (plan.name, plan.cmd, plan.rcfile, plan.watch.watched, plan.watch.timeout) == (
        "develop-red", ["true", "x"], ".tdd/develop-red.rc", True, "60")
