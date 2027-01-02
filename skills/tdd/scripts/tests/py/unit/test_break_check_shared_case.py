"""In-process cases for veri/break_check.py: cases that several rows name and runs with no break applied."""
import importlib
import io
import json
import os
import sys

from break_check_support import NOT_LOADED

from process_fakes import HANGS


def test_6563_a_case_that_two_rows_name_is_run_with_no_break_applied_once_and_both_rows_are_caught(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_it"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": case} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    case_runs = []

    def case_red_on_either_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and case in line:
            case_runs.append(broken)
            return (int(bool(broken)), "", "")
        assert line == "run-the-tests"
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=case_red_on_either_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n")
    assert case_runs.count(set()) == 1


def test_6563_of_two_rows_naming_different_cases_only_the_one_whose_case_is_green_without_its_break_is_caught(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    cases = ["tests/test_green.py::test_it", "tests/test_red.py::test_it"]
    rows = [
        {"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": case}
        for name, case in zip(names, cases, strict=True)
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    together = []

    def red_file_always_red_green_file_red_on_first(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and "tests/test_red.py" in line:
            return (1, "", "")
        if "run-quiet --short" in line and "tests/test_green.py" in line:
            return (int("first" in broken), "", "")
        assert line == "run-the-tests"
        together.append(broken)
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_file_always_red_green_file_red_on_first
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: caught\nsecond: unpinned\n")
    assert {"second"} in together


def test_6563_a_shared_case_whose_run_with_no_break_outlives_the_bound_is_not_run_with_no_break_again_and_both_rows_are_no_answer(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_it"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": case} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    case_runs = []

    def case_red_on_either_break_and_never_returns_unbroken(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and case in line:
            case_runs.append(broken)
            return (1, "", "") if broken else HANGS
        assert line == "run-the-tests"
        return (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=case_red_on_either_break_and_never_returns_unbroken,
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (2, "first: no-answer\nsecond: no-answer\n")
    assert case_runs.count(set()) == 1


def test_6563_in_the_halving_a_row_of_the_first_half_is_printed_before_the_run_of_the_second_half_starts(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    flushed = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(flushed, encoding="utf-8"))
    flushed_as_second_ran_alone = []

    def red_on_first(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if broken == {"second"}:
            flushed_as_second_ran_alone.append(flushed.getvalue())
        return (int("first" in broken), "", "")

    fake_processes.answers({}, default=red_on_first)

    break_check = importlib.import_module("veri.break_check")
    run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert flushed_as_second_ran_alone == [b"first: caught\n"]


def test_6563_two_rows_that_share_one_name_and_get_different_answers_are_each_printed_once_with_its_own_answer(
    run_cli, fake_processes, tmp_path
):
    files = ["one.py", "two.py"]
    for file in files:
        (tmp_path / file).write_bytes(b"kept\n")
    rows = [{"name": "same", "file": file, "old": "kept", "new": "broken"} for file in files]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def red_on_first(line, **kwargs):
        return (int((tmp_path / "one.py").read_bytes() == b"broken\n"), "", "")

    fake_processes.answers({}, default=red_on_first)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "same: caught\nsame: unpinned\n")


def test_6563_no_run_of_a_test_file_that_is_red_with_no_break_applied_is_made_with_a_break_applied_and_its_rows_are_left_to_the_command(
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
    file_runs = []

    def case_green_and_its_file_red_with_or_without_a_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (0, "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            file_runs.append(broken)
            return (1, "", "")
        assert line == "run-the-tests"
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=case_green_and_its_file_red_with_or_without_a_break,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\n")
    assert [broken for broken in file_runs if broken] == []


def test_6563_a_whole_file_case_run_green_with_no_break_for_its_own_row_is_not_run_so_again_when_tried_for_another_row(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = case_file
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []

    def file_red_on_either_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            file_runs.append(broken)
            return (int(bool(broken)), "", "")
        assert line == "run-the-tests"
        return NOT_LOADED if "second" in broken else (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=file_red_on_either_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n")
    assert file_runs == [{"first"}, set(), {"second"}]


def test_6563_a_whole_file_case_red_with_no_break_for_its_own_row_is_not_run_so_again_nor_tried_and_the_command_answers_both_rows(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = case_file
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []
    command_runs = []

    def file_red_with_or_without_a_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            file_runs.append(broken)
            return (1, "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=file_red_with_or_without_a_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\n")
    assert file_runs == [{"first"}, set()]
    assert command_runs == [set(), {"first", "second"}]


def test_6563_a_row_is_not_tried_against_its_own_cases_file_when_no_other_row_names_it_and_the_command_answers_it(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "first.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    row = {"name": "first", "file": "first.py", "old": "kept", "new": "broken", "case": f"{case_file}::test_first"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    file_runs = []
    command_runs = []

    def case_green_and_its_file_red_with_the_break(line, **kwargs):
        broken = (tmp_path / "first.py").read_bytes() == b"broken\n"
        if "run-quiet --short" in line and line.endswith(f" {case_file}::test_first"):
            return (0, "", "")
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            file_runs.append(broken)
            return (int(broken), "", "")
        assert line == "run-the-tests"
        command_runs.append(broken)
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=case_green_and_its_file_red_with_the_break,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n")
    assert file_runs == []
    assert command_runs == [False, True]


def test_6563_a_row_whose_own_case_is_a_whole_test_file_is_not_tried_against_that_file_again_when_another_row_names_it(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case_file = "tests/test_one.py"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken", "case": case_file} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs_with_a_break = []

    def file_red_only_on_the_second_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line and line.endswith(f" {case_file}"):
            if broken:
                file_runs_with_a_break.append(broken)
            return (int("second" in broken), "", "")
        assert line == "run-the-tests"
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=file_red_only_on_the_second_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (1, ["first: unpinned", "second: caught"])
    assert file_runs_with_a_break == [{"first"}, {"second"}]
