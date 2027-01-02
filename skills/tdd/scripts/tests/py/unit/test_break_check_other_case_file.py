"""In-process cases for veri/break_check.py: rows tried in another row's case file."""
import importlib
import io
import json
import os
import sys

import pytest
from break_check_support import NOT_LOADED

from process_fakes import HANGS


def test_6563_a_row_that_names_no_case_and_is_red_alone_in_another_rows_case_file_is_caught_there(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{case_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    command_runs = []

    def case_red_on_first_and_its_file_red_on_either(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (int("first" in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            return (int(bool(broken)), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if "second" in broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=case_red_on_first_and_its_file_red_on_either
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n")
    assert set() in command_runs and all(broken <= {"second"} for broken in command_runs)


def test_6563_a_test_file_whose_run_with_no_break_outlives_the_bound_gets_no_break_and_one_already_outlived_as_a_case_is_not_run_again(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["whole", "first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    whole_file, named_file = "tests/test_whole.py", "tests/test_named.py"
    case = f"{named_file}::test_first"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = whole_file
    rows[1]["case"] = case
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = {whole_file: [], named_file: []}
    command_runs = []

    def both_files_never_return_unbroken(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case}"):
            return (0, "", "")
        for file, runs in file_runs.items():
            if "run-quiet --short" in line and line.endswith(f" {file}"):
                runs.append(broken)
                return (1, "", "") if broken else HANGS
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if {"first", "second"} <= broken else (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=both_files_never_return_unbroken
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (2, "whole: no-answer\nfirst: unpinned\nsecond: unpinned\n")
    assert file_runs == {whole_file: [{"whole"}, set()], named_file: [set()]}
    assert set() in command_runs and {"first", "second"} in command_runs
    assert all(broken <= {"first", "second"} for broken in command_runs)


def test_6563_of_two_test_files_other_rows_name_one_red_with_no_break_the_green_one_is_still_tried_and_a_row_red_there_is_caught(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    red_file, green_file = "tests/test_red.py", "tests/test_green.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{red_file}::test_it"
    rows[1]["case"] = f"{green_file}::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def red_file_always_red_and_green_file_red_only_on_third(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {green_file}::test_it"):
            return (0, "", "")
        if "run-quiet --short" in line and red_file in line:
            return (1, "", "")
        if "run-quiet --short" in line and line.endswith(f" {green_file}"):
            return (int("third" in broken), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if set(names) <= broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=red_file_always_red_and_green_file_red_only_on_third,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (1, ["first: unpinned", "second: unpinned", "third: caught"])


def test_6563_a_row_green_in_its_own_test_id_is_caught_in_the_whole_file_of_that_id_when_another_row_names_the_file(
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
    command_runs = []

    def only_the_second_case_sees_either_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (0, "", "")
        if "run-quiet --short" in line and line.endswith((f" {case_file}::test_second", f" {case_file}")):
            return (int(bool(broken)), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if "first" in broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=only_the_second_case_sees_either_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (0, ["first: caught", "second: caught"])
    assert set() in command_runs and all(broken <= {"first"} for broken in command_runs)


def test_6563_rows_left_that_are_green_together_in_another_rows_case_file_are_not_run_there_alone_and_go_to_the_command(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{case_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs_with_a_break = []
    command_runs = []

    def case_and_its_file_red_only_on_the_first_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (int("first" in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if broken:
                file_runs_with_a_break.append(broken)
            return (int("first" in broken), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if {"second", "third"} <= broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=case_and_its_file_red_only_on_the_first_break,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: caught\nsecond: unpinned\nthird: unpinned\n")
    assert file_runs_with_a_break == [{"second", "third"}]
    assert set() in command_runs and {"second", "third"} in command_runs
    assert all(broken <= {"second", "third"} for broken in command_runs)


@pytest.mark.parametrize("combined", [(1, "", ""), HANGS], ids=["red", "outlives-the-bound"])
def test_6563_after_a_combined_run_in_another_rows_case_file_that_is_not_green_each_row_is_run_there_alone(
    run_cli, fake_processes, monkeypatch, tmp_path, combined
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{case_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs_with_a_break = []
    command_runs = []

    def the_file_red_only_on_the_second_break_when_alone(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (0, "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if broken:
                file_runs_with_a_break.append(broken)
            if len(broken) > 1:
                return combined
            return (int(broken == {"second"}), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if set(names) <= broken else (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=the_file_red_only_on_the_second_break_when_alone,
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, sorted(out.splitlines())) == (1, ["first: unpinned", "second: caught", "third: unpinned"])
    assert file_runs_with_a_break == [{"second", "third"}, {"second"}, {"third"}]
    assert set() in command_runs and {"first", "third"} in command_runs


def test_6563_rows_that_change_the_same_text_are_run_one_at_a_time_in_another_rows_case_file_and_each_red_alone_is_caught(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "first.py").write_bytes(b"kept\n")
    (tmp_path / "shared.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [
        {"name": "first", "file": "first.py", "old": "kept", "new": "broken", "case": f"{case_file}::test_first"},
        {"name": "second", "file": "shared.py", "old": "kept", "new": "dropped"},
        {"name": "third", "file": "shared.py", "old": "kept", "new": "x"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    shared_in_file_runs = []

    def the_file_red_only_on_either_shared_break_alone(line, **kwargs):
        first_broken = (tmp_path / "first.py").read_bytes() == b"broken\n"
        shared = (tmp_path / "shared.py").read_bytes()
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (int(first_broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if shared != b"kept\n":
                shared_in_file_runs.append(shared)
            return (int(shared in (b"dropped\n", b"x\n")), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if shared != b"kept\n" else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=the_file_red_only_on_either_shared_break_alone,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (0, ["first: caught", "second: caught", "third: caught"])
    assert shared_in_file_runs == [b"dropped\n", b"x\n"]


@pytest.mark.parametrize(
    "alone",
    [HANGS, (2, "ERROR collecting tests/test_one.py\n1 error during collection\n", "")],
    ids=["outlives-the-bound", "tests-did-not-load"],
)
def test_6563_a_row_whose_run_alone_in_another_rows_case_file_gives_no_answer_goes_on_to_the_command(
    run_cli, fake_processes, monkeypatch, tmp_path, alone
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{case_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs_with_a_break = []
    command_runs = []

    def the_file_gives_no_answer_on_the_second_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (int("first" in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if broken:
                file_runs_with_a_break.append(broken)
                return alone
            return (0, "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if broken == {"second", "third"} else (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=the_file_gives_no_answer_on_the_second_break,
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (1, "first: caught\nsecond: unpinned\nthird: unpinned\n")
    assert file_runs_with_a_break == [{"second", "third"}, {"second"}, {"third"}]
    assert all(run in command_runs for run in [set(), {"second"}, {"third"}])


def test_6563_a_row_green_in_the_first_test_file_other_rows_name_is_tried_in_the_next_one_and_is_caught_when_red_there(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    files = ["tests/test_one.py", "tests/test_two.py"]
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    for row, file in zip(rows, files, strict=False):
        row["case"] = f"{file}::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    third_tried = []
    command_runs = []

    def each_case_red_on_its_own_break_and_only_the_second_file_red_on_third(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        for name, file in zip(names, files, strict=False):
            if "run-quiet --short" in line and line.endswith(f" {file}::test_it"):
                return (int(name in broken), "", "")
        for file in files:
            if "run-quiet --short" in line and line.endswith(f" {file}"):
                if "third" in broken:
                    third_tried.append(file)
                return (int(file == files[1] and "third" in broken), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return NOT_LOADED if "third" in broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=each_case_red_on_its_own_break_and_only_the_second_file_red_on_third,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\nthird: caught\n")
    assert third_tried == files
    assert set() in command_runs and all(broken <= {"third"} for broken in command_runs)


def test_6563_a_row_caught_against_one_test_file_is_not_applied_in_the_runs_against_the_next_one(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third", "fourth"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    files = ["tests/test_one.py", "tests/test_two.py"]
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    for row, file in zip(rows, files, strict=False):
        row["case"] = f"{file}::test_it"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    second_file_runs_with_a_break = []

    def first_file_red_on_third_and_second_file_red_on_fourth(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        for name, file in zip(names, files, strict=False):
            if "run-quiet --short" in line and line.endswith(f" {file}::test_it"):
                return (int(name in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {files[0]}"):
            return (int("third" in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {files[1]}"):
            if broken:
                second_file_runs_with_a_break.append(broken)
            return (int("fourth" in broken), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if {"third", "fourth"} <= broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=first_file_red_on_third_and_second_file_red_on_fourth,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (0, ["first: caught", "fourth: caught", "second: caught", "third: caught"])
    assert second_file_runs_with_a_break == [{"fourth"}]


def test_6563_a_row_caught_in_another_rows_case_file_is_printed_before_the_next_rows_run_there_starts(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = f"{case_file}::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    flushed = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(flushed, encoding="utf-8"))
    flushed_as_third_ran_there = []

    def the_file_red_on_the_second_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (int("first" in broken), "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if broken == {"third"}:
                flushed_as_third_ran_there.append(flushed.getvalue())
            return (int("second" in broken), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if {"second", "third"} <= broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=the_file_red_on_the_second_break
    )

    break_check = importlib.import_module("veri.break_check")
    run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert flushed_as_third_ran_there == [b"first: caught\nsecond: caught\n"]
