"""In-process cases for veri/break_check.py: rows that change the same text or name one file."""
import importlib
import json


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
