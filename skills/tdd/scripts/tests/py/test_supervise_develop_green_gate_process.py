"""Cases for supervise.sh refusing a develop-green launch with no verify-red PASS, or an empty step."""
import importlib
import os
import subprocess

import pytest

from conftest import SCRIPTS
from stub_script import write_stub
from supervise_process_support import (
    clean_env,
    spy_leaf_start,
    work_tree_hashes_to_tree,  # noqa: F401
)


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_cli_refuses_a_develop_green_launch_whose_step_has_a_red_launch_followed_only_by_a_verify_red_reject_starting_no_leaf_and_naming_the_step_and_the_missing_pass_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "red", "step": "3", "attempt": "1",
         "verdict": "REJECT"},
        {**base, "ts": 3, "event": "verdict", "actor": "verifier", "phase": "red", "step": "4", "attempt": "1",
         "verdict": "PASS"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    assert (code, out, bool(started)) == (2, "", False)
    lines = err.splitlines()
    assert len(lines) == 1 and "step 3" in lines[0] and "verify-red" in lines[0] and "PASS" in lines[0], err


def test_cli_refuses_a_develop_green_launch_whose_step_has_a_red_launch_with_no_verdict_after_it_starting_no_leaf_and_naming_the_step_and_the_missing_pass_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "red", "step": "4", "attempt": "1",
         "verdict": "PASS"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    assert (code, out, bool(started)) == (2, "", False)
    lines = err.splitlines()
    assert len(lines) == 1 and "step 3" in lines[0] and "verify-red" in lines[0] and "PASS" in lines[0], err


def test_cli_refuses_a_develop_green_launch_whose_only_verify_red_pass_precedes_a_later_red_launch_of_the_step_starting_no_leaf_and_naming_the_step_and_the_missing_pass_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "red", "step": "3", "attempt": "1",
         "verdict": "PASS"},
        {**base, "ts": 3, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "2"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    assert (code, out, bool(started)) == (2, "", False)
    lines = err.splitlines()
    assert len(lines) == 1 and "step 3" in lines[0] and "verify-red" in lines[0] and "PASS" in lines[0], err


def test_cli_launches_a_develop_green_whose_step_has_a_verify_red_pass_after_its_latest_red_launch_and_records_the_stub_exit_status_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "red", "step": "3", "attempt": "1",
         "verdict": "REJECT"},
        {**base, "ts": 3, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "2"},
        {**base, "ts": 4, "event": "verdict", "actor": "verifier", "phase": "red", "step": "3", "attempt": "2",
         "verdict": "PASS"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    assert (code, bool(started), (tmp_path / ".tdd" / "develop-green.exit").read_text().strip()) == (0, True, "0"), err


def test_cli_launches_a_develop_green_whose_step_has_a_verify_pin_pass_after_its_latest_red_launch_and_records_the_stub_exit_status_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "pin", "step": "3", "attempt": "1",
         "verdict": "PASS"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    assert (code, bool(started), (tmp_path / ".tdd" / "develop-green.exit").read_text().strip()) == (0, True, "0"), err


def test_cli_launches_a_develop_green_whose_ci_repair_step_has_a_red_launch_and_no_verdict_and_records_the_stub_exit_status_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-1741.md").write_text(
        "# Plan for #1741\n\n"
        "- [x] first step\n"
        "- [x] second step\n"
        "- [ ] fix the CI failure: suite — FAIL - case ⟦ci-repair⟧\n")
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    exitfile = tmp_path / ".tdd" / "develop-green.exit"
    assert (code, bool(started), exitfile.read_text().strip() if exitfile.exists() else None) == (0, True, "0"), err


def test_cli_launches_a_develop_green_whose_ci_repair_step_is_named_by_its_full_ledger_text_after_a_red_launch_with_no_verdict_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    text = "fix the CI failure: suite — FAIL - case ⟦ci-repair⟧"
    (tmp_path / ".tdd" / "issue-1741.md").write_text(
        "# Plan for #1741\n\n"
        "- [x] first step\n"
        "- [x] second step\n"
        f"- [ ] {text}\n")
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": text, "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": text})

    exitfile = tmp_path / ".tdd" / "develop-green.exit"
    assert (code, bool(started), exitfile.read_text().strip() if exitfile.exists() else None) == (0, True, "0"), err


