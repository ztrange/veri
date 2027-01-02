"""In-process cases for veri/break_check.py: the budget and the rows it leaves unchecked."""
import importlib
import itertools
import json
import os
import time

import pytest

from process_fakes import HANGS, FakePopen


@pytest.mark.parametrize("value", ["0", "1.5", "soon"])
def test_6563_a_budget_that_is_no_whole_number_of_at_least_1_exits_2_with_one_stderr_line_naming_it_before_any_run(
    run_cli, fake_processes, monkeypatch, tmp_path, value
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setenv("VERI_BREAK_CHECK_BUDGET", value)
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1
    assert "VERI_BREAK_CHECK_BUDGET" in err
    assert "run-the-tests" not in seen


def test_6563_a_run_that_ends_by_itself_after_the_budget_keeps_its_answer_and_no_run_is_made_for_the_rows_left(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def red_on_first_whose_run_alone_ends_past_the_budget(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        runs.append(broken)
        if broken == {"first"}:
            now[0] += 101
        return (int("first" in broken), "", "")

    fake_processes.answers({}, default=red_on_first_whose_run_alone_ends_past_the_budget)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"], env={"VERI_BREAK_CHECK_BUDGET": "100"}, cwd=tmp_path
    )

    assert (code, out) == (2, "first: caught\nsecond: unchecked\n")
    assert [broken for broken, _ in itertools.groupby(runs)] == [set(), {"first", "second"}, {"first"}]
    assert runs.count({"first"}) == 1
    assert runs[-1] == {"first"}


def test_6563_when_a_rows_own_case_run_ends_after_the_budget_the_row_keeps_its_answer_and_the_next_case_row_is_unchecked(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [
        {"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": f"tests/test_{name}.py::test_it"}
        for name in names
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def first_case_run_with_no_break_ends_past_the_budget(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        ran = next((name for name in names if f"tests/test_{name}.py" in line), "command")
        runs.append((ran, broken))
        if ran == "first" and not broken:
            now[0] += 101
        return (int(ran in broken), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=first_case_run_with_no_break_ends_past_the_budget,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"], env={"VERI_BREAK_CHECK_BUDGET": "100"}, cwd=tmp_path
    )

    assert (code, out) == (2, "first: caught\nsecond: unchecked\n")
    assert runs == [("command", set()), ("first", {"first"}), ("first", set())]


def test_6563_a_budget_that_ends_during_the_run_with_no_break_applied_stops_it_prints_every_row_as_unchecked_and_exits_2(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    seen = []

    def command_never_returns(line, **kwargs):
        if line != "run-the-tests":
            return (0, "", "")
        seen.append([(tmp_path / f"{name}.py").read_bytes() for name in names])
        return HANGS

    fake = fake_processes.answers({}, default=command_never_returns)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    communicate = FakePopen.communicate

    def passing_the_time_it_waits(child, input=None, timeout=None):
        if child.poll() is None:
            now[0] += timeout
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", passing_the_time_it_waits)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"], env={"VERI_BREAK_CHECK_BUDGET": "100"}, cwd=tmp_path
    )

    assert (code, out, now[0] - 1000.0) == (2, "first: unchecked\nsecond: unchecked\n", 100.0), err
    assert seen == [[b"kept\n", b"kept\n"]]


@pytest.mark.parametrize("hanging", [{"first"}, set()], ids=["with the break", "without the break"])
def test_6563_a_budget_that_ends_during_a_rows_own_case_run_makes_that_row_and_every_row_after_it_unchecked(
    run_cli, fake_processes, monkeypatch, tmp_path, hanging
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [
        {"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": f"tests/test_{name}.py::test_it"}
        for name in names
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def first_case_run_never_returns(line, **kwargs):
        if line.startswith("git "):
            return (0, f"{tmp_path}\n", "")
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        ran = next((name for name in names if f"tests/test_{name}.py" in line), "command")
        runs.append((ran, broken))
        if ran == "first" and broken == hanging:
            return HANGS
        return (int(ran in broken), "", "")

    fake = fake_processes.answers({}, default=first_case_run_never_returns)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    communicate = FakePopen.communicate

    def passing_the_time_it_waits(child, input=None, timeout=None):
        if child.poll() is None:
            now[0] += timeout
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", passing_the_time_it_waits)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "100", "VERI_MUTATION_PROBE_TIMEOUT": "600"}, cwd=tmp_path
    )

    assert (code, out, now[0] - 1000.0) == (2, "first: unchecked\nsecond: unchecked\n", 100.0), err
    with_the_break = [("command", set()), ("first", {"first"})]
    assert runs == (with_the_break if hanging else with_the_break + [("first", set())])
    assert [(tmp_path / f"{name}.py").read_bytes() for name in names] == [b"kept\n", b"kept\n"]


@pytest.mark.parametrize(
    "hanging", [set(), {"third", "fourth"}, {"third"}], ids=["with no break", "the rows together", "one row alone"]
)
def test_6563_a_budget_that_ends_during_the_runs_against_another_rows_case_file_leaves_the_rows_not_caught_unchecked(
    run_cli, fake_processes, monkeypatch, tmp_path, hanging
):
    names = ["one", "two", "third", "fourth"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    for row in rows[:2]:
        row["case"] = f"tests/test_{row['name']}.py::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def one_run_against_the_first_named_file_never_returns(line, **kwargs):
        if line.startswith("git "):
            return (0, f"{tmp_path}\n", "")
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        ran = line.split()[-1]
        runs.append((ran, broken))
        if ran == "tests/test_one.py" and broken == hanging:
            return HANGS
        own = {f"tests/test_{name}.py::test_it": {name} for name in names[:2]}
        return (int(bool(broken & own.get(ran, {"third", "fourth"}))), "", "")

    fake = fake_processes.answers({}, default=one_run_against_the_first_named_file_never_returns)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    communicate = FakePopen.communicate

    def passing_the_time_it_waits(child, input=None, timeout=None):
        if child.poll() is None:
            now[0] += timeout
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", passing_the_time_it_waits)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "100", "VERI_MUTATION_PROBE_TIMEOUT": "600"}, cwd=tmp_path
    )

    answers = "one: caught\ntwo: caught\nthird: unchecked\nfourth: unchecked\n"
    assert (code, out, now[0] - 1000.0) == (2, answers, 100.0), err
    against_the_file = [set(), {"third", "fourth"}, {"third"}]
    assert [run for run in runs if run[0] != "run-the-tests" or not run[1]] == [
        ("run-the-tests", set()),
        ("tests/test_one.py::test_it", {"one"}),
        ("tests/test_one.py::test_it", set()),
        ("tests/test_two.py::test_it", {"two"}),
        ("tests/test_two.py::test_it", set()),
        *[("tests/test_one.py", broken) for broken in against_the_file[: against_the_file.index(hanging) + 1]],
    ]
    assert [(tmp_path / f"{name}.py").read_bytes() for name in names] == [b"kept\n"] * 4


def test_6563_with_the_budget_unset_no_run_is_given_more_than_what_is_left_of_1800_seconds_under_a_longer_probe_timeout(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_BREAK_CHECK_BUDGET", raising=False)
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
        env={"VERI_MUTATION_PROBE_TIMEOUT": "4000"}, cwd=tmp_path
    )

    assert (code, out) == (1, "one: unpinned\ntwo: unpinned\n"), err
    assert len(bounds) >= 3 and bounds == [1800 - 100 * turn for turn in range(len(bounds))]


def test_6563_a_budget_that_ends_during_the_commands_run_of_a_single_row_prints_that_row_as_unchecked(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    seen = []

    def never_returns_when_broken(line, **kwargs):
        if line != "run-the-tests":
            return (0, "", "")
        seen.append((tmp_path / "one.py").read_bytes())
        return HANGS if seen[-1] == b"broken\n" else (0, "", "")

    fake = fake_processes.answers({}, default=never_returns_when_broken)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    communicate = FakePopen.communicate

    def passing_the_time_it_waits(child, input=None, timeout=None):
        if child.poll() is None:
            now[0] += timeout
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", passing_the_time_it_waits)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "100", "VERI_MUTATION_PROBE_TIMEOUT": "600"}, cwd=tmp_path
    )

    assert (code, out, now[0] - 1000.0) == (2, "first: unchecked\n", 100.0), err
    assert seen == [b"kept\n", b"broken\n"]
    assert (tmp_path / "one.py").read_bytes() == b"kept\n"


def test_6563_a_row_whose_break_does_not_apply_and_is_reached_after_the_budget_is_spent_is_unchecked(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    row = {"name": "bad", "file": "one.py", "old": "absent", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    def green_run_that_ends_past_the_budget(line, **kwargs):
        now[0] += 101
        return (0, "", "")

    fake_processes.answers({}, default=green_run_that_ends_past_the_budget)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", "--", "run-the-tests"], env={"VERI_BREAK_CHECK_BUDGET": "100"}, cwd=tmp_path
    )

    assert (code, out) == (2, "bad: unchecked\n"), err
