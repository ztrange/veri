"""In-process cases for veri/break_check.py, the module break-check.sh is a shim over."""
import importlib
import json
import re

import pytest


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
