"""In-process cases for veri/break_check.py, the module break-check.sh is a shim over."""
import importlib
import io
import itertools
import json
import os
import re
import sys
import time

import pytest

from process_fakes import HANGS, FakePopen

NOT_LOADED = (2, "ERROR tests/test_other.py\n", "")


def test_6558_rows_no_case_answers_are_applied_together_run_once_and_each_reported_unpinned_when_green(
    run_cli, fake_processes, tmp_path
):
    originals = {"one.py": b"first = 1\r\nsecond = 2\n", "two.py": b"third = 3\n"}
    for name, content in originals.items():
        (tmp_path / name).write_bytes(content)
    rows = [
        {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"},
        {"name": "second", "file": "one.py", "old": "second = 2", "new": "second = 20"},
        {"name": "third", "file": "two.py", "old": "third = 3", "new": "third = 30"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    seen = []

    def green(line, **kwargs):
        seen.append({name: (tmp_path / name).read_bytes() for name in originals})
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\nthird: unpinned\n")
    broken = {"one.py": b"first = 10\r\nsecond = 20\n", "two.py": b"third = 30\n"}
    assert [state for state in seen if state != originals] == [broken]
    assert {name: (tmp_path / name).read_bytes() for name in originals} == originals


def test_6558_a_command_red_with_no_break_applied_exits_2_with_one_stderr_line_no_row_answered_and_no_break_applied(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def always_red(line, **kwargs):
        seen.append((tmp_path / "one.py").read_bytes())
        return (1, "", "")

    fake_processes.answers({}, default=always_red)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1
    assert set(seen) == {b"first = 1\n"}


def test_6558_a_red_combined_run_is_split_in_halves_down_to_single_rows_and_only_the_rows_red_alone_are_caught(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied = []

    def red_on_first_or_seventh(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        applied.append(broken)
        return (int(bool(broken & {"first", "seventh"})), "", "")

    fake_processes.answers({}, default=red_on_first_or_seventh)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    answers = ["caught", "unpinned", "unpinned", "unpinned", "unpinned", "unpinned", "caught", "unpinned"]
    assert (code, out) == (1, "".join(f"{name}: {answer}\n" for name, answer in zip(names, answers, strict=True)))
    assert {"first", "second"} in applied
    assert {"third", "fourth"} in applied


def test_6558_two_rows_that_name_one_file_by_relative_and_absolute_path_and_change_the_same_text_are_never_applied_in_one_run(
    run_cli, fake_processes, tmp_path
):
    original = b"total = price + tax + tip\n"
    (tmp_path / "one.py").write_bytes(original)
    rows = [
        {"name": "first", "file": "one.py", "old": "price + tax", "new": "price - tax"},
        {"name": "second", "file": str(tmp_path / "one.py"), "old": "tax + tip", "new": "tax - tip"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied = []

    def red_on_second(line, **kwargs):
        applied.append((tmp_path / "one.py").read_bytes())
        return (int(b"tax - tip" in applied[-1]), "", "")

    fake_processes.answers({}, default=red_on_second)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    alone = {b"total = price - tax + tip\n", b"total = price + tax - tip\n"}
    assert [state for state in applied if state not in alone | {original}] == []
    assert (code, out) == (1, "first: unpinned\nsecond: caught\n")


def test_6558_two_rows_that_change_the_same_text_and_are_both_green_are_each_run_alone_and_reported_unpinned(
    run_cli, fake_processes, tmp_path
):
    original = b"total = price + tax + tip\n"
    (tmp_path / "one.py").write_bytes(original)
    rows = [
        {"name": "first", "file": "one.py", "old": "price + tax", "new": "price - tax"},
        {"name": "second", "file": "one.py", "old": "tax + tip", "new": "tax - tip"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied = []

    def green(line, **kwargs):
        applied.append((tmp_path / "one.py").read_bytes())
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    broken = [b"total = price - tax + tip\n", b"total = price + tax - tip\n"]
    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\n")
    assert [state for state in applied if state != original] == broken


def test_6558_two_rows_that_name_one_file_by_relative_and_absolute_path_and_change_different_text_are_both_applied_together(
    run_cli, fake_processes, tmp_path
):
    original = b"first = 1\nsecond = 2\n"
    (tmp_path / "one.py").write_bytes(original)
    rows = [
        {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"},
        {"name": "second", "file": str(tmp_path / "one.py"), "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied = []

    def red_on_first(line, **kwargs):
        applied.append((tmp_path / "one.py").read_bytes())
        return (int(b"first = 10" in applied[-1]), "", "")

    fake_processes.answers({}, default=red_on_first)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: caught\nsecond: unpinned\n")
    assert b"first = 10\nsecond = 20\n" in applied


def test_6558_a_row_whose_case_run_alone_by_the_quiet_test_files_command_is_red_only_with_the_break_is_caught(
    run_cli, fake_processes, tmp_path
):
    original, broken = b"first = 1\n", b"first = 10\n"
    (tmp_path / "one.py").write_bytes(original)
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_first"
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": case}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    alone, together = [], []

    def answer(line, **kwargs):
        content = (tmp_path / "one.py").read_bytes()
        if "run-quiet --short" in line and case in line:
            alone.append(content)
            return (int(content == broken), "", "")
        assert line == "run-the-tests"
        together.append(content)
        return (0, "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=answer)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n")
    assert set(alone) == {original, broken}
    assert broken not in together


def test_6558_a_row_whose_case_stays_green_with_its_break_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_first.py::test_first"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = case
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    together = []

    def case_green_command_red_on_first(line, **kwargs):
        if "run-quiet --short" in line and "tests/test_first.py" in line:
            return (0, "", "")
        assert line == "run-the-tests"
        together.append({name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"})
        return (int("first" in together[-1]), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=case_green_command_red_on_first
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: caught\nsecond: unpinned\n")
    assert {"first", "second"} in together


def test_6558_when_every_row_is_caught_by_its_own_case_the_command_is_called_once_with_no_break_applied(
    run_cli, fake_processes, tmp_path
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
    together = []

    def each_case_red_on_its_own_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        for name in names:
            if "run-quiet --short" in line and f"tests/test_{name}.py::test_it" in line:
                return (int(name in broken), "", "")
        assert line == "run-the-tests"
        together.append(broken)
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=each_case_red_on_its_own_break
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n")
    assert together == [set()]


def test_6558_a_row_whose_case_is_red_without_its_break_too_is_applied_with_the_other_uncaught_rows_and_answered_by_the_command(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_first.py::test_first"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = case
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    together = []

    def case_always_red_command_red_on_second(line, **kwargs):
        if "run-quiet --short" in line and "tests/test_first.py" in line:
            return (1, "", "")
        assert line == "run-the-tests"
        together.append({name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"})
        return (int("second" in together[-1]), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=case_always_red_command_red_on_second
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\nsecond: caught\n")
    assert {"first", "second"} in together


def test_6558_with_no_quiet_test_files_command_a_rows_case_is_run_by_the_one_test_file_command_as_its_first_argument(
    run_cli, fake_processes, tmp_path
):
    original, broken = b"first = 1\n", b"first = 10\n"
    (tmp_path / "one.py").write_bytes(original)
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one --only="$1"\n')
    case = "tests/test_one.py::test_first"
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": case}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    alone = []

    def answer(line, **kwargs):
        argv = fake_processes_seen.argvs[-1]
        content = (tmp_path / "one.py").read_bytes()
        if argv[:2] == ["sh", "-c"]:
            alone.append((argv[2], argv[4:], content))
            return (int(content == broken), "", "")
        assert line == "run-the-tests"
        return (0, "", "")

    fake_processes_seen = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=answer
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n")
    assert sorted(alone) == [('run-one --only="$1"', [case], original), ('run-one --only="$1"', [case], broken)]


def test_6558_with_both_a_quiet_test_files_and_a_one_test_file_command_a_rows_case_runs_through_the_quiet_one_only(
    run_cli, fake_processes, tmp_path
):
    original, broken = b"first = 1\n", b"first = 10\n"
    (tmp_path / "one.py").write_bytes(original)
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\nveri: quiet test files: run-quiet --short\n')
    case = "tests/test_one.py::test_first"
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": case}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    lines = []

    def answer(line, **kwargs):
        lines.append(line)
        return (int((tmp_path / "one.py").read_bytes() == broken and case in line), "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=answer)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n")
    assert [line for line in lines if "run-quiet --short" in line and case in line]
    assert not [line for line in lines if "run-one" in line]


def test_6558_with_neither_a_quiet_test_files_nor_a_one_test_file_command_a_row_with_a_case_is_applied_with_the_other_rows_and_answered_by_the_command(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = "tests/test_first.py::test_first"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    together = []

    def command_red_on_first(line, **kwargs):
        assert line == "run-the-tests"
        together.append({name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"})
        return (int("first" in together[-1]), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=command_red_on_first
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: caught\nsecond: unpinned\n")
    assert {"first", "second"} in together


@pytest.mark.parametrize(
    "file, old, new",
    [
        ("one.py", "absent = 0", "absent = 1"),
        ("one.py", "twice = 1", "twice = 10"),
        ("none.py", "once = 2", "once = 20"),
        ("one.py", "once = 2", "once = 2"),
    ],
    ids=["old-not-in-file", "old-there-twice", "file-missing", "new-equals-old"],
)
def test_6558_a_row_whose_break_cannot_be_applied_is_no_answer_the_other_rows_are_still_answered_and_it_exits_2(
    run_cli, fake_processes, tmp_path, file, old, new
):
    (tmp_path / "one.py").write_bytes(b"twice = 1\ntwice = 1\nonce = 2\n")
    (tmp_path / "two.py").write_bytes(b"third = 3\n")
    rows = [
        {"name": "bad", "file": file, "old": old, "new": new},
        {"name": "good", "file": "two.py", "old": "third = 3", "new": "third = 30"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    fake_processes.answers({}, default=lambda line, **kwargs: (0, "", ""))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "bad: no-answer\ngood: unpinned\n")


def test_6558_a_row_whose_old_starts_at_two_overlapping_places_of_its_file_is_no_answer_and_its_break_is_never_applied(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"aaa\n")
    row = {"name": "overlapped", "file": "one.py", "old": "aa", "new": "b"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append((tmp_path / "one.py").read_bytes())
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "overlapped: no-answer\n")
    assert set(seen) == {b"aaa\n"}


@pytest.mark.parametrize(
    "status, output",
    [(4, "ERROR: found no tests\n"), (2, "ERROR collecting tests/test_one.py\n1 error during collection\n")],
    ids=["exit-4", "collection-error"],
)
def test_6558_a_row_whose_break_stops_its_own_case_from_loading_is_no_answer_the_other_rows_are_still_answered_and_it_exits_2(
    run_cli, fake_processes, tmp_path, status, output
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_first"
    rows = [
        {"name": "unloadable", "file": "one.py", "old": "first = 1", "new": "first = (", "case": case},
        {"name": "good", "file": "two.py", "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def case_fails_to_load_when_broken(line, **kwargs):
        if "run-quiet --short" in line and case in line and (tmp_path / "one.py").read_bytes() == b"first = (\n":
            return (status, output, "")
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=case_fails_to_load_when_broken
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "unloadable: no-answer\ngood: unpinned\n")


def test_6558_a_row_whose_red_run_names_a_file_that_failed_to_load_only_in_its_pytest_summary_is_no_answer_and_it_exits_2(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_first"
    rows = [
        {"name": "unloadable", "file": "one.py", "old": "first = 1", "new": "first = (", "case": case},
        {"name": "good", "file": "two.py", "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    summary = "=== short test summary info ===\nERROR tests/test_one.py\n1 error in 0.12s\n"

    def summary_names_the_file_when_broken(line, **kwargs):
        if "run-quiet --short" in line and case in line and (tmp_path / "one.py").read_bytes() == b"first = (\n":
            return (1, summary, "")
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=summary_names_the_file_when_broken
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "unloadable: no-answer\ngood: unpinned\n")


def test_6558_a_single_row_with_no_case_whose_red_run_names_a_file_that_failed_to_load_is_no_answer_and_exits_2(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = ("}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    summary = "=== short test summary info ===\nERROR tests/test_one.py\n1 error in 0.12s\n"

    def summary_names_the_file_when_broken(line, **kwargs):
        if (tmp_path / "one.py").read_bytes() == b"first = (\n":
            return (1, summary, "")
        return (0, "", "")

    fake_processes.answers({}, default=summary_names_the_file_when_broken)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "first: no-answer\n")


def test_6558_a_red_run_whose_pytest_summary_names_a_file_with_its_error_message_is_no_answer_and_exits_2(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = ("}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    summary = "=== short test summary info ===\nERROR tests/test_one.py - SyntaxError: '(' was never closed\n1 error in 0.12s\n"

    def summary_names_the_file_when_broken(line, **kwargs):
        if (tmp_path / "one.py").read_bytes() == b"first = (\n":
            return (1, summary, "")
        return (0, "", "")

    fake_processes.answers({}, default=summary_names_the_file_when_broken)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "first: no-answer\n")


def test_6558_a_row_whose_red_run_names_only_test_ids_in_its_pytest_error_summary_lines_is_caught_and_exits_0(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_first"
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": case}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    summary = f"=== short test summary info ===\nERROR {case} - RuntimeError: fixture broke\n1 error in 0.12s\n"

    def setup_error_when_broken(line, **kwargs):
        if "run-quiet --short" in line and case in line and (tmp_path / "one.py").read_bytes() == b"first = 10\n":
            return (1, summary, "")
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=setup_error_when_broken
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n")


def test_6558_a_row_that_stops_the_tests_from_loading_in_a_combined_run_and_is_singled_out_by_the_other_halfs_green_is_no_answer(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    rows = [
        {"name": "good", "file": "one.py", "old": "first = 1", "new": "first = 10"},
        {"name": "unloadable", "file": "two.py", "old": "second = 2", "new": "second = ("},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    summary = "=== short test summary info ===\nERROR tests/test_two.py\n1 error in 0.12s\n"

    def tests_fail_to_load_with_the_second_break(line, **kwargs):
        if (tmp_path / "two.py").read_bytes() == b"second = (\n":
            return (1, summary, "")
        return (0, "", "")

    fake_processes.answers({}, default=tests_fail_to_load_with_the_second_break)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "good: unpinned\nunloadable: no-answer\n")


def test_6558_a_row_whose_own_case_run_outlives_the_probe_timeout_is_no_answer_the_other_rows_are_still_answered_and_it_exits_2(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_first"
    rows = [
        {"name": "endless", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": case},
        {"name": "good", "file": "two.py", "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def case_never_returns_when_broken(line, **kwargs):
        if "run-quiet --short" in line and case in line and (tmp_path / "one.py").read_bytes() == b"first = 10\n":
            return HANGS
        return (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=case_never_returns_when_broken
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    bounds = []
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        if case in child.args and (tmp_path / "one.py").read_bytes() == b"first = 10\n":
            bounds.append(timeout)
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (2, "endless: no-answer\ngood: unpinned\n")
    assert bounds[:1] == [7]
    assert (tmp_path / "one.py").read_bytes() == b"first = 1\n"


def test_6558_a_row_whose_case_red_with_its_break_outlives_the_probe_timeout_with_no_break_applied_is_no_answer_the_other_rows_are_still_answered_and_it_exits_2(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_one.py::test_first"
    rows = [
        {"name": "endless", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": case},
        {"name": "good", "file": "two.py", "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def case_red_when_broken_and_never_returns_unbroken(line, **kwargs):
        if "run-quiet --short" in line and case in line:
            return (1, "", "") if (tmp_path / "one.py").read_bytes() == b"first = 10\n" else HANGS
        return (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=case_red_when_broken_and_never_returns_unbroken,
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (2, "endless: no-answer\ngood: unpinned\n")


def test_6558_of_two_rows_together_red_with_the_first_no_answer_alone_the_second_is_run_alone_and_is_unpinned_when_green(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    summary = "=== short test summary info ===\nERROR tests/test_first.py\n1 error in 0.12s\n"

    def red_together_first_unloadable_alone_second_green_alone(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if broken == {"first"}:
            return (1, summary, "")
        return (int(broken == {"first", "second"}), "", "")

    fake_processes.answers({}, default=red_together_first_unloadable_alone_second_green_alone)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "first: no-answer\nsecond: unpinned\n")


def test_6558_a_row_that_makes_the_combined_run_outlive_the_probe_timeout_is_split_out_as_no_answer_the_other_rows_are_still_answered_and_it_exits_2(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    rows = [
        {"name": "good", "file": "one.py", "old": "first = 1", "new": "first = 10"},
        {"name": "endless", "file": "two.py", "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def never_returns_with_the_second_break(line, **kwargs):
        if (tmp_path / "two.py").read_bytes() == b"second = 20\n":
            return HANGS
        return (0, "", "")

    fake = fake_processes.answers({}, default=never_returns_with_the_second_break)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (2, "good: unpinned\nendless: no-answer\n")
    assert (tmp_path / "two.py").read_bytes() == b"second = 2\n"


def test_6558_a_command_that_with_no_break_applied_outlives_the_probe_timeout_exits_2_with_one_stderr_line_and_no_row_answered(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def command_never_returns(line, **kwargs):
        if line != "run-the-tests":
            return (0, "", "")
        seen.append((tmp_path / "one.py").read_bytes())
        return HANGS

    fake = fake_processes.answers({}, default=command_never_returns)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1
    assert seen == [b"first = 1\n"]


@pytest.mark.parametrize(
    "bad_line",
    ["not json", '["name", "file", "old", "new"]', '{"name": "third", "file": "one.py", "old": "first = 1"}'],
    ids=["not-json", "no-object", "lacks-a-key"],
)
def test_6558_a_line_that_is_no_row_exits_2_with_one_stderr_line_naming_its_number_before_any_run(
    run_cli, fake_processes, tmp_path, bad_line
):
    (tmp_path / "one.py").write_bytes(b"first = 1\nsecond = 2\n")
    rows = [
        {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"},
        {"name": "second", "file": "one.py", "old": "second = 2", "new": "second = 20"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows) + bad_line + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (2, "")
    assert len(err.splitlines()) == 1
    assert seen == []
    assert re.search(r"\b3\b", err)


def test_6558_a_line_whose_name_file_old_or_new_is_not_text_exits_2_with_one_stderr_line_naming_its_number(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\nsecond = 2\n")
    good = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    bad = {"name": "second", "file": "one.py", "old": "second = 2", "new": "second = 20"}
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)
    break_check = importlib.import_module("veri.break_check")
    answered = {}
    for key in ("name", "file", "old", "new"):
        rows = [good, good, {**bad, key: 7}]
        (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
        code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)
        answered[key] = (code, out, len(err.splitlines()), bool(re.search(r"\bline 3\b", err)))

    assert answered == dict.fromkeys(("name", "file", "old", "new"), (2, "", 1, True))
    assert seen == []


def test_6558_arguments_without_the_separator_or_with_no_command_after_it_exit_2_with_the_usage_line(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append(line)
        return (0, "", "")

    fake_processes.answers({}, default=green)
    break_check = importlib.import_module("veri.break_check")
    refused = {
        "no-separator": ["breaks.jsonl", "run-the-tests", "a-test-file"],
        "no-command": ["breaks.jsonl", "--"],
    }
    answered = {shape: run_cli(break_check, argv, cwd=tmp_path) for shape, argv in refused.items()}

    for shape, (code, out, err) in answered.items():
        assert (code, out) == (2, ""), shape
        (line,) = err.splitlines()
        assert line.startswith("usage: break-check.sh <breaks-file> "), shape
        assert line.endswith("-- <command…>"), shape
    assert seen == []


def test_6558_rows_applied_together_never_rewrite_the_text_another_row_inserted(
    run_cli, fake_processes, tmp_path
):
    original = b"flag = ready()\nenabled = False\n"
    (tmp_path / "one.py").write_bytes(original)
    rows = [
        {"name": "flag", "file": "one.py", "old": "ready()", "new": "not False"},
        {"name": "enabled", "file": "one.py", "old": "False", "new": "True"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    seen = []

    def green(line, **kwargs):
        seen.append((tmp_path / "one.py").read_bytes())
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert [state for state in seen if state != original] == [b"flag = not False\nenabled = True\n"]


def test_6558_in_a_half_proven_red_by_the_other_halfs_green_a_sub_half_of_two_rows_proven_red_the_same_way_is_not_run(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied = []

    def red_on_seventh(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        applied.append(broken)
        return (int("seventh" in broken), "", "")

    fake_processes.answers({}, default=red_on_seventh)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    answers = ["caught" if name == "seventh" else "unpinned" for name in names]
    assert (code, out) == (1, "".join(f"{name}: {answer}\n" for name, answer in zip(names, answers, strict=True)))
    assert {"fifth", "sixth", "seventh", "eighth"} not in applied
    assert {"seventh", "eighth"} not in applied


def test_6558_a_row_whose_old_holds_non_ascii_text_is_applied_as_exactly_its_break_and_the_bytes_after_it_stay(
    run_cli, fake_processes, tmp_path
):
    original = "naïve = 'café →'\nkept = 2\n".encode()
    (tmp_path / "one.py").write_bytes(original)
    row = {"name": "first", "file": "one.py", "old": "naïve = 'café →'", "new": "naïve = 'thé'"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    seen = []

    def green(line, **kwargs):
        seen.append((tmp_path / "one.py").read_bytes())
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert [state for state in seen if state != original] == ["naïve = 'thé'\nkept = 2\n".encode()]


def test_6558_two_rows_whose_old_texts_overlap_only_past_a_non_ascii_character_are_never_applied_in_one_run(
    run_cli, fake_processes, tmp_path
):
    original = "éé=ab\n".encode()
    (tmp_path / "one.py").write_bytes(original)
    rows = [
        {"name": "first", "file": "one.py", "old": "éé=ab", "new": "éé!=ab"},
        {"name": "second", "file": "one.py", "old": "b", "new": "c"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied = []

    def red_on_second(line, **kwargs):
        applied.append((tmp_path / "one.py").read_bytes())
        return (int(applied[-1] == "éé=ac\n".encode()), "", "")

    fake_processes.answers({}, default=red_on_second)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    alone = {"éé!=ab\n".encode(), "éé=ac\n".encode()}
    assert [state for state in applied if state not in alone | {original}] == []
    assert (code, out) == (1, "first: unpinned\nsecond: caught\n")


@pytest.mark.parametrize("latest_seconds, bound", [(400, 800), (200, 600)])
def test_6558_with_the_probe_timeout_unset_every_run_is_bounded_by_twice_the_latest_green_changed_run_and_never_below_600(
    run_cli, fake_processes, monkeypatch, tmp_path, latest_seconds, bound
):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    (tmp_path / ".tdd").mkdir()
    record = {"event": "test-run", "tier": "changed", "suites": "a", "seconds": latest_seconds, "status": 0}
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(record) + "\n")
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10", "case": "tests/test_one.py"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")

    def only_the_case_is_red(line, **kwargs):
        return (int("run-quiet --short" in line), "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=only_the_case_is_red)
    bounds = set()
    communicate = FakePopen.communicate

    def recording_the_bound(child, input=None, timeout=None):
        for command in ("run-the-tests", "run-quiet --short"):
            if command in " ".join(child.args):
                bounds.add((command, (tmp_path / "one.py").read_bytes(), timeout))
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", recording_the_bound)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n")
    assert bounds == {
        ("run-the-tests", b"first = 1\n", bound),
        ("run-quiet --short", b"first = 10\n", bound),
        ("run-quiet --short", b"first = 1\n", bound),
        ("run-the-tests", b"first = 10\n", bound),
    }


def test_6558_the_bytecode_cache_directory_made_for_each_run_with_breaks_applied_is_removed_with_its_contents_after_it(
    run_cli, fake_processes, tmp_path
):
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    made, outlived = [], []

    def red_when_broken_leaving_bytecode(line, **kwargs):
        outlived.extend(cache for cache in made if os.path.exists(cache))
        broken = any((tmp_path / f"{name}.py").read_bytes() == b"broken\n" for name in names)
        if broken:
            cache = kwargs["env"]["PYTHONPYCACHEPREFIX"]
            with open(os.path.join(cache, "module.pyc"), "wb") as compiled:
                compiled.write(b"compiled")
            made.append(cache)
        return (int(broken), "", "")

    fake_processes.answers({}, default=red_when_broken_leaving_bytecode)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\nsecond: caught\n")
    assert len(made) > 1
    assert outlived == []
    assert [cache for cache in made if os.path.exists(cache)] == []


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


def test_6585_rows_are_grouped_first_fit_by_the_text_they_change_and_one_green_command_run_per_group_answers_them_before_any_test_file(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    (tmp_path / "one.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "two.py").write_bytes(b"area = width * height * depth\n")
    (tmp_path / "three.py").write_bytes(b"kept = 1\n")
    rows = [
        {"name": "first", "file": "one.py", "old": "price + tax", "new": "price - tax"},
        {"name": "second", "file": "one.py", "old": "tax + tip", "new": "tax - tip"},
        {"name": "third", "file": "two.py", "old": "width * height", "new": "width / height"},
        {"name": "fourth", "file": "two.py", "old": "height * depth", "new": "height / depth"},
        {"name": "fifth", "file": "three.py", "old": "kept = 1", "new": "kept = 2"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    applied, file_runs = [], []

    def green(line, **kwargs):
        broken = {row["name"] for row in rows if row["new"] in (tmp_path / row["file"]).read_text()}
        if "run-quiet --short" in line:
            file_runs.append(broken)
        elif broken:
            applied.append(broken)
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert applied == [{"first", "third", "fifth"}, {"second", "fourth"}]
    assert file_runs == []
    assert sorted(out.splitlines()) == sorted(f"{row['name']}: unpinned" for row in rows)
    assert code == 1


def test_6585_a_group_of_one_row_whose_command_run_is_red_is_caught_by_that_run_and_no_given_test_file_is_run(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    applied, file_runs = [], []

    def red_in_the_command_only(line, **kwargs):
        broken = row["new"] in (tmp_path / "one.py").read_text()
        if "run-quiet --short" in line:
            file_runs.append(broken)
        elif broken:
            applied.append(broken)
            return (1, "", "")
        return (0, "", "")

    fake_processes.answers({}, default=red_in_the_command_only)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert file_runs == []
    assert applied == [True]
    assert (code, out) == (0, "first: caught\n")


@pytest.mark.parametrize("with_the_break", [HANGS, NOT_LOADED], ids=["outlives-the-bound", "tests-not-loaded"])
def test_6585_a_group_of_one_row_whose_command_run_hangs_or_loads_no_tests_is_then_tried_and_caught_in_the_given_test_file(
    with_the_break, run_cli, fake_processes, monkeypatch, tmp_path
):
    given_file = "tests/test_one.py"
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    runs = []

    def red_in_the_file(line, **kwargs):
        broken = row["new"] in (tmp_path / "one.py").read_text()
        if "run-quiet --short" in line:
            runs.append(("file", broken))
            return (int(broken), "", "")
        if line != "run-the-tests":
            return (0, "", "")
        runs.append(("command", broken))
        return with_the_break if broken else (0, "", "")

    fake = fake_processes.answers({}, default=red_in_the_file)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", given_file, "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert runs == [("command", False), ("command", True), ("file", False), ("file", True)]
    assert (code, out) == (0, "first: caught\n"), err


@pytest.mark.parametrize("with_the_break", [HANGS, NOT_LOADED], ids=["outlives-the-bound", "tests-not-loaded"])
def test_6585_a_group_of_one_row_whose_command_run_hangs_or_loads_no_tests_and_no_test_file_catches_is_no_answer_with_no_second_command_run(
    with_the_break, run_cli, fake_processes, monkeypatch, tmp_path
):
    given_file = "tests/test_one.py"
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")
    runs = []

    def green_in_the_file(line, **kwargs):
        broken = row["new"] in (tmp_path / "one.py").read_text()
        if "run-quiet --short" in line:
            runs.append(("file", broken))
        elif line == "run-the-tests":
            runs.append(("command", broken))
            if broken:
                return with_the_break
        return (0, "", "")

    fake = fake_processes.answers({}, default=green_in_the_file)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check,
        ["breaks.jsonl", given_file, "--", "run-the-tests"],
        env={"VERI_MUTATION_PROBE_TIMEOUT": "7"},
        cwd=tmp_path,
    )

    assert runs == [("command", False), ("command", True), ("file", False), ("file", True)]
    assert (code, out) == (2, "first: no-answer\n"), err


def test_6585_a_red_group_that_the_given_test_file_does_not_catch_is_split_in_halves_without_a_second_command_run_of_the_whole_group(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    runs = []

    def red_on_second_in_the_command_only(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line:
            if broken:
                runs.append(("file", broken))
        elif line == "run-the-tests" and broken:
            runs.append(("command", broken))
            return (int("second" in broken), "", "")
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_on_second_in_the_command_only
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert runs == [("command", {"first", "second"}), ("file", {"first", "second"}), ("command", {"first"})]
    assert (code, out) == (1, "first: unpinned\nsecond: caught\n"), err


@pytest.mark.parametrize("with_both_breaks", [HANGS, NOT_LOADED], ids=["outlives-the-bound", "tests-not-loaded"])
def test_6585_a_group_of_two_rows_whose_command_run_hangs_or_loads_no_tests_and_no_test_file_catches_is_split_without_a_second_command_run_of_it(
    with_both_breaks, run_cli, fake_processes, monkeypatch, tmp_path
):
    given_file = "tests/test_one.py"
    names = ["first", "second"]
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: `run-quiet --short`\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_one.py").write_bytes(b"")
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    runs = []

    def no_answer_from_the_command_with_both_breaks(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if "run-quiet --short" in line:
            if broken:
                runs.append(("file", broken))
        elif line == "run-the-tests" and broken:
            runs.append(("command", broken))
            if broken == set(names):
                return with_both_breaks
        return (0, "", "")

    fake = fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=no_answer_from_the_command_with_both_breaks,
    )
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert runs == [
        ("command", {"first", "second"}),
        ("file", {"first", "second"}),
        ("command", {"first"}),
        ("command", {"second"}),
    ]
    assert (code, out) == (1, "first: unpinned\nsecond: unpinned\n"), err


def test_6585_the_two_rows_left_of_a_red_group_of_three_after_a_test_file_catches_one_are_run_together_by_the_command_once(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    names = ["first", "second", "third"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    command_runs = []

    def red_on_the_second_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if line == "run-the-tests" and broken:
            command_runs.append(broken)
        return (int("second" in broken), "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_on_the_second_break)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert command_runs == [set(names), {"first", "third"}], (out, err)
    assert (code, out) == (1, "second: caught\nfirst: unpinned\nthird: unpinned\n"), err


def test_6585_two_red_groups_of_which_no_test_file_catches_a_row_are_each_split_on_their_own(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    texts = {"first": "price + tax", "second": "tax + tip", "third": "width * height", "fourth": "height * depth"}
    files = {"first": "one.py", "second": "one.py", "third": "two.py", "fourth": "two.py"}
    (tmp_path / "one.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "two.py").write_bytes(b"area = width * height * depth\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": files[name], "old": text, "new": f"<{name}>"} for name, text in texts.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    command_runs = []

    def red_in_the_command_on_third_or_fourth(line, **kwargs):
        broken = {name for name in texts if f"<{name}>" in (tmp_path / files[name]).read_text()}
        if line != "run-the-tests" or not broken:
            return (0, "", "")
        command_runs.append(broken)
        return (int(bool(broken & {"third", "fourth"})), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_in_the_command_on_third_or_fourth
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    groups = [{"first", "third"}, {"second", "fourth"}]
    assert command_runs[:2] == groups, (out, err)
    assert [run for run in command_runs[2:] if run in groups or all(run & group for group in groups)] == []
    assert sorted(out.splitlines()) == ["first: unpinned", "fourth: caught", "second: unpinned", "third: caught"], err
    assert code == 1


def test_6585_a_red_group_of_two_that_follows_a_red_group_of_four_in_the_rows_is_not_run_whole_again(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    changes = {
        "c": ("c.py", "kept"),
        "d": ("d.py", "kept"),
        "a1": ("a.py", "price + tax"),
        "b1": ("b.py", "width * height"),
        "a2": ("a.py", "tax + tip"),
        "b2": ("b.py", "height * depth"),
    }
    (tmp_path / "c.py").write_bytes(b"kept\n")
    (tmp_path / "d.py").write_bytes(b"kept\n")
    (tmp_path / "a.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "b.py").write_bytes(b"area = width * height * depth\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": file, "old": old, "new": f"<{name}>"} for name, (file, old) in changes.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    command_runs = []

    def red_in_the_command_on_b1_or_b2(line, **kwargs):
        broken = {name for name, (file, _) in changes.items() if f"<{name}>" in (tmp_path / file).read_text()}
        if line != "run-the-tests" or not broken:
            return (0, "", "")
        command_runs.append(broken)
        return (int(bool(broken & {"b1", "b2"})), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_in_the_command_on_b1_or_b2
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    groups = [{"c", "d", "a1", "b1"}, {"a2", "b2"}]
    assert command_runs[:2] == groups, (out, err)
    assert [run for run in command_runs[2:] if run in groups or all(run & group for group in groups)] == []
    answers = ["a1: unpinned", "a2: unpinned", "b1: caught", "b2: caught", "c: unpinned", "d: unpinned"]
    assert sorted(out.splitlines()) == answers, err
    assert code == 1


def test_6585_of_two_red_groups_the_one_a_test_file_catches_a_row_of_has_its_other_rows_run_together_by_the_command_once(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    changes = {
        "a1": ("a.py", "price + tax"),
        "a2": ("a.py", "tax + tip"),
        "b1": ("b.py", "width * height"),
        "b2": ("b.py", "height * depth"),
        "c": ("c.py", "kept"),
    }
    (tmp_path / "a.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "b.py").write_bytes(b"area = width * height * depth\n")
    (tmp_path / "c.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": file, "old": old, "new": f"<{name}>"} for name, (file, old) in changes.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    command_runs = []

    def red_on_c_and_in_the_command_on_b2_too(line, **kwargs):
        broken = {name for name, (file, _) in changes.items() if f"<{name}>" in (tmp_path / file).read_text()}
        if line != "run-the-tests":
            return (int("c" in broken), "", "")
        if broken:
            command_runs.append(broken)
        return (int(bool(broken & {"b2", "c"})), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_on_c_and_in_the_command_on_b2_too
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert command_runs[:2] == [{"a1", "b1", "c"}, {"a2", "b2"}], (out, err)
    assert [run for run in command_runs[2:] if run & {"a1", "b1"}] == [{"a1", "b1"}]
    answers = ["a1: unpinned", "a2: unpinned", "b1: unpinned", "b2: caught", "c: caught"]
    assert sorted(out.splitlines()) == answers, err
    assert code == 1


def test_6585_rows_that_change_the_same_text_are_applied_to_a_test_file_in_groups_and_none_alone_when_they_are_green(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    texts = {"first": "price + tax", "second": "tax + tip", "third": "width * height", "fourth": "height * depth"}
    files = {"first": "one.py", "second": "one.py", "third": "two.py", "fourth": "two.py"}
    (tmp_path / "one.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "two.py").write_bytes(b"area = width * height * depth\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": files[name], "old": text, "new": f"<{name}>"} for name, text in texts.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []

    def red_in_the_command_only(line, **kwargs):
        broken = {name for name in texts if f"<{name}>" in (tmp_path / files[name]).read_text()}
        if not broken:
            return (0, "", "")
        if "run-quiet --short" in line:
            file_runs.append(sorted(broken))
            return (0, "", "")
        return (1, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_in_the_command_only
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert sorted(file_runs) == [["first", "third"], ["fourth", "second"]], (out, err)
    assert (code, out) == (0, "first: caught\nthird: caught\nsecond: caught\nfourth: caught\n"), err


def test_6585_against_a_test_file_only_the_rows_of_a_group_that_is_not_green_there_are_run_alone(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    texts = {"first": "price + tax", "second": "tax + tip", "third": "width * height", "fourth": "height * depth"}
    files = {"first": "one.py", "second": "one.py", "third": "two.py", "fourth": "two.py"}
    (tmp_path / "one.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "two.py").write_bytes(b"area = width * height * depth\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": files[name], "old": text, "new": f"<{name}>"} for name, text in texts.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    file_runs = []

    def the_file_red_on_the_third_and_the_command_on_the_second_or_third(line, **kwargs):
        broken = {name for name in texts if f"<{name}>" in (tmp_path / files[name]).read_text()}
        if "run-quiet --short" in line:
            if broken:
                file_runs.append(sorted(broken))
            return (int("third" in broken), "", "")
        return (int(bool(broken & {"second", "third"})), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")},
        default=the_file_red_on_the_third_and_the_command_on_the_second_or_third,
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert sorted(file_runs) == [["first"], ["first", "third"], ["fourth", "second"], ["third"]], (out, err)
    answers = ["first: unpinned", "fourth: unpinned", "second: caught", "third: caught"]
    assert sorted(out.splitlines()) == answers, err
    assert code == 1


def test_6585_a_budget_that_ends_during_the_commands_run_of_the_second_group_keeps_the_first_groups_answers_and_starts_no_further_run(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    given_file = "tests/test_one.py"
    texts = {"first": "price + tax", "second": "tax + tip", "third": "width * height", "fourth": "height * depth"}
    files = {"first": "one.py", "second": "one.py", "third": "two.py", "fourth": "two.py"}
    originals = {"one.py": b"total = price + tax + tip\n", "two.py": b"area = width * height * depth\n"}
    for name, content in originals.items():
        (tmp_path / name).write_bytes(content)
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": files[name], "old": text, "new": f"<{name}>"} for name, text in texts.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def the_second_groups_run_never_returns(line, **kwargs):
        if line.startswith("git "):
            return (0, f"{tmp_path}\n", "")
        broken = {name for name in texts if f"<{name}>" in (tmp_path / files[name]).read_text()}
        runs.append((line, broken))
        return HANGS if broken == {"second", "fourth"} else (0, "", "")

    fake = fake_processes.answers({}, default=the_second_groups_run_never_returns)
    monkeypatch.setattr(os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    communicate = FakePopen.communicate

    def passing_the_time_it_waits(child, input=None, timeout=None):
        if child.poll() is None:
            now[0] += timeout
        return communicate(child, input, timeout)

    monkeypatch.setattr(FakePopen, "communicate", passing_the_time_it_waits)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(
        break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"],
        env={"VERI_BREAK_CHECK_BUDGET": "100", "VERI_MUTATION_PROBE_TIMEOUT": "600"}, cwd=tmp_path
    )

    answers = "first: unpinned\nthird: unpinned\nsecond: unchecked\nfourth: unchecked\n"
    assert (code, out, now[0] - 1000.0) == (2, answers, 100.0), err
    assert runs == [
        ("run-the-tests", set()),
        ("run-the-tests", {"first", "third"}),
        ("run-the-tests", {"second", "fourth"}),
    ]
    assert {name: (tmp_path / name).read_bytes() for name in originals} == originals


def test_6585_in_one_call_rows_caught_by_case_file_and_command_an_unpinned_one_and_an_unappliable_one_are_each_answered_once(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    names = ["by-case", "by-file", "by-command", "by-nothing", "not-there"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    case = "tests/test_own.py::test_own"
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    rows[0]["case"] = case
    rows[-1]["old"] = "absent"
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))

    def each_red_on_its_own_rows(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if line.endswith(case):
            return (int("by-case" in broken), "", "")
        if line.endswith(given_file):
            return (int("by-file" in broken), "", "")
        if line == "run-the-tests":
            return (int(bool(broken & {"by-case", "by-file", "by-command"})), "", "")
        return (0, "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=each_red_on_its_own_rows
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    answers = [
        "by-case: caught",
        "by-command: caught",
        "by-file: caught",
        "by-nothing: unpinned",
        "not-there: no-answer",
    ]
    assert (code, sorted(out.splitlines())) == (2, answers), err


def test_6585_a_budget_that_ends_during_the_commands_run_of_the_first_of_three_groups_starts_no_run_for_the_other_two(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    rows = [{"name": name, "file": "one.py", "old": "kept", "new": name} for name in ("first", "second", "third")]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    runs = []

    def no_broken_run_returns(line, **kwargs):
        if line.startswith("git "):
            return (0, f"{tmp_path}\n", "")
        content = (tmp_path / "one.py").read_bytes()
        runs.append((line, content))
        return (0, "", "") if content == b"kept\n" else HANGS

    fake = fake_processes.answers({}, default=no_broken_run_returns)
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

    answers = "first: unchecked\nsecond: unchecked\nthird: unchecked\n"
    assert (code, out, now[0] - 1000.0) == (2, answers, 100.0), err
    assert runs == [("run-the-tests", b"kept\n"), ("run-the-tests", b"first\n")]
    assert (tmp_path / "one.py").read_bytes() == b"kept\n"


def test_6585_a_red_group_whose_rows_are_all_caught_by_a_test_file_gets_no_further_command_run(
    run_cli, fake_processes, tmp_path
):
    given_file = "tests/test_one.py"
    names = ["first", "second"]
    for name in names:
        (tmp_path / f"{name}.py").write_bytes(b"kept\n")
    (tmp_path / "CLAUDE.md").write_text("veri: quiet test files: run-quiet --short\n")
    rows = [{"name": name, "file": f"{name}.py", "old": "kept", "new": "broken"} for name in names]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    command_runs = []

    def red_with_any_break(line, **kwargs):
        broken = {name for name in names if (tmp_path / f"{name}.py").read_bytes() == b"broken\n"}
        if line == "run-the-tests":
            command_runs.append(broken)
        return (int(bool(broken)), "", "")

    fake_processes.answers({"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_with_any_break)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", given_file, "--", "run-the-tests"], cwd=tmp_path)

    assert command_runs == [set(), set(names)], (out, err)
    assert (code, out) == (0, "first: caught\nsecond: caught\n"), err


def test_6585_of_two_identical_rows_one_held_as_stuck_is_left_out_of_its_groups_split_and_each_row_is_answered_once(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    (tmp_path / "two.py").write_bytes(b"second = 2\n")
    twice = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    other = {"name": "second", "file": "two.py", "old": "second = 2", "new": "second = 20"}
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in (twice, other, twice)))

    def first_alone_loads_no_tests(line, **kwargs):
        first = twice["new"] in (tmp_path / "one.py").read_text()
        second = other["new"] in (tmp_path / "two.py").read_text()
        if first and not second:
            return NOT_LOADED
        return (int(first), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=first_alone_loads_no_tests
    )

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert sorted(out.splitlines()) == ["first: no-answer", "first: no-answer", "second: unpinned"], err
    assert code == 2


def test_6585_a_groups_answers_are_printed_before_the_next_groups_run_of_the_command_starts(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    (tmp_path / "two.py").write_bytes(b"kept\n")
    rows = [
        {"name": "first", "file": "one.py", "old": "kept", "new": "broken"},
        {"name": "second", "file": "two.py", "old": "kept", "new": "broken"},
        {"name": "third", "file": "one.py", "old": "kept", "new": "other"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    flushed = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(flushed, encoding="utf-8"))
    flushed_as_the_second_group_ran = []

    def green(line, **kwargs):
        if (tmp_path / "one.py").read_bytes() == b"other\n":
            flushed_as_the_second_group_ran.append(flushed.getvalue())
        return (0, "", "")

    fake_processes.answers({}, default=green)

    break_check = importlib.import_module("veri.break_check")
    run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert flushed_as_the_second_group_ran == [b"first: unpinned\nsecond: unpinned\n"]


def test_6585_a_held_rows_no_answer_line_is_printed_before_another_red_group_is_halved_under_the_command(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"kept\n")
    (tmp_path / "two.py").write_bytes(b"kept\n")
    rows = [
        {"name": "first", "file": "one.py", "old": "kept", "new": "broken"},
        {"name": "second", "file": "two.py", "old": "kept", "new": "broken"},
        {"name": "held", "file": "one.py", "old": "kept", "new": "unloadable"},
    ]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    flushed = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(flushed, encoding="utf-8"))
    flushed_as_the_first_half_ran = []

    def red_on_first_and_unloaded_on_held(line, **kwargs):
        one, two = (tmp_path / "one.py").read_bytes(), (tmp_path / "two.py").read_bytes()
        if one == b"unloadable\n":
            return NOT_LOADED
        if (one, two) == (b"broken\n", b"kept\n"):
            flushed_as_the_first_half_ran.append(flushed.getvalue())
        return (int(one == b"broken\n"), "", "")

    fake_processes.answers(
        {"git rev-parse --show-toplevel": (0, f"{tmp_path}\n", "")}, default=red_on_first_and_unloaded_on_held
    )

    break_check = importlib.import_module("veri.break_check")
    run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert flushed_as_the_first_half_ran == [b"held: no-answer\n"]


def test_6585_a_budget_that_ends_during_the_commands_run_of_the_first_group_leaves_both_rows_of_the_second_unchecked(
    run_cli, fake_processes, monkeypatch, tmp_path
):
    texts = {"first": "price + tax", "second": "tax + tip", "third": "width * height", "fourth": "height * depth"}
    files = {"first": "one.py", "second": "one.py", "third": "two.py", "fourth": "two.py"}
    (tmp_path / "one.py").write_bytes(b"total = price + tax + tip\n")
    (tmp_path / "two.py").write_bytes(b"area = width * height * depth\n")
    rows = [{"name": name, "file": files[name], "old": text, "new": f"<{name}>"} for name, text in texts.items()]
    (tmp_path / "breaks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    now = [1000.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    def no_broken_run_returns(line, **kwargs):
        if line.startswith("git "):
            return (0, f"{tmp_path}\n", "")
        broken = any(f"<{name}>" in (tmp_path / files[name]).read_text() for name in texts)
        return HANGS if broken else (0, "", "")

    fake = fake_processes.answers({}, default=no_broken_run_returns)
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

    answers = ["first: unchecked", "fourth: unchecked", "second: unchecked", "third: unchecked"]
    assert (code, sorted(out.splitlines())) == (2, answers), err


def test_6585_a_group_whose_command_run_exits_0_is_unpinned_though_its_output_holds_an_error_line(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")

    def green_with_an_error_line(line, **kwargs):
        broken = row["new"] in (tmp_path / "one.py").read_text()
        return (0, "ERROR tests/test_other.py\n" if broken else "", "")

    fake_processes.answers({}, default=green_with_an_error_line)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (1, "first: unpinned\n"), err
