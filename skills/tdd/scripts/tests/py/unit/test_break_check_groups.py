"""In-process cases for veri/break_check.py: rows grouped by the text they change, one command run per group."""
import importlib
import io
import json
import sys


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
