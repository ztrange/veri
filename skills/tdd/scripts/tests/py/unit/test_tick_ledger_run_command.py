"""tick_ledger.main running a case's command: its environment, and exit 2 naming the command when it gives no answer."""
import importlib
import os

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


def test_main_runs_the_case_command_without_tests_makeflags_or_makelevel_in_its_environment_3617(
        tmp_path, tick_ledger, monkeypatch, fake_processes):
    flag, reason_text = "--already-holds", "REASON: it already holds\n"
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] Pin the thing ⟦criterion 1⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text(reason_text)
    seen = tmp_path / "case-env.txt"
    for name in ("TESTS", "MAKEFLAGS", "MAKELEVEL"):
        monkeypatch.setenv(name, "leaked")

    def run_case(line, **kwargs):
        env = kwargs.get("env")
        env = os.environ if env is None else env
        seen.write_text("".join(f"{k}\n" for k in env))
        return (0, "1 passed\n", "")

    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"detect-test-command.sh": (0, "stub-case-command\n", ""), "git": (0, "", ""), "": run_case})

    code = tick_ledger.main([flag, str(reason), "--case", "tests/py/test_x.py::test_holds", str(ledger), "Pin the thing"])

    leaked = sorted({"TESTS", "MAKEFLAGS", "MAKELEVEL"} & set(seen.read_text().split()))
    assert (code, leaked) == (0, [])


def test_main_runs_the_fallback_make_without_makeflags_or_makelevel_in_its_environment_keeping_its_argv_3617(
        tmp_path, tick_ledger, monkeypatch, fake_processes):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] Pin the thing ⟦criterion 1⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: it already holds\n")
    ran = {}
    for name in ("TESTS", "MAKEFLAGS", "MAKELEVEL"):
        monkeypatch.setenv(name, "leaked")

    def run_case(line, **kwargs):
        env = kwargs.get("env")
        env = os.environ if env is None else env
        ran["argv"] = list(fake.argvs[-1])
        ran["env"] = sorted({"MAKEFLAGS", "MAKELEVEL"} & set(env))
        return (0, "1 passed\n", "")

    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"detect-test-command.sh": (0, "", ""), "git": (0, "", ""), "": run_case})

    code = tick_ledger.main(["--already-holds", str(reason), "--case", "tests/py/test_x.py::test_holds", str(ledger), "Pin the thing"])

    assert (code, ran["argv"], ran["env"]) == (0, ["make", "test", "TESTS=tests/py/test_x.py::test_holds"], [])


def test_main_on_a_case_whose_test_file_is_missing_exits_2_with_nothing_on_stdout_and_names_the_command_that_was_run_on_stderr_3617(
        tmp_path, capsys, tick_ledger, fake_processes):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] Pin the thing ⟦criterion 1⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: it already holds\n")
    case = str(tmp_path / "gone" / "test_missing.py")
    fake_processes.answers({"detect-test-command.sh": (0, "stub-case-command --flag\n", ""),
                            "": (4, "", "ERROR: file or directory not found\n")})

    code = tick_ledger.main(["--already-holds", str(reason), "--case", case, str(ledger), "Pin the thing"])

    out, err = capsys.readouterr()
    assert (code, out, f"case {case} never run" in err, "stub-case-command --flag" in err) == (2, "", True, True)


def test_main_on_a_case_whose_test_file_exists_but_ran_no_tests_exits_2_with_nothing_on_stdout_and_names_the_command_that_was_run_on_stderr_3617(
        tmp_path, capsys, tick_ledger, fake_processes):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] Pin the thing ⟦criterion 1⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: it already holds\n")
    case_file = tmp_path / "test_empty.py"
    case_file.write_text("")
    case = str(case_file)
    fake_processes.answers({"detect-test-command.sh": (0, "stub-case-command --flag\n", ""),
                            "": (5, "collected 0 items\n\nno tests ran in 0.01s\n", "")})

    code = tick_ledger.main(["--already-holds", str(reason), "--case", case, str(ledger), "Pin the thing"])

    out, err = capsys.readouterr()
    assert (code, out, f"case {case} never run" in err, "stub-case-command --flag" in err) == (2, "", True, True)


def test_main_on_a_fallback_make_that_exits_2_exits_2_with_nothing_on_stdout_and_names_make_test_tests_with_the_case_on_stderr_3617(
        tmp_path, capsys, tick_ledger, fake_processes):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    ledger = tdd / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] Pin the thing ⟦criterion 1⟧\n")
    reason = tmp_path / "reason.txt"
    reason.write_text("REASON: it already holds\n")
    case = "tests/py/test_x.py::test_gone"
    fake_processes.answers({"detect-test-command.sh": (0, "", ""), "": (2, "", "")})

    code = tick_ledger.main(["--already-holds", str(reason), "--case", case, str(ledger), "Pin the thing"])

    out, err = capsys.readouterr()
    assert (code, out, f"case {case} never run" in err, f"make test TESTS={case}" in err) == (2, "", True, True)
