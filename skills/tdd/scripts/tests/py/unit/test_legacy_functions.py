"""In-process cases for veri/legacy_functions.py, the module legacy-functions.sh is a shim over."""
import importlib
import json
import subprocess

import pytest

GOOD = "FUNCTION: src/a.py | frob | legacy\nMUTATION: src/a.py | return 1 | return 2\n"


@pytest.fixture
def legacy_functions():
    return importlib.import_module("veri.legacy_functions")


def with_git(stub=None, status=""):
    """A subprocess.run fake: `git status` answers <status>, any other git call nothing, the rest <stub>."""
    def run(args, *rest, **kwargs):
        words = [str(word) for word in args]
        if words[0] == "git":
            return subprocess.CompletedProcess(args, 0, status if "status" in words else "", "")
        return stub(args, *rest, **kwargs) if stub else subprocess.CompletedProcess(args, 0, "", "")

    return run


@pytest.mark.parametrize("report", [
    None,
    "I looked at the plan.\n",
    GOOD + "FUNCTION: src/a.py | nitz\n",
    GOOD + "FUNCTION: src/a.py | nitz | untested\n",
    GOOD + "FUNCTION: src/a.py | nitz | legacy\n",
    "FUNCTION: src/a.py | nitz | legacy\n" + GOOD,
    GOOD + "FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | return 3\n",
], ids=["no-file", "no-function-line", "two-fields", "unknown-status", "last-without-mutation",
        "first-without-mutation", "two-field-mutation"])
def test_a_report_that_cannot_be_read_exits_2_with_one_stderr_line_probing_and_recording_nothing(
        tmp_path, run_cli, monkeypatch, legacy_functions, report):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    if report is not None:
        (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    started = []

    def spy(args, *_, **__):
        started.append(" ".join(map(str, args)))
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(subprocess, "run", spy)

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, len(err.splitlines()), [c for c in started if "mutation-probe" in c],
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, 1, [], False)


@pytest.mark.parametrize("report", [
    "FUNCTION: none\n",
    "FUNCTION: src/a.py | frob | watched\nFUNCTION: src/a.py | nitz | watched\n",
], ids=["none", "all-watched"])
def test_a_report_naming_no_legacy_function_exits_3_and_leaves_an_empty_record(
        tmp_path, run_cli, monkeypatch, legacy_functions, report):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    monkeypatch.setattr(subprocess, "run", with_git())

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (3, "")


