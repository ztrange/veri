"""In-process cases for veri/break_check.py, the module break-check.sh is a shim over."""
import importlib
import json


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


def test_6558_a_single_row_whose_run_with_its_break_is_red_is_reported_caught_and_exits_0(
    run_cli, fake_processes, tmp_path
):
    (tmp_path / "one.py").write_bytes(b"first = 1\n")
    row = {"name": "first", "file": "one.py", "old": "first = 1", "new": "first = 10"}
    (tmp_path / "breaks.jsonl").write_text(json.dumps(row) + "\n")

    def red_when_broken(line, **kwargs):
        return (int((tmp_path / "one.py").read_bytes() == b"first = 10\n"), "", "")

    fake_processes.answers({}, default=red_when_broken)

    break_check = importlib.import_module("veri.break_check")
    code, out, err = run_cli(break_check, ["breaks.jsonl", "--", "run-the-tests"], cwd=tmp_path)

    assert (code, out) == (0, "first: caught\n")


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