def test_cli_refuses_a_develop_green_launch_whose_step_without_the_ci_repair_mark_is_named_by_its_full_ledger_text_after_a_red_launch_with_no_verdict_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    text = "add the retry knob to supervise"
    (tmp_path / ".tdd" / "issue-1741.md").write_text(
        "# Plan for #1741\n\n"
        "- [x] first step\n"
        "- [x] second step\n"
        f"- [ ] {text}\n")
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": text, "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": text})

    assert (code, out, bool(started)) == (2, "", False)
    lines = err.splitlines()
    assert len(lines) == 1 and text in lines[0] and "verify-red" in lines[0] and "PASS" in lines[0], err


def test_cli_refuses_a_develop_green_launch_whose_step_names_ci_repair_mid_sentence_after_a_red_launch_with_no_verdict_1989(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    text = "stop treating ⟦ci-repair⟧ as a mark anywhere in the text"
    (tmp_path / ".tdd" / "issue-1989.md").write_text(
        "# Plan for #1989\n\n"
        "- [x] first step\n"
        f"- [ ] {text}\n")
    base = {"issue": "1989", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "2", "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1989", "VERI_STEP": "2"})

    assert (code, out, bool(started)) == (2, "", False), err
    assert "has no verify-red PASS after its latest red leaf" in err


def test_cli_launches_a_develop_green_whose_ci_repair_mark_is_one_of_several_trailing_markers_after_a_red_launch_with_no_verdict_1989(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-1989.md").write_text(
        "# Plan for #1989\n\n"
        "- [x] first step\n"
        "- [ ] fix the CI failure: suite — FAIL - case ⟦ci-repair⟧ ⟦phases: red, green⟧\n")
    base = {"issue": "1989", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "2", "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1989", "VERI_STEP": "2"})

    exitfile = tmp_path / ".tdd" / "develop-green.exit"
    assert (code, bool(started), exitfile.read_text().strip() if exitfile.exists() else None) == (0, True, "0"), err


def test_cli_refuses_a_develop_green_launch_whose_open_step_lacks_the_ci_repair_mark_though_an_earlier_done_step_carries_it_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    text = "split off the edge case ⟦added⟧"
    (tmp_path / ".tdd" / "issue-1741.md").write_text(
        "# Plan for #1741\n\n"
        "- [x] first step\n"
        "- [x] fix the CI failure: suite.test.sh — FAIL - case ⟦ci-repair⟧\n"
        f"- [ ] {text}\n")
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": text, "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": text})

    assert (code, out, bool(started)) == (2, "", False), err


def test_cli_refuses_a_develop_green_launch_when_a_red_launch_follows_a_non_json_line_that_follows_the_only_verify_red_pass_1977(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1977", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "red", "step": "3", "attempt": "1",
         "verdict": "PASS"},
    ]
    later = {**base, "ts": 3, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "2"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(line) + "\n" for line in log) + "this line is not json\n" + json.dumps(later) + "\n")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1977", "VERI_STEP": "3"})

    assert (code, out, bool(started)) == (2, "", False), err
    assert "step 3" in err and "verify-red" in err, err


def test_cli_leaves_no_launch_event_and_no_owner_file_when_it_refuses_a_develop_green_launch_for_a_missing_verify_red_pass_1741(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1741", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
        {**base, "ts": 2, "event": "verdict", "actor": "verifier", "phase": "red", "step": "3", "attempt": "1",
         "verdict": "REJECT"},
    ]
    events = tmp_path / ".tdd" / "events.jsonl"
    events.write_text("".join(json.dumps(line) + "\n" for line in log))
    before = events.read_text()
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1741", "VERI_STEP": "3"})

    assert code == 2, err
    assert (events.read_text(), (tmp_path / ".tdd" / "leaf.owner").exists(), started) == (before, False, []), err


