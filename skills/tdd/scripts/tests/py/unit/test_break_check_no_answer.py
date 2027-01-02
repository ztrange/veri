"""In-process cases for veri/break_check.py: rows that get no answer."""
import importlib
import json

import pytest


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
