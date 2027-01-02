"""In-process cases for veri/break_check.py: a set budget against the one derived from the limit."""
import importlib
import json
import re
import time

import pytest

from process_fakes import FakePopen


@pytest.mark.parametrize("budget", [100, 669], ids=["below-half-the-limit", "exactly-half-the-limit"])
def test_6576_a_set_budget_at_or_below_half_the_runs_timeout_pin_is_used_as_it_is_with_nothing_on_stderr(
    run_cli, fake_processes, monkeypatch, tmp_path, budget
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    fake_processes.answers({}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if "run-the-tests" in child.args:
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": str(budget), "VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571"},
        cwd=tmp_path,
    )

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [budget, budget]
    assert err == ""


@pytest.mark.parametrize(
    "pin, timeout_set, budget, derived",
    [("1339", None, "670", 669), ("4000", None, "1900", 1800), ("1", None, "5", 1), ("1339", "2001", "1200", 1000)],
    ids=["above-half-the-pin", "above-1800", "above-the-floor-of-1", "above-half-of-veri-timeout-over-the-pin"],
)
def test_6576_a_set_budget_above_the_one_derived_from_the_limit_gives_the_derived_budget(
    run_cli, fake_processes, monkeypatch, tmp_path, pin, timeout_set, budget, derived
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text(f"{pin}\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    fake_processes.answers({}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if "run-the-tests" in child.args:
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    env = {"VERI_BREAK_CHECK_BUDGET": budget, "VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571"}
    if timeout_set:
        env["VERI_TIMEOUT"] = timeout_set
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [derived, derived]


@pytest.mark.parametrize(
    "timeout_set, derived", [(None, "669"), ("2001", "1000")], ids=["from-the-pin", "from-veri-timeout"]
)
def test_6576_a_set_budget_above_the_derived_one_is_said_in_one_line_on_stderr_naming_both_numbers(
    run_cli, fake_processes, monkeypatch, tmp_path, timeout_set, derived
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    fake_processes.answers({}, default=(0, "", ""))

    env = {"VERI_BREAK_CHECK_BUDGET": "3000", "VERI_ISSUE": "6571"}
    if timeout_set:
        env["VERI_TIMEOUT"] = timeout_set
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert len(err.splitlines()) == 1, err
    assert set(re.findall(r"\d+", err)) >= {"3000", derived}, err


@pytest.mark.parametrize(
    "pin, timeout_set",
    [(None, None), ("soon", None), ("1339", "soon")],
    ids=["neither-a-timeout-nor-a-pin", "a-pin-that-is-no-number", "a-timeout-that-is-no-number-over-a-pin"],
)
def test_6576_with_no_usable_limit_a_set_budget_above_1800_is_the_budget_as_it_is_with_nothing_on_stderr(
    run_cli, fake_processes, monkeypatch, tmp_path, pin, timeout_set
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    if pin:
        (tmp_path / ".tdd" / "issue-6571-timeout").write_text(f"{pin}\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    fake_processes.answers({}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if "run-the-tests" in child.args:
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    env = {"VERI_BREAK_CHECK_BUDGET": "3000", "VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571"}
    if timeout_set:
        env["VERI_TIMEOUT"] = timeout_set
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [3000, 3000]
    assert err == ""


@pytest.mark.parametrize("value", ["0", "1.5", "soon", "3000.5"])
def test_6576_a_set_budget_that_is_no_whole_number_of_at_least_1_is_refused_with_a_usable_limit_too(
    run_cli, fake_processes, monkeypatch, tmp_path, value
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": value, "VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (2, ""), err
    assert len(err.splitlines()) == 1
    assert "VERI_BREAK_CHECK_BUDGET" in err
    assert "run-the-tests" not in seen


def test_6571_a_set_but_empty_budget_is_refused_and_not_replaced_by_half_the_runs_timeout_pin(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "", "VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (2, ""), err
    assert "VERI_BREAK_CHECK_BUDGET" in err
    assert "run-the-tests" not in seen


def test_6576_with_no_usable_limit_a_set_but_empty_budget_is_refused_and_not_replaced_by_1800(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "", "VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (2, ""), err
    assert len(err.splitlines()) == 1
    assert "VERI_BREAK_CHECK_BUDGET" in err
    assert "run-the-tests" not in seen
