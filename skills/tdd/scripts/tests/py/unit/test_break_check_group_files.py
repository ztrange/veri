"""In-process cases for veri/break_check.py: groups against test files, stuck command runs and the budget."""
import importlib
import io
import json
import os
import sys
import time

import pytest
from break_check_support import NOT_LOADED

from process_fakes import HANGS, FakePopen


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
