"""In-process cases for veri/break_check.py: the test files given before the separator."""
import importlib
import json
import os
import time

import pytest
from break_check_support import NOT_LOADED

from process_fakes import HANGS, FakePopen


def test_6563_a_row_with_no_case_in_a_file_naming_none_is_caught_in_a_given_test_file_and_the_usage_line_names_the_test_files(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    test_file = "tests/test_one.py"
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    command_runs = []

    def the_given_file_red_on_the_break(line, **kwargs):
        content = (tmp_path / "one.py").read_bytes()
        if "run-quiet --short" in line and line.endswith(f" {test_file}"):
            return (int(content == b"broken\n"), "", "")
        assert line == "run-the-tests"
        command_runs.append(content)
        return NOT_LOADED if content == b"broken\n" else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=the_given_file_red_on_the_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", test_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n")
    assert b"kept\n" in command_runs
    refused = run_cli(break_check, ["breaks.jsonl"], cwd=tmp_path)
    assert refused[2] == "usage: break-check.sh <breaks-file> [<test file>…] -- <command…>\n"


def test_6563_the_given_test_files_are_run_only_after_every_run_of_the_file_another_row_names(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    named_file, given_file = "tests/test_z_named.py", "tests/test_a_given.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{named_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []

    def the_second_break_red_in_the_given_file_only(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {named_file}::test_first"):
            return (int("first" in broken), "", "")
        for file in [named_file, given_file]:
            if "run-quiet --short" in line and line.endswith(f" {file}"):
                file_runs.append((file, broken))
                return (int(file == given_file and "second" in broken), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if "second" in broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=the_second_break_red_in_the_given_file_only,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n"), err
    assert file_runs == [
        (named_file, set()),
        (named_file, {"second"}),
        (given_file, set()),
        (given_file, {"second"}),
    ]


def test_6563_when_the_file_another_row_names_catches_every_row_left_by_its_own_case_no_given_test_file_is_run(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    named_file, given_file = "tests/test_named.py", "tests/test_given.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{named_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    lines = []

    def each_break_red_in_the_named_file(line, **kwargs):
        lines.append(line)
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if line.endswith(f" {named_file}::test_first"):
            return (int("first" in broken), "", "")
        if line.endswith(f" {named_file}"):
            return (int("second" in broken), "", "")
        return NOT_LOADED if line == "run-the-tests" and "second" in broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=each_break_red_in_the_named_file
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n"), err
    assert [line for line in lines if given_file in line] == []


def test_6563_when_every_row_is_answered_by_its_own_case_no_given_test_file_is_run(run_cli, fake_processes, tmp_path):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    given_file = "tests/test_given.py"
    rows = [
        {"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": f"tests/test_{name}.py::test_it"}
        for name in names
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    lines = []

    def each_case_red_on_its_own_break(line, **kwargs):
        lines.append(line)
        for name in names:
            if line.endswith(f" tests/test_{name}.py::test_it"):
                return (int((tmp_path / f"{name}.py").read_bytes() == b"broken\n"), "", "")
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=each_case_red_on_its_own_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n"), err
    assert [line for line in lines if given_file in line] == []


def test_6563_rows_left_that_are_green_together_in_a_given_test_file_are_not_run_there_alone_and_go_to_the_command(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    given_file = "tests/test_given.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []
    command_runs = []

    def every_break_green(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {given_file}"):
            file_runs.append(broken)
        else:
            assert line == "run-the-tests"
            command_runs.append(broken)
            if set(names) <= broken:
                return NOT_LOADED
        return (0, "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=every_break_green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\nthird: unpinned\n"), err
    assert file_runs == [set(), set(names)]
    assert set() in command_runs and set(names) in command_runs


def test_6563_after_a_red_combined_run_in_a_given_test_file_each_row_red_there_alone_is_caught_and_the_others_go_to_the_command(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    given_file = "tests/test_given.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []
    command_runs = []

    def the_given_file_red_on_the_first_or_third_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {given_file}"):
            file_runs.append(broken)
            return (int(bool(broken & {"first", "third"})), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if set(names) <= broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=the_given_file_red_on_the_first_or_third_break,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: caught\nthird: caught\nsecond: unpinned\n"), err
    assert file_runs == [set(), set(names), {"first"}, {"second"}, {"third"}]
    assert set() in command_runs and {"second"} in command_runs


def test_6563_of_two_given_test_files_the_one_quicker_with_no_break_is_tried_first_and_a_row_it_catches_is_not_run_in_the_slower(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    slower, quicker = "tests/test_a_slower.py", "tests/test_b_quicker.py"
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    file_runs = []

    def both_given_files_red_on_the_break(line, **kwargs):
        broken = (tmp_path / "one.py").read_bytes() == b"broken\n"
        for file in [slower, quicker]:
            if "run-quiet --short" in line and line.endswith(f" {file}"):
                file_runs.append((file, broken))
                return (int(broken), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=both_given_files_red_on_the_break
    )
    communicate = FakePopen.communicate

    def the_slower_file_taking_longer(child, input=None, timeout=None):
        now[0] += 100 if slower in " ".join(child.args) else 10
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", the_slower_file_taking_longer)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", slower, quicker, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n"), err
    assert [file for file, broken in file_runs if broken] == [quicker]


@pytest.mark.parametrize("unbroken", [(1, "", ""), HANGS], ids=["red", "outlives-the-bound"])
def test_6563_a_given_test_file_that_is_not_green_with_no_break_is_not_tried_and_the_row_goes_on_to_the_command(
    run_cli, fake_processes, monkeypatch, tmp_path, unbroken
):
    names = {"first": "one.py", "second": "two.py"}
    for file in names.values():
        (tmp_path / file).write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    given_file = "tests/test_given.py"
    rows = [{"name": name, "file": file, "old": "kept", "new": "broken"} for name, file in names.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []
    command_runs = []

    def the_given_file_not_green_with_no_break(line, **kwargs):
        broken = {name for name, file in names.items() if (tmp_path / file).read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {given_file}"):
            file_runs.append(broken)
            return (1, "", "") if broken else unbroken
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if broken == {"first", "second"} else (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=the_given_file_not_green_with_no_break
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", given_file, "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\n"), err
    assert file_runs == [set()]
    assert all(run in command_runs for run in [set(), {"first"}, {"second"}])


def test_6563_a_given_test_file_that_a_rows_case_names_too_is_tried_once_and_not_run_with_no_break_a_second_time(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    test_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{test_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []

    def the_second_break_green_everywhere(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {test_file}::test_first"):
            return (int("first" in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {test_file}"):
            file_runs.append(broken)
        else:
            assert line == "run-the-tests"
            if "second" in broken:
                return NOT_LOADED
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=the_second_break_green_everywhere
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", test_file, "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "first: caught\nsecond: no-answer\n"), err
    assert file_runs == [set(), {"second"}]


def test_6563_a_budget_that_ends_during_a_given_test_files_run_with_no_break_prints_the_rows_left_unchecked_and_runs_nothing_more(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    given = ["tests/test_hangs.py", "tests/test_other.py"]
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def the_first_given_file_never_returns(line, **kwargs):
        if line.startswith("git "):
            return (0, f"{tmp_path}\n", "")
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        runs.append((line.split()[-1], broken))
        if line.split()[-1] == "run-the-tests" and broken == set(names):
            return NOT_LOADED
        return HANGS if line.endswith(f" {given[0]}") else (0, "", "")

    fake = fake_processes.answers({}, default=the_first_given_file_never_returns)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    communicate = FakePopen.communicate

    def passing_the_time_it_waits(child, input=None, timeout=None):
        if child.poll() is None:
            now[0] += timeout
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", passing_the_time_it_waits)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", *given, "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "100", "VERI_MUTATION_PROBE_TIMEOUT": "600"}, cwd=tmp_path
    )

    assert (code, out, now[0] - 1000.0) == (2, "first: unchecked\nsecond: unchecked\n", 100.0), err
    compared = [run for run in runs if run[0] != "run-the-tests" or not run[1]]
    assert compared == [("run-the-tests", set()), (given[0], set())]
    assert [(tmp_path / f"{name}.py").read_bytes() for name in names] == [b"kept\n"] * 2


def test_6563_a_test_file_given_twice_before_the_separator_is_tried_only_once(run_cli, fake_processes, tmp_path):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    given_file = "tests/test_given.py"
    row = {"name": "first", "file": "one.py", "old": "kept", "new": "broken"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    file_runs = []

    def every_break_green(line, **kwargs):
        if "run-quiet --short" in line and line.endswith(f" {given_file}"):
            file_runs.append((tmp_path / "one.py").read_bytes())
        else:
            assert line == "run-the-tests"
            if (tmp_path / "one.py").read_bytes() == b"broken\n":
                return NOT_LOADED
        return (0, "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=every_break_green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", given_file, given_file, "--", "run-the-tests"], cwd=tmp_path
    )

    assert (code, out) == (2, "first: no-answer\n"), err
    assert file_runs == [b"kept\n", b"broken\n"]


def test_6563_a_test_file_that_two_rows_cases_name_is_tried_only_once_against_the_rows_left(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [
        {"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": f"{case_file}::test_{name}"}
        for name in names
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs_with_a_break = []

    def every_run_green(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if broken:
                file_runs_with_a_break.append(broken)
        else:
            assert "run-quiet --short" in line or line == "run-the-tests"
            if line == "run-the-tests" and set(names) <= broken:
                return NOT_LOADED
        return (0, "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=every_run_green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\n"), err
    assert file_runs_with_a_break == [{"first", "second"}]
