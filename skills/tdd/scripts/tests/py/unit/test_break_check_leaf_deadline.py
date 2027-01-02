"""In-process cases for veri/break_check.py: the budget derived from the leaf's deadline."""
import importlib
import json
import re
import time

import pytest

from process_fakes import FakePopen


@pytest.mark.parametrize("timeout_set, derived", [("1339", 669), (None, 1800)], ids=["veri-timeout", "no-limit"])
@pytest.mark.parametrize("leaf_deadline", ["soon", "1.5", ""], ids=["soon", "1.5", "empty"])
def test_6584_a_leaf_deadline_that_is_no_whole_number_leaves_the_budget_the_one_derived_from_the_limit(
    run_cli, fake_processes, monkeypatch, tmp_path, leaf_deadline, timeout_set, derived
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
    monkeypatch.delenv("VERI_TIMEOUT", raising=False)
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

    env = {"VERI_LEAF_DEADLINE": leaf_deadline, "VERI_MUTATION_PROBE_TIMEOUT": "4000"}
    if timeout_set:
        env["VERI_TIMEOUT"] = timeout_set
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [derived, derived]


@pytest.mark.parametrize(
    "seconds_left, budget", [(1790, 895), (460, 100), (460, 230)], ids=["early", "late-below-half", "late-at-half"]
)
def test_6584_a_set_budget_at_or_below_half_the_seconds_left_in_the_leaf_is_used_as_it_is_with_nothing_on_stderr(
    run_cli, fake_processes, monkeypatch, tmp_path, seconds_left, budget
):
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    monkeypatch.setattr(time, "clock_gettime", lambda clock: 5000.0)
    fake_processes.answers({}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if "run-the-tests" in child.args:
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    env = {
        "VERI_LEAF_DEADLINE": str(5000 + seconds_left),
        "VERI_TIMEOUT": "1800",
        "VERI_BREAK_CHECK_BUDGET": str(budget),
        "VERI_MUTATION_PROBE_TIMEOUT": "4000",
    }
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [budget, budget]
    assert err == ""


@pytest.mark.parametrize(
    "timeout_set, seconds_left, budget, derived",
    [
        ("1800", 1790, None, 895),
        ("1800", 461, None, 230),
        ("1800", 461, "900", 230),
        ("1800", -5, None, 1),
        ("2000", 5000, None, 1800),
        (None, 460, None, 230),
    ],
    ids=["early", "late", "late-set-above", "passed", "above-1800", "no-limit"],
)
def test_6584_with_a_leaf_deadline_the_derived_budget_is_half_the_seconds_left_in_the_leaf(
    run_cli, fake_processes, monkeypatch, tmp_path, timeout_set, seconds_left, budget, derived
):
    for name in ["VERI_AWAKE_CLOCK", "VERI_BREAK_CHECK_BUDGET", "VERI_TIMEOUT", "VERI_ISSUE"]:
        monkeypatch.delenv(name, raising=False)
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    monkeypatch.setattr(time, "clock_gettime", lambda clock: 5000.0)
    fake_processes.answers({}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if "run-the-tests" in child.args:
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    env = {"VERI_LEAF_DEADLINE": str(5000 + seconds_left), "VERI_MUTATION_PROBE_TIMEOUT": "4000"}
    if timeout_set:
        env["VERI_TIMEOUT"] = timeout_set
    if budget:
        env["VERI_BREAK_CHECK_BUDGET"] = budget
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [derived, derived]


def test_6584_a_leaf_deadline_of_zero_has_passed_so_the_derived_budget_is_one_second(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    for name in ["VERI_AWAKE_CLOCK", "VERI_BREAK_CHECK_BUDGET"]:
        monkeypatch.delenv(name, raising=False)
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    monkeypatch.setattr(time, "clock_gettime", lambda clock: 5000.0)
    fake_processes.answers({}, default=(0, "", ""))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if "run-the-tests" in child.args:
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    env = {"VERI_LEAF_DEADLINE": "0", "VERI_TIMEOUT": "1800", "VERI_MUTATION_PROBE_TIMEOUT": "4000"}
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert bounds == [1, 1]


@pytest.mark.parametrize(
    "seconds_left, budget, derived",
    [(1790, "896", "895"), (460, "900", "230"), (-5, "900", "1")],
    ids=["early", "late", "passed"],
)
def test_6584_a_set_budget_above_the_one_derived_from_the_leaf_deadline_is_said_in_one_line_on_stderr(
    run_cli, fake_processes, monkeypatch, tmp_path, seconds_left, budget, derived
):
    monkeypatch.delenv("VERI_AWAKE_CLOCK", raising=False)
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setattr(time, "monotonic", lambda: 1000.0)
    monkeypatch.setattr(time, "clock_gettime", lambda clock: 5000.0)
    fake_processes.answers({}, default=(0, "", ""))

    env = {
        "VERI_LEAF_DEADLINE": str(5000 + seconds_left),
        "VERI_TIMEOUT": "1800",
        "VERI_BREAK_CHECK_BUDGET": budget,
    }
    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], env=env, cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
    assert len(err.splitlines()) == 1, err
    assert set(re.findall(r"\d+", err)) >= {budget, derived}, err
