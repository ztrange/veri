"""In-process cases for veri/replan.py, the module replan.sh is a shim over."""
import importlib

import pytest

import conftest  # noqa: F401  (puts veri on sys.path)


def test_main_with_no_arguments_exits_2_and_prints_one_usage_line_on_stderr(run_cli):
    code, out, err = run_cli(importlib.import_module("veri.replan"), [])
    assert (code, out, err.count("\n"), err.startswith("usage: replan.sh")) == (2, "", 1, True)


def test_left_exits_0_for_an_issue_with_no_replanned_event_and_the_knob_unset(run_cli, tmp_path, monkeypatch):
    monkeypatch.delenv("VERI_REPLAN_BUDGET", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"event": "replanned", "issue": 7, "verdict": "pass"}\n')
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], cwd=tmp_path)
    assert (code, out, err) == (0, "", "")


def test_left_exits_3_once_the_issues_replanned_events_reach_the_budget_counting_only_its_own(run_cli, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
        '{"event": "replanned", "issue": 7, "verdict": "pass"}\n'
    )
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], env={"VERI_REPLAN_BUDGET": "1"}, cwd=tmp_path)
    assert code == 3


@pytest.mark.parametrize("knob", ["VERI_REPLAN_BUDGET", "VERI_REPLAN_STEP_BUDGET"])
@pytest.mark.parametrize("budget", ["x", "-1"])
def test_left_exits_2_naming_the_knob_when_it_is_not_a_whole_number_at_least_0(run_cli, tmp_path, budget, knob):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text("")
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], env={knob: budget}, cwd=tmp_path)
    assert (code, out, knob in err) == (2, "", True)


def test_left_exits_3_when_the_replans_after_the_last_step_done_reach_the_step_budget_though_the_run_is_under_budget(run_cli, tmp_path, monkeypatch):
    monkeypatch.delenv("VERI_REPLAN_STEP_BUDGET", raising=False)
    monkeypatch.delenv("VERI_REPLAN_BUDGET", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "step-done", "issue": 5604}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "reject"}\n'
        '{"event": "replanned", "issue": 7, "verdict": "pass"}\n'
    )
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], cwd=tmp_path)
    assert code == 3


def test_left_exits_0_when_the_replans_before_the_last_step_done_do_not_count_toward_the_step(run_cli, tmp_path, monkeypatch):
    monkeypatch.delenv("VERI_REPLAN_STEP_BUDGET", raising=False)
    monkeypatch.delenv("VERI_REPLAN_BUDGET", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
        '{"event": "step-done", "issue": 5604}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
    )
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], cwd=tmp_path)
    assert code == 0


def test_left_exits_3_with_the_step_budget_at_0_and_no_replanned_event_of_the_issue(run_cli, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_REPLAN_STEP_BUDGET", "0")
    monkeypatch.delenv("VERI_REPLAN_BUDGET", raising=False)
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], cwd=tmp_path)
    assert code == 3


def test_left_exits_3_when_the_issues_replans_reach_the_run_budget_though_the_current_step_has_none(run_cli, tmp_path, monkeypatch):
    monkeypatch.delenv("VERI_REPLAN_STEP_BUDGET", raising=False)
    monkeypatch.delenv("VERI_REPLAN_BUDGET", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "reject"}\n'
        '{"event": "step-done", "issue": 5604}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "pass"}\n'
        '{"event": "replanned", "issue": 5604, "verdict": "reject"}\n'
        '{"event": "step-done", "issue": 5604}\n'
    )
    code, out, err = run_cli(importlib.import_module("veri.replan"), ["left", "5604"], cwd=tmp_path)
    assert code == 3


def test_phased_base_exits_2_with_no_sha_when_its_git_log_of_the_ledger_fails(run_cli, monkeypatch):
    import subprocess

    replan = importlib.import_module("veri.replan")
    calls = []

    def failing_git(*args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 128, stdout="abc123\n", stderr="fatal")

    monkeypatch.setattr(replan.git, "git", failing_git)
    code, out, err = run_cli(replan, ["phased-base", "42", "step one ⟦phases: red green⟧"])
    assert (code, out, [c[0] for c in calls]) == (2, "", ["log"])


def test_phased_base_exits_2_with_no_sha_when_its_git_show_of_a_listed_commit_fails(run_cli, monkeypatch):
    import subprocess

    replan = importlib.import_module("veri.replan")
    step = "step one ⟦phases: red green⟧"
    calls = []

    def git_whose_show_fails(*args, **kwargs):
        calls.append(args[0])
        if args[0] == "log":
            return subprocess.CompletedProcess(args, 0, stdout="abc123\n", stderr="")
        return subprocess.CompletedProcess(args, 128, stdout="- [ ] " + step + "\n", stderr="fatal")

    monkeypatch.setattr(replan.git, "git", git_whose_show_fails)
    code, out, err = run_cli(replan, ["phased-base", "42", step])
    assert (code, out, calls) == (2, "", ["log", "show"])