@pytest.mark.process("detach-leaf.sh, supervise.sh and wait-leaf.sh run for real over a refused develop-green launch (#1754)")
def test_cli_records_exit_2_for_a_refused_develop_green_launched_detached_so_wait_leaf_returns_2_not_3_and_no_leaf_starts_1754(
        monkeypatch, tmp_path):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    base = {"issue": "1754", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "3", "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    write_stub(stub, "touch ran\n")
    env = {**os.environ, "VERI_ISSUE": "1754", "VERI_STEP": "3", "VERI_POLL": "0.05"}

    detached = subprocess.run([str(SCRIPTS / "detach-leaf.sh"), str(SCRIPTS / "supervise.sh"), "develop-green",
                               str(stub)], cwd=tmp_path, env=env, capture_output=True, text=True)
    waited = subprocess.run([str(SCRIPTS / "wait-leaf.sh"), "develop-green", "3"], cwd=tmp_path, env=env,
                            capture_output=True, text=True)

    assert (detached.returncode, waited.returncode, (tmp_path / "ran").exists()) == (0, 2, False), waited.stderr


def test_cli_refuses_a_launch_whose_veri_step_is_set_but_empty_exiting_2_naming_veri_step_starting_no_leaf_and_appending_one_launch_refused_event_1760(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["verify-red", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1760", "VERI_STEP": ""})

    lines = err.splitlines()
    assert (code, out, len(lines)) == (2, "", 1), err
    assert "VERI_STEP" in lines[0], err
    assert (bool(started), (tmp_path / ".tdd" / "leaf.owner").exists()) == (False, False), err
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert (records[0]["name"], bool(records[0]["reason"])) == ("verify-red", True), records


def test_cli_refuses_a_verifier_launch_whose_step_argument_is_empty_exiting_2_naming_step_starting_no_leaf_and_appending_one_launch_refused_event_1760(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    stub = tmp_path / "run-verdict.sh"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["verdict-red", str(stub), "--step", "", "red", "spec.md", "t.sh", "case"],
                             cwd=tmp_path, env={"VERI_ISSUE": "1760"})

    lines = err.splitlines()
    assert (code, out, len(lines)) == (2, "", 1), err
    assert "--step" in lines[0], err
    assert bool(started) is False, err
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert (records[0]["name"], bool(records[0]["reason"])) == ("verdict-red", True), records


def test_cli_records_2_in_the_exit_file_of_a_launch_refused_for_an_empty_veri_step_1760(
        monkeypatch, tmp_path, supervise, run_cli):
    clean_env(monkeypatch)
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, _, err = run_cli(supervise, ["verify-red", str(stub)], cwd=tmp_path,
                           env={"VERI_ISSUE": "1760", "VERI_STEP": ""})

    exit_file = tmp_path / ".tdd" / "verify-red.exit"
    assert (exit_file.read_text().strip() if exit_file.is_file() else None, code, started) == ("2", 2, []), err


def test_cli_launches_a_develop_green_whose_ci_repair_step_is_numbered_as_ledger_steps_numbers_it_past_a_non_step_box_line_1973(
        monkeypatch, tmp_path, supervise, run_cli):
    import json
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-1973.md").write_text(
        "# Plan for #1973\n\n"
        "- [-] a note that is not a step\n"
        "- [x] first step\n"
        "- [ ] fix the CI failure: suite — FAIL - case ⟦ci-repair⟧\n")
    base = {"issue": "1973", "skill_commit": "unknown"}
    log = [
        {**base, "ts": 1, "event": "launch", "actor": "developer", "phase": "red", "step": "2", "attempt": "1"},
    ]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in log))
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-green", str(stub)], cwd=tmp_path,
                             env={"VERI_ISSUE": "1973", "VERI_STEP": "2"})

    assert (code, bool(started)) == (0, True), err
