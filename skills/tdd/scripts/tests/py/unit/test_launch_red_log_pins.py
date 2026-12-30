"""What `launch_plan` answers a `develop-green` leaf of a step, by the red and pin records in the run's journal."""
import json

import pytest
from veri import launch_gates

NAME = "develop-green"
EXIT = ".tdd/develop-green.exit"
REFUSED = (("supervise: refusing to launch develop-green: step 1 has no verify-red PASS after its latest red leaf",),
           2, EXIT, None)
LAUNCHED = ("launched", NAME, ["true"])


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setenv("VERI_STEP", "1")
    fake_processes.answers({"git -C": (0, "abc\n", "")})
    return tmp_path


def launched(name=NAME):
    plan = launch_gates.launch_plan([name, "true"])
    if isinstance(plan, launch_gates.Launch):
        return ("launched", plan.name, plan.cmd)
    return (plan.lines, plan.code, plan.exit_file, plan.journal)


def record(event, phase, verdict=None, step="1"):
    fields = {"event": event, "phase": phase, "step": step}
    if verdict is not None:
        fields["verdict"] = verdict
    return json.dumps(fields)


def journal(root, *lines):
    (root / ".tdd" / "events.jsonl").write_text("".join(line + "\n" for line in lines))


RED = record("launch", "red")
PIN = record("launch", "pin")
PASS = record("verdict", "red", "PASS")
REJECT = record("verdict", "red", "REJECT")
PIN_PASS = record("verdict", "pin", "PASS")
PIN_REJECT = record("verdict", "pin", "REJECT")


@pytest.mark.parametrize("lines, answer", [
    ([RED], REFUSED),
    ([RED, PASS], LAUNCHED),
    ([RED, REJECT], REFUSED),
    ([RED, PIN_PASS], LAUNCHED),
    ([RED, PIN_REJECT], REFUSED),
    ([RED, REJECT, PASS], LAUNCHED),
    ([RED, PASS, REJECT], REFUSED),
    ([RED, PASS, RED], REFUSED),
    ([RED, PASS, PIN], LAUNCHED),
    ([RED, PIN], REFUSED),
    ([RED, REJECT, PIN], REFUSED),
    ([RED, record("verdict", "red")], REFUSED),
    ([PASS], LAUNCHED),
    ([REJECT], LAUNCHED),
    ([PIN, PIN_REJECT], LAUNCHED),
    ([REJECT, RED], REFUSED),
    ([], LAUNCHED),
], ids=["no-verdict", "pass", "reject", "pin-pass", "pin-reject", "reject-then-pass", "pass-then-reject",
        "relaunched-after-pass", "pin-launch-after-pass", "pin-launch-after-no-verdict", "pin-launch-after-reject",
        "verdict-without-value", "pass-alone", "reject-alone", "pin-only", "reject-before-launch", "empty-log"])
def test_the_answer_follows_the_steps_red_and_pin_records(work_tree, lines, answer):
    journal(work_tree, *lines)

    assert launched() == answer


@pytest.mark.parametrize("lines, answer", [
    ([record("launch", "red", step="2")], LAUNCHED),
    ([RED, record("verdict", "red", "PASS", step="2")], REFUSED),
    ([record("launch", "green")], LAUNCHED),
    ([RED, record("verdict", "green", "PASS")], REFUSED),
    ([RED, PASS, record("verdict", "green", "REJECT")], LAUNCHED),
    ([RED, record("usage", "red", "PASS")], REFUSED),
    ([record("launch", "red", step=1)], REFUSED),
], ids=["other-step-launch", "other-step-pass", "other-phase-launch", "other-phase-pass", "other-phase-reject",
        "other-event", "numeric-step"])
def test_only_the_steps_own_red_and_pin_launches_and_verdicts_count(work_tree, lines, answer):
    journal(work_tree, *lines)

    assert launched() == answer


@pytest.mark.parametrize("junk", ["not json", "[1, 2]", ""], ids=["not-json", "not-an-object", "blank"])
def test_an_unreadable_line_is_skipped_and_the_lines_around_it_count(work_tree, junk):
    journal(work_tree, junk, RED, junk)
    refused = launched()

    journal(work_tree, RED, junk, PASS)

    assert (refused, launched()) == (REFUSED, LAUNCHED)


def test_an_undecodable_byte_does_not_stop_the_other_lines_counting(work_tree):
    (work_tree / ".tdd" / "events.jsonl").write_bytes(b"\xff\n" + RED.encode() + b"\n")

    assert launched() == REFUSED


def test_no_journal_lets_the_leaf_launch(work_tree):
    assert launched() == LAUNCHED


def test_a_journal_that_cannot_be_read_lets_the_leaf_launch(work_tree):
    (work_tree / ".tdd" / "events.jsonl").mkdir()

    assert launched() == LAUNCHED


@pytest.mark.parametrize("name, answer", [
    ("develop-green-2", ((REFUSED[0][0].replace(NAME, "develop-green-2"),), 2, ".tdd/develop-green-2.exit", None)),
    ("develop-red", ("launched", "develop-red", ["true"])),
], ids=["suffixed-green", "red-leaf"])
def test_only_a_leaf_named_develop_green_is_held_to_the_journal(work_tree, name, answer):
    journal(work_tree, RED)

    assert launched(name) == answer


def test_without_a_step_the_journal_is_not_consulted(work_tree, monkeypatch):
    monkeypatch.delenv("VERI_STEP")
    journal(work_tree, record("launch", "red", step=""), record("launch", "red", step=None))

    assert launched() == LAUNCHED


def test_the_refusal_writes_nothing_until_it_is_performed(work_tree, capsys):
    journal(work_tree, RED)
    refusal = launch_gates.launch_plan([NAME, "true"])
    before = (work_tree / EXIT).exists()

    code = refusal.perform()

    assert (before, code, (work_tree / EXIT).read_text(), capsys.readouterr().err) == (
        False, 2, "2\n", REFUSED[0][0] + "\n")
    assert (work_tree / ".tdd" / "events.jsonl").read_text() == RED + "\n"
