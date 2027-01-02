"""In-process cases for veri/break_check.py: runs that outlive the probe timeout."""
import importlib
import json
import os

import pytest

from process_fakes import HANGS, FakePopen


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