def test_legacy_functions_whose_breaks_all_stay_unnoticed_are_recorded_and_a_watched_one_is_not(
        tmp_path, run_cli, monkeypatch, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text(
        "def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n\n\ndef quux():\n    return 5\n")
    (tmp_path / ".tdd").mkdir()
    report = (GOOD + "MUTATION: src/a.py | return 1 | return None\n"
              "FUNCTION: src/a.py | nitz | watched\n"
              "FUNCTION: src/a.py | quux | legacy\nMUTATION: src/a.py | return 5 | return 6\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def stay_green(args, *_, **__):
        probe = "mutation-probe" in " ".join(map(str, args))
        return subprocess.CompletedProcess(args, 1 if probe else 0, "" if probe else "make test\n", "")

    monkeypatch.setattr(subprocess, "run", with_git(stay_green))

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (0, "src/a.py | frob\nsrc/a.py | quux\n")


def test_a_break_only_the_all_tier_command_notices_keeps_its_function_out_of_the_record(
        tmp_path, run_cli, monkeypatch, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = ("FUNCTION: src/a.py | frob | legacy\n"
              "MUTATION: src/a.py | return 1 | return 2\n"
              "MUTATION: src/a.py | return 1 | return None\n"
              "FUNCTION: src/a.py | nitz | legacy\n"
              "MUTATION: src/a.py | return 3 | return 4\n"
              "MUTATION: src/a.py | return 3 | return None\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")
    probed = []

    def only_the_all_tier_notices(args, *_, **__):
        words = [str(word) for word in args]
        if "mutation-probe" not in words[0]:
            return subprocess.CompletedProcess(args, 0, "make unit\n" if "fast" in words else "make test\n", "")
        end = words.index("--")
        broken = tuple(words[end - 3:end])
        probed.append(broken)
        killed = broken[1:] == ("return 1", "return None") and "make test" in " ".join(words[end + 1:])
        return subprocess.CompletedProcess(args, 0 if killed else 1, "", "")

    monkeypatch.setattr(subprocess, "run", with_git(only_the_all_tier_notices))

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None, sorted(probed)) == (0, "src/a.py | nitz\n", [
        ("src/a.py", "return 1", "return 2"),
        ("src/a.py", "return 1", "return None"),
        ("src/a.py", "return 3", "return 4"),
        ("src/a.py", "return 3", "return None"),
    ])


def test_legacy_functions_that_each_have_a_break_killed_exit_3_and_leave_an_empty_record(
        tmp_path, run_cli, monkeypatch, legacy_functions):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = (GOOD + "MUTATION: src/a.py | return 1 | return None\n"
              "FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | return 3 | return 4\n")
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def one_break_of_each_is_killed(args, *_, **__):
        words = [str(word) for word in args]
        if "mutation-probe" not in words[0]:
            return subprocess.CompletedProcess(args, 0, "make test\n", "")
        new = words[words.index("--") - 1]
        return subprocess.CompletedProcess(args, 0 if new in ("return None", "return 4") else 1, "", "")

    monkeypatch.setattr(subprocess, "run", with_git(one_break_of_each_is_killed))

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    record = tmp_path / ".tdd" / "issue-7-legacy"
    assert (code, record.read_text() if record.exists() else None) == (3, "")


@pytest.mark.parametrize("old", ["return 3", "return 9", "return"],
                         ids=["probe-answers-2", "old-text-absent", "old-text-twice"])
def test_a_break_that_gets_no_answer_exits_2_and_writes_no_record(
        tmp_path, run_cli, monkeypatch, legacy_functions, old):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n\n\ndef nitz():\n    return 3\n")
    (tmp_path / ".tdd").mkdir()
    report = GOOD + f"FUNCTION: src/a.py | nitz | legacy\nMUTATION: src/a.py | {old} | return 4\n"
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": report}) + "\n")

    def no_answer_for_nitz(args, *_, **__):
        words = [str(word) for word in args]
        if "mutation-probe" not in words[0]:
            return subprocess.CompletedProcess(args, 0, "make test\n", "")
        broken = words[words.index("--") - 2]
        return subprocess.CompletedProcess(args, 1 if broken == "return 1" else 2, "", "")

    monkeypatch.setattr(subprocess, "run", with_git(no_answer_for_nitz))

    code, _, _ = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, False)


@pytest.mark.parametrize("status, path", [
    (" M src/other.py\n", "src/other.py"),
    ("?? src/a.py.orig\n", "src/a.py.orig"),
], ids=["modified-tracked", "untracked-orig"])
def test_a_working_tree_the_leaf_left_changed_exits_2_naming_the_path_probing_and_recording_nothing(
        tmp_path, run_cli, monkeypatch, legacy_functions, status, path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("def frob():\n    return 1\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-legacy.out").write_text(json.dumps({"type": "result", "result": GOOD}) + "\n")
    probed = []

    def survives(args, *_, **__):
        if "mutation-probe" not in str(args[0]):
            return subprocess.CompletedProcess(args, 0, "make test\n", "")
        probed.append(args)
        return subprocess.CompletedProcess(args, 1, "", "")

    monkeypatch.setattr(subprocess, "run", with_git(survives, status))

    code, _, err = run_cli(legacy_functions, ["7"], cwd=tmp_path)

    assert (code, [path in line for line in err.splitlines()], probed,
            (tmp_path / ".tdd" / "issue-7-legacy").exists()) == (2, [True], [], False)
