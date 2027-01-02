"""In-process cases for veri/break_check.py: the budget derived from the run's limit when none is set."""
import importlib
import json
import time

import pytest

from process_fakes import FakePopen


def test_6571_with_the_budget_unset_no_run_is_given_more_than_what_is_left_of_half_the_runs_timeout_pin(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    for name in ["one", "two"]:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in ["one", "two"]]
    rows[0]["case"] = "tests/test_one.py::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def each_run_taking_100_seconds(child, input=None, timeout=None):
        if "run-" in " ".join(child.args):
            bounds.append(timeout)
            now[0] += 100
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", each_run_taking_100_seconds)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (1, "one: unpinned\ntwo: unpinned\n"), err
    assert len(bounds) >= 3 and bounds == [669 - 100 * turn for turn in range(len(bounds))]


def test_6571_with_the_budget_unset_no_run_is_given_more_than_what_is_left_of_1800_seconds_when_half_the_runs_timeout_pin_is_more(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("4000\n")
    for name in ["one", "two"]:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in ["one", "two"]]
    rows[0]["case"] = "tests/test_one.py::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def each_run_taking_100_seconds(child, input=None, timeout=None):
        if "run-" in " ".join(child.args):
            bounds.append(timeout)
            now[0] += 100
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", each_run_taking_100_seconds)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (1, "one: unpinned\ntwo: unpinned\n"), err
    assert len(bounds) >= 3 and bounds == [1800 - 100 * turn for turn in range(len(bounds))]


def test_6571_with_the_budget_unset_a_timeout_pin_of_1_second_gives_a_budget_of_1_second_not_0(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1\n")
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
        break_check, ["breaks.jsonl", "--", "run-the-tests"], env={"VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [1, 1]


def test_6571_with_the_budget_unset_no_run_is_given_more_than_what_is_left_of_half_of_veri_timeout_and_not_of_the_pin(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    for name in ["one", "two"]:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in ["one", "two"]]
    rows[0]["case"] = "tests/test_one.py::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def each_run_taking_100_seconds(child, input=None, timeout=None):
        if "run-" in " ".join(child.args):
            bounds.append(timeout)
            now[0] += 100
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", each_run_taking_100_seconds)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571", "VERI_TIMEOUT": "2001"}, cwd=tmp_path
    )

    assert (code, out) == (1, "one: unpinned\ntwo: unpinned\n"), err
    assert len(bounds) >= 3 and bounds == [1000 - 100 * turn for turn in range(len(bounds))]


@pytest.mark.parametrize("pin", ["0", "1.5", "soon"])
def test_6571_with_the_budget_unset_a_timeout_pin_that_is_no_whole_number_of_at_least_1_gives_a_budget_of_1800_seconds(
    run_cli, fake_processes, monkeypatch, tmp_path, pin
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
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

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [1800, 1800]


@pytest.mark.parametrize("timeout_set", ["0", "1.5", "soon"])
def test_6571_with_the_budget_unset_a_veri_timeout_that_is_no_whole_number_of_at_least_1_gives_a_budget_of_1800_seconds(
    run_cli, fake_processes, monkeypatch, tmp_path, timeout_set
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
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
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571", "VERI_TIMEOUT": timeout_set}, cwd=tmp_path
    )

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [1800, 1800]


def test_6571_a_set_but_empty_veri_timeout_counts_as_unset_and_the_budget_is_half_the_runs_timeout_pin(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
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
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000", "VERI_ISSUE": "6571", "VERI_TIMEOUT": ""}, cwd=tmp_path
    )

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [669, 669]


def test_6576_with_a_usable_limit_and_the_budget_unset_nothing_is_said_on_stderr(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-6571-timeout").write_text("1339\n")
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    fake_processes.answers({}, default=(0, "", ""))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"], env={"VERI_ISSUE": "6571"}, cwd=tmp_path
    )

    assert (code, out) == (1, "first: unpinned\n"), err
    assert err == ""
