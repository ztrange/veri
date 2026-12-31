"""What `launch_proof.missing` answers for the proof a leaf lacks."""
import json

import pytest
from veri import launch_proof

import frozen_record

LAUNCHED = {"event": "launch", "phase": "red", "step": "1"}
PASSED = {"event": "verdict", "phase": "red", "step": "1", "verdict": "PASS"}


@pytest.mark.parametrize("name, step, journal, marked, repairs", [
    ("develop-red", "1", [], False, False),
    ("verify-refactor", "1", [], False, False),
    ("develop-green", "", [], False, False),
    ("develop-green", "1", [LAUNCHED, PASSED], False, False),
    ("develop-green", "1", [LAUNCHED], False, True),
    ("verify-red", "1", [], True, False),
    ("verify-green", "1", [], True, False),
], ids=["develop-red", "verify-refactor", "green-empty-step", "green-passed-red", "green-ci-repair",
        "verify-red-marked", "verify-green-marked"])
def test_a_leaf_that_lacks_no_proof_is_answered_none(
        tmp_path, monkeypatch, fake_processes, name, step, journal, marked, repairs):
    fake_processes.answers({
        "git check-ignore": (1, "", ""),
        "git add": (0, "", ""),
        "git write-tree": (0, "tree\n", ""),
        "git rev-parse HEAD": (0, "head\n", ""),
    })
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(record) + "\n" for record in journal))
    monkeypatch.chdir(tmp_path)
    if marked:
        frozen_record.write_pass_marker("first", "tree")

    assert launch_proof.missing(name, step, lambda: "first" if step else None, lambda: repairs) is None


@pytest.mark.parametrize("name", ["develop-green", "develop-green-2"])
def test_a_green_leaf_over_an_unpassed_red_is_answered_the_missing_verify_red(tmp_path, monkeypatch, name):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(LAUNCHED) + "\n")
    monkeypatch.chdir(tmp_path)

    assert launch_proof.missing(name, "1", lambda: "first", lambda: False) == \
        "step 1 has no verify-red PASS after its latest red leaf"


def test_a_green_leaf_with_an_empty_step_is_answered_none_over_an_unpassed_red_of_the_empty_step(
        tmp_path, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps({**LAUNCHED, "step": ""}) + "\n")
    monkeypatch.chdir(tmp_path)

    assert launch_proof.missing("develop-green", "", lambda: None, lambda: False) is None


@pytest.mark.parametrize("name", ["verify-red", "verify-green"])
def test_a_verify_leaf_whose_work_tree_git_cannot_write_is_answered_the_uncomputed_hash(
        tmp_path, monkeypatch, fake_processes, name):
    fake_processes.answers({
        "git check-ignore": (1, "", ""),
        "git add": (0, "", ""),
        "git write-tree": (128, "", "fatal: unable to write tree\n"),
    })
    monkeypatch.chdir(tmp_path)

    assert launch_proof.missing(name, "1", lambda: "first", lambda: False) == \
        "the work-tree hash could not be computed"


@pytest.mark.parametrize("name, step, text, marked_tree, shown", [
    ("verify-red", "1", "first", None, "1"),
    ("verify-green", "1", "first", "other", "1"),
    ("verify-red-2", "1", None, "tree", "1"),
    ("verify-green-2", "", "first", "tree", "(unset)"),
], ids=["no-marker", "marker-of-another-tree", "no-step-text", "empty-step"])
def test_a_verify_leaf_without_a_current_pass_marker_is_answered_the_missing_marker(
        tmp_path, monkeypatch, fake_processes, name, step, text, marked_tree, shown):
    fake_processes.answers({
        "git check-ignore": (1, "", ""),
        "git add": (0, "", ""),
        "git write-tree": (0, "tree\n", ""),
        "git rev-parse HEAD": (0, "head\n", ""),
    })
    monkeypatch.chdir(tmp_path)
    if marked_tree:
        frozen_record.write_pass_marker("first", marked_tree)

    assert launch_proof.missing(name, step, lambda: text, lambda: False) == \
        f"step {shown} has no current check-earlier pass marker (run tests-frozen.sh check-earlier first)"


def test_a_develop_red_or_refactor_leaf_over_an_unpassed_red_is_answered_none(tmp_path, monkeypatch):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(LAUNCHED) + "\n")
    monkeypatch.chdir(tmp_path)

    assert [launch_proof.missing(name, "1", lambda: "first", lambda: False)
            for name in ("develop-red", "develop-refactor")] == [None, None]
