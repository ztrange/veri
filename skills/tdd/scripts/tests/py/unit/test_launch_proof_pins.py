"""What `launch_plan` answers about the proof a leaf needs: a passed red, or a current check-earlier marker."""
import json
import os

import pytest
from veri import launch_gates

import frozen_record

LEDGER = ("first", "second ⟦ci-repair⟧")
UNPASSED = "supervise: refusing to launch {}: step {} has no verify-red PASS after its latest red leaf"
NO_HASH = "supervise: refusing to launch {}: the work-tree hash could not be computed"
NO_MARKER = ("supervise: refusing to launch {}: step {} has no current check-earlier pass marker"
             " (run tests-frozen.sh check-earlier first)")


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    for var in [var for var in os.environ if var.startswith("VERI_")]:
        monkeypatch.delenv(var)
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("".join(f"- [ ] {step}\n" for step in LEDGER))
    monkeypatch.chdir(tmp_path)
    git_answers(fake_processes)
    return tmp_path


def git_answers(fake_processes, add=0, write_tree=0):
    fake_processes.answers({
        "git -C": (0, "abc\n", ""),
        "git check-ignore": (1, "", ""),
        "git add": (add, "", ""),
        "git write-tree": (write_tree, "tree\n" if write_tree == 0 else "", ""),
        "git rev-parse HEAD": (0, "head\n", ""),
    })


def journal(root, step, *verdicts):
    records = [{"event": "launch", "step": step, "phase": "red"}]
    records += [{"event": "verdict", "step": step, "phase": "red", "verdict": verdict} for verdict in verdicts]
    (root / ".tdd" / "events.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records))


def assert_launches(name):
    plan = launch_gates.launch_plan([name, "true"])

    assert isinstance(plan, launch_gates.Launch), plan.lines
    assert (plan.name, plan.cmd) == (name, ["true"])


def assert_refused(root, name, line):
    events = root / ".tdd" / "events.jsonl"
    before = events.read_text() if events.exists() else None

    refusal = launch_gates.launch_plan([name, "true"])

    assert isinstance(refusal, launch_gates.Refusal), refusal
    assert (refusal.lines, refusal.code, refusal.exit_file, refusal.journal) == (
        (line,), 2, f".tdd/{name}.exit", None)
    assert not (root / ".tdd" / f"{name}.exit").exists()
    assert refusal.perform() == 2
    assert (root / ".tdd" / f"{name}.exit").read_text() == "2\n"
    assert (events.read_text() if events.exists() else None) == before


@pytest.mark.parametrize("name", ["develop-green", "develop-green-2", "develop-greenish"])
@pytest.mark.parametrize("verdicts", [(), ("REJECT",), ("PASS", "REJECT")], ids=["no-verdict", "reject", "last-reject"])
def test_a_green_leaf_after_an_unpassed_red_is_refused(work_tree, monkeypatch, name, verdicts):
    monkeypatch.setenv("VERI_STEP", "1")
    journal(work_tree, "1", *verdicts)

    assert_refused(work_tree, name, UNPASSED.format(name, "1"))


@pytest.mark.parametrize("name", ["develop-green", "develop-greenish"])
def test_a_green_leaf_after_a_passed_red_launches(work_tree, monkeypatch, name):
    monkeypatch.setenv("VERI_STEP", "1")
    journal(work_tree, "1", "REJECT", "PASS")

    assert_launches(name)


@pytest.mark.parametrize("journalled", ["1", ""], ids=["a-step", "an-empty-step"])
def test_a_green_leaf_without_a_step_launches(work_tree, journalled):
    journal(work_tree, journalled)

    assert_launches("develop-green")


@pytest.mark.parametrize("step", ["2", "second ⟦ci-repair⟧"], ids=["by-number", "by-text"])
def test_a_green_leaf_on_a_ci_repair_step_launches_after_an_unpassed_red(work_tree, monkeypatch, step):
    monkeypatch.setenv("VERI_STEP", step)
    journal(work_tree, step)

    assert_launches("develop-green")


@pytest.mark.parametrize("step", ["first", "9", "gone ⟦ci-repair⟧"], ids=["unmarked", "no-number", "no-text"])
def test_a_green_leaf_is_refused_when_the_ledger_holds_no_ci_repair_step_of_that_name(work_tree, monkeypatch, step):
    monkeypatch.setenv("VERI_STEP", step)
    journal(work_tree, step)

    assert_refused(work_tree, "develop-green", UNPASSED.format("develop-green", step))


VERIFIERS = ["verify-red", "verify-green", "verify-green-2"]


@pytest.mark.parametrize("name", VERIFIERS)
@pytest.mark.parametrize("failing", [{"add": 1}, {"write_tree": 128}], ids=["add", "write-tree"])
def test_a_verifier_is_refused_when_the_work_tree_hash_cannot_be_computed(
        work_tree, monkeypatch, fake_processes, name, failing):
    monkeypatch.setenv("VERI_STEP", "1")
    frozen_record.write_pass_marker("first", "tree")
    git_answers(fake_processes, **failing)

    assert_refused(work_tree, name, NO_HASH.format(name))


@pytest.mark.parametrize("name", VERIFIERS)
def test_a_verifier_without_a_pass_marker_is_refused(work_tree, monkeypatch, name):
    monkeypatch.setenv("VERI_STEP", "1")

    assert_refused(work_tree, name, NO_MARKER.format(name, "1"))


@pytest.mark.parametrize("name", ["verify-red", "verify-green"])
def test_a_verifier_with_a_marker_of_another_tree_is_refused(work_tree, monkeypatch, name):
    monkeypatch.setenv("VERI_STEP", "1")
    frozen_record.write_pass_marker("first", "older-tree")

    assert_refused(work_tree, name, NO_MARKER.format(name, "1"))


@pytest.mark.parametrize("name", VERIFIERS)
@pytest.mark.parametrize("step", ["1", "first"], ids=["by-number", "by-text"])
def test_a_verifier_with_a_current_marker_launches(work_tree, monkeypatch, name, step):
    monkeypatch.setenv("VERI_STEP", step)
    frozen_record.write_pass_marker("first", "tree")

    assert_launches(name)


@pytest.mark.parametrize("name", ["verify-red", "verify-green"])
def test_a_verifier_without_a_step_is_refused_naming_it_unset(work_tree, name):
    frozen_record.write_pass_marker("first", "tree")

    assert_refused(work_tree, name, NO_MARKER.format(name, "(unset)"))


@pytest.mark.parametrize("step", ["9", "gone"], ids=["by-number", "by-text"])
def test_a_verifier_of_a_step_the_ledger_does_not_hold_is_refused(work_tree, monkeypatch, step):
    monkeypatch.setenv("VERI_STEP", step)
    frozen_record.write_pass_marker(step, "tree")

    assert_refused(work_tree, "verify-red", NO_MARKER.format("verify-red", step))


@pytest.mark.parametrize("name", ["develop-red", "verify-refactor"])
def test_a_leaf_that_needs_no_proof_launches(work_tree, monkeypatch, fake_processes, name):
    monkeypatch.setenv("VERI_STEP", "1")
    journal(work_tree, "1")
    git_answers(fake_processes, write_tree=128)

    assert_launches(name)
