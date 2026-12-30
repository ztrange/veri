"""In-process cases for veri/mutation_probe.py, the module mutation-probe.sh is a shim over."""
import importlib
import re
from pathlib import Path

import pytest


@pytest.fixture
def mutation_probe():
    return importlib.import_module("veri.mutation_probe")


def red_under_mutation(fake_processes, target, seen=None):
    """Every command exits 0 while <target> holds its original bytes and 1 once it is mutated; <seen> gets the text it held."""
    original = target.read_bytes()

    def exit_code(line, **kwargs):
        if seen is not None:
            seen.append(target.read_text())
        return (0 if target.read_bytes() == original else 1, "", "")

    return fake_processes.answers({}, default=exit_code)


def test_main_with_no_argument_prints_the_usage_line_and_exits_2(run_cli, mutation_probe):
    code, out, err = run_cli(mutation_probe, [])
    assert code == 2
    assert out == ""
    assert "mutation-probe.sh <file> <old> <new> -- <command…>" in err


@pytest.mark.parametrize(
    "args",
    [[], ["alpha"], ["alpha", "beta"], ["alpha", "beta", "true"], ["alpha", "beta", "--"]],
    ids=["no args", "two args", "three args", "four args without --", "-- with no command"],
)
def test_main_refuses_a_malformed_call_with_the_usage_line_and_exit_2_leaving_the_file_alone(
    run_cli, mutation_probe, monkeypatch, tmp_path, args
):
    target = tmp_path / "target.txt"
    target.write_text("alpha\n")
    writes = []
    monkeypatch.setattr(mutation_probe.Path, "write_bytes", lambda self, data: writes.append(self))
    argv = [str(target)] + args if args else []
    code, out, err = run_cli(mutation_probe, argv)
    assert code == 2
    assert out == ""
    assert "usage: mutation-probe.sh <file> <old> <new> -- <command…>" in err
    assert writes == []
    assert target.read_text() == "alpha\n"


def test_main_exits_2_without_running_the_command_when_the_edit_leaves_the_file_unchanged(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    target = tmp_path / "target.txt"
    target.write_text("alpha\n")
    fake = fake_processes.answers({})
    code, out, err = run_cli(mutation_probe, [str(target), "absent", "new", "--", "true"])
    assert code == 2
    assert fake.calls == []
    assert target.read_text() == "alpha\n"
    assert "not mutated" in err


def test_main_exits_1_naming_the_green_suite_when_the_command_still_passes_under_the_mutation(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    target = tmp_path / "target.txt"
    target.write_text("alpha\nunwatched\n")
    fake_processes.answers({}, default=(0, "", ""))
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "beta", "--", "true"])
    assert code == 1
    assert "stayed green under the mutation" in err
    restored = "alpha\nunwatched\n"
    assert target.read_text() == restored


def test_main_leaves_the_file_byte_identical_and_no_copy_beside_it_when_the_suite_goes_red(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    target = tmp_path / "target.txt"
    target.write_bytes(b"alpha\r\nbeta\n")
    red_under_mutation(fake_processes, target)
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "gamma", "--", "false"])
    assert code == 0
    assert target.read_bytes() == b"alpha\r\nbeta\n"
    assert [p.name for p in tmp_path.iterdir()] == ["target.txt"]


def test_4741_main_writes_no_mutation_record_when_it_exits_0_even_with_the_record_variable_set(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target.txt"
    target.write_text("alpha\n")
    (tmp_path / ".tdd").mkdir()
    record = tmp_path / ".tdd" / "issue-4741-mutations.md"
    red_under_mutation(fake_processes, target)
    code, out, err = run_cli(
        mutation_probe,
        [str(target), "alpha", "beta", "--", "check"],
        env={"VERI_MUTATION_RECORD": str(record)},
    )
    assert (code, record.exists()) == (0, False), err


@pytest.mark.parametrize(
    "args",
    [
        ["--before", "abc1234", "--keep", "t.py", "--"],
        ["--before", "abc1234", "--nokeep", "t.py", "--", "true"],
        ["--before", "abc1234", "--keep", "t.py", "x", "true"],
    ],
    ids=["fewer than 6 arguments", "argv[2] not --keep", "argv[4] not --"],
)
def test_main_before_refuses_a_malformed_call_with_the_usage_line_and_exit_2_without_running_the_command_2900(
    run_cli, fake_processes, mutation_probe, monkeypatch, args
):
    fake = fake_processes.answers({})
    code, out, err = run_cli(mutation_probe, args)
    assert code == 2
    assert out == ""
    assert "usage: mutation-probe.sh --before <sha> --keep <test-path> -- <command…>" in err
    assert fake.calls == []


@pytest.mark.parametrize("env", [{}, {"VERI_MUTATION_ADDRESS_DOMAIN": ""}], ids=["unset", "empty"])
def test_main_accepts_an_outside_address_when_the_address_domain_is_unset_or_empty_3330(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, env
):
    target = tmp_path / "target.txt"
    target.write_text("alpha\n")
    calls = []
    red_under_mutation(fake_processes, target, seen=calls)
    code, out, err = run_cli(
        mutation_probe,
        [str(target), "alpha", "x@outside.invalid", "--", "false"],
        env=env,
    )
    assert code == 0
    assert calls[-1] == "x@outside.invalid\n"
    assert target.read_text() == "alpha\n"


@pytest.mark.parametrize("new", ["x@corp.invalid", "plain"], ids=["on-domain", "no-address"])
def test_main_accepts_an_on_domain_or_addressless_new_when_the_address_domain_is_set_3330(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, new
):
    target = tmp_path / "target.txt"
    target.write_text("alpha\n")
    calls = []
    red_under_mutation(fake_processes, target, seen=calls)
    code, out, err = run_cli(
        mutation_probe,
        [str(target), "alpha", new, "--", "false"],
        env={"VERI_MUTATION_ADDRESS_DOMAIN": "corp.invalid"},
    )
    assert code == 0
    assert calls[-1] == new + "\n"
    assert target.read_text() == "alpha\n"


def test_main_refuses_a_new_with_an_outside_address_when_the_address_domain_is_set_3330(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    target = tmp_path / "target.txt"
    target.write_text("alpha\n")
    record = tmp_path / "mutations.md"
    record.write_text("before\n")
    fake = fake_processes.answers({}, default=(1, "", ""))
    code, out, err = run_cli(
        mutation_probe,
        [str(target), "alpha", "x@outside.invalid", "--", "false"],
        env={"VERI_MUTATION_RECORD": str(record), "VERI_MUTATION_ADDRESS_DOMAIN": "corp.invalid"},
    )
    assert code == 2
    assert fake.calls == []
    assert target.read_bytes() == b"alpha\n"
    assert record.read_bytes() == b"before\n"
    assert "x@outside.invalid" in err
    assert "corp.invalid" in err


def test_main_refuses_an_old_with_an_outside_address_when_the_address_domain_is_set_3330(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    target = tmp_path / "target.txt"
    target.write_text("mail x@outside.invalid now\n")
    record = tmp_path / "mutations.md"
    record.write_text("before\n")
    fake = fake_processes.answers({}, default=(1, "", ""))
    code, out, err = run_cli(
        mutation_probe,
        [str(target), "x@outside.invalid", "beta", "--", "false"],
        env={"VERI_MUTATION_RECORD": str(record), "VERI_MUTATION_ADDRESS_DOMAIN": "corp.invalid"},
    )
    assert code == 2
    assert fake.calls == []
    assert target.read_bytes() == b"mail x@outside.invalid now\n"
    assert record.read_bytes() == b"before\n"
    assert "x@outside.invalid" in err
    assert "corp.invalid" in err


def test_main_before_behaves_the_same_with_the_address_domain_set_and_unset_on_an_outside_address_3330(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    """Criterion 5: with VERI_MUTATION_ADDRESS_DOMAIN=corp.invalid the --before form behaves as with the key unset."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "f.txt").write_text("new\n")

    fake_processes.answers({
        "git rev-parse HEAD": (0, "cafe123\n", ""),
        "git rev-parse": (0, b"", ""),
        "git diff": (0, b"f.txt\0", ""),
        "git ls-files": (0, b"", ""),
        "git show": (0, b"old\n", ""),
        "echo x@outside.invalid": lambda line, **kwargs: (0 if (tmp_path / "f.txt").read_bytes() == b"new\n" else 1, "", ""),
    }, default=(1, "", ""))
    args = ["--before", "abc1234", "--keep", "t.py", "--", "echo", "x@outside.invalid"]
    outcomes = []
    for env in ({}, {"VERI_MUTATION_ADDRESS_DOMAIN": "corp.invalid"}):
        code, out, err = run_cli(mutation_probe, args, env=env)
        outcomes.append((code, out, err, (tmp_path / "f.txt").read_bytes()))
    assert outcomes[0][0] == 0
    assert outcomes[0] == outcomes[1]


def test_4942_main_refuses_an_old_that_occurs_more_than_once_naming_the_count_without_running_the_command(
    run_cli, fake_processes, mutation_probe, tmp_path
):
    original = b"def alpha():\n    return 1\n\nalpha()\nalpha()\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    fake = red_under_mutation(fake_processes, target)
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "alpha_x", "--", "check"])
    assert code == 2
    assert fake.calls == []
    assert target.read_bytes() == original
    assert re.search(r"\b3\b.*occurr|occurr.*\b3\b", err.replace(str(target), ""))


@pytest.mark.parametrize("load_error", ["SyntaxError", "ImportError", "ModuleNotFoundError"])
def test_4942_main_exits_2_naming_the_load_failure_when_the_mutated_run_fails_to_load_relaying_its_output(
    run_cli, fake_processes, mutation_probe, tmp_path, load_error
):
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)

    def exit_code(line, **kwargs):
        if target.read_bytes() == original:
            return (0, "", "")
        return (
            1,
            f"ERROR collecting target_test.py\nE   {load_error}: cannot load target\n",
            "collected 0 items / 1 error\n!!!! Interrupted: 1 error during collection !!!!\n",
        )

    fake_processes.answers({}, default=exit_code)
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "alpha_x", "--", "check"])
    assert code == 2
    assert f"E   {load_error}: cannot load target\n" in out
    assert "collected 0 items / 1 error\n" in err
    assert load_error in err.replace(f"E   {load_error}: cannot load target\n", "")
    assert target.read_bytes() == original


def test_4942_main_exits_2_naming_a_load_failure_carried_on_the_mutated_runs_stderr_alone_relaying_that_stderr(
    run_cli, fake_processes, mutation_probe, tmp_path
):
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    relayed = "E   ModuleNotFoundError: No module named 'target'\n"

    def exit_code(line, **kwargs):
        if target.read_bytes() == original:
            return (0, "", "")
        return (
            1,
            "collected 0 items / 1 error\nERROR collecting target_test.py\n",
            relayed + "!!!! Interrupted: 1 error during collection !!!!\n",
        )

    fake_processes.answers({}, default=exit_code)
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "alpha_x", "--", "check"])
    assert code == 2
    assert "collected 0 items / 1 error\n" in out
    assert relayed in err
    assert "ModuleNotFoundError" in err.replace(relayed, "")
    assert target.read_bytes() == original


@pytest.mark.parametrize(
    "returncode, stdout",
    [
        (4, "ERROR: file or directory not found: target_test.py\n"),
        (2, "!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!\n"),
        (2, "!!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!\n"),
    ],
)
def test_4942_main_exits_2_when_the_mutated_run_exits_4_or_reports_a_collection_error(
    run_cli, fake_processes, mutation_probe, tmp_path, returncode, stdout
):
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)

    def exit_code(line, **kwargs):
        if target.read_bytes() == original:
            return (0, "", "")
        return (returncode, stdout, "")

    fake_processes.answers({}, default=exit_code)
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "alpha_x", "--", "check"])
    assert code == 2
    assert stdout in out
    assert target.read_bytes() == original


@pytest.mark.parametrize("returncode", [1, 2])
def test_4942_main_exits_0_when_the_mutated_run_fails_an_assertion_with_no_load_failure_marker(
    run_cli, fake_processes, mutation_probe, tmp_path, returncode
):
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    failure = "E       assert 2 == 1\nFAILED target_test.py::test_alpha - assert 2 == 1\n=== 1 failed in 0.01s ===\n"

    def exit_code(line, **kwargs):
        if target.read_bytes() == original:
            return (0, "", "")
        return (returncode, failure, "make: *** [test] Error 1\n")

    fake_processes.answers({}, default=exit_code)
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert code == 0
    assert failure in out
    assert target.read_bytes() == original


def test_5799_main_exits_0_when_the_failing_case_traceback_quotes_except_syntaxerror_in_a_collected_suite(
    run_cli, fake_processes, mutation_probe, tmp_path
):
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    failure = (
        "    def test_alpha():\n"
        "        try:\n"
        "            parse()\n"
        ">       except SyntaxError as error:\n"
        "E       assert 2 == 1\n"
        "FAILED target_test.py::test_alpha - assert 2 == 1\n"
        "=== 1 failed, 26 passed in 0.31s ===\n"
    )

    def exit_code(line, **kwargs):
        if target.read_bytes() == original:
            return (0, "", "")
        return (1, failure, "")

    fake_processes.answers({}, default=exit_code)
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert code == 0
    assert failure in out
    assert target.read_bytes() == original


@pytest.mark.parametrize("name", ["ImportError", "ModuleNotFoundError"])
def test_5799_main_exits_0_when_the_failing_case_output_quotes_an_import_error_name_in_a_collected_suite(
    run_cli, fake_processes, mutation_probe, tmp_path, name
):
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    failure = (
        "    def test_alpha():\n"
        "        try:\n"
        "            load()\n"
        f">       except {name} as error:\n"
        "E       assert 2 == 1\n"
        "FAILED target_test.py::test_alpha - assert 2 == 1\n"
        "=== 1 failed, 26 passed in 0.31s ===\n"
    )

    def exit_code(line, **kwargs):
        if target.read_bytes() == original:
            return (0, "", "")
        return (1, failure, "")

    fake_processes.answers({}, default=exit_code)
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert code == 0
    assert failure in out
    assert target.read_bytes() == original


def test_4942_main_refuses_an_old_that_occurs_exactly_twice_without_running_the_command(
    run_cli, fake_processes, mutation_probe, tmp_path
):
    original = b"def alpha():\n    return 1\n\nalpha()\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    fake = red_under_mutation(fake_processes, target)
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "alpha_x", "--", "check"])
    assert code == 2
    assert fake.calls == []
    assert target.read_bytes() == original
    assert re.search(r"\b2\b.*occurr|occurr.*\b2\b", err.replace(str(target), ""))


def test_5039_main_skips_the_control_run_when_the_green_record_holds_the_command_green_on_the_unmutated_tree(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    import green_record
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40 if target.read_bytes() == original else "b" * 40)
    green_record.write(str(tmp_path), green_record.RunKey("changed", ["check"], green_record.lock(str(tmp_path))), "a" * 40, "1 passed\n")
    held = []

    def exit_code(line, **kwargs):
        held.append(target.read_bytes())
        return (0 if target.read_bytes() == original else 1, "", "")

    fake_processes.answers({"check": exit_code})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert (code, held) == (0, [b"def alpha():\n    return 2\n"]), err
    assert target.read_bytes() == original


@pytest.mark.parametrize(
    "record",
    [("c" * 40, ["check"], None), ("a" * 40, ["other"], None), ("a" * 40, ["check"], "0" * 64), "garbage", None],
    ids=["another tree", "another command", "another venv lock", "an unreadable record", "no record"],
)
def test_5039_main_makes_its_control_run_first_when_no_green_record_matches_the_unmutated_tree_command_and_lock(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, record
):
    import green_record
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40 if target.read_bytes() == original else "b" * 40)
    if record == "garbage":
        Path(green_record.path(str(tmp_path))).parent.mkdir(parents=True)
        Path(green_record.path(str(tmp_path))).write_text('{"tree": "' + "a" * 40 + '", "records": {"[": {"exit": 0}}}')
    elif record is not None:
        sha, command, digest = record
        green_record.write(str(tmp_path), green_record.RunKey("changed", command, digest), sha, "1 passed\n")
    held = []

    def exit_code(line, **kwargs):
        held.append(target.read_bytes())
        return (0 if target.read_bytes() == original else 1, "", "")

    fake_processes.answers({"check": exit_code})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert (code, held) == (0, [original, b"def alpha():\n    return 2\n"]), err
    assert target.read_bytes() == original


@pytest.mark.parametrize("record", [None, ("c" * 40, ["check"], None)], ids=["no record", "a record for another tree"])
def test_5039_main_exits_2_naming_the_unmutated_file_and_makes_no_mutated_run_when_the_control_run_fails(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, record
):
    import green_record
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40 if target.read_bytes() == original else "b" * 40)
    if record is not None:
        sha, command, digest = record
        green_record.write(str(tmp_path), green_record.RunKey("changed", command, digest), sha, "1 passed\n")
    held = []

    def exit_code(line, **kwargs):
        held.append(target.read_bytes())
        return (1, "", "")

    fake_processes.answers({"check": exit_code})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert (code, held) == (2, [original])
    assert "mutation-probe.sh: command fails on the unmutated file" in err
    assert target.read_bytes() == original


@pytest.mark.parametrize("recorded_lock, held", [("lock", [b"def alpha():\n    return 2\n"]), (None, None)],
                         ids=["the lock file's digest", "no lock"])
def test_5039_main_reads_the_green_record_under_the_main_checkouts_venv_lock_digest(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, recorded_lock, held
):
    import hashlib

    import green_record
    (tmp_path / ".git").mkdir()
    (tmp_path / "requirements-dev.txt").write_text("pytest==8.0.0 --hash=sha256:00\n")
    digest = hashlib.sha256((tmp_path / "requirements-dev.txt").read_bytes()).hexdigest()
    monkeypatch.chdir(tmp_path)
    original = b"def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_bytes(original)
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40 if target.read_bytes() == original else "b" * 40)
    green_record.write(str(tmp_path), green_record.RunKey("changed", ["check"], digest if recorded_lock else None), "a" * 40, "1 passed\n")
    seen = []

    def exit_code(line, **kwargs):
        seen.append(target.read_bytes())
        return (0 if target.read_bytes() == original else 1, "", "")

    fake_processes.answers({"check": exit_code})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", "check"])
    assert (code, seen) == (0, held or [original, b"def alpha():\n    return 2\n"]), err


def test_5157_with_the_probe_timeout_unset_a_run_that_never_returns_is_refused_naming_a_bound_of_600_seconds(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    from process_fakes import HANGS
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target.py"
    target.write_text("alpha\n")
    fake = fake_processes.answers({"check": HANGS})
    monkeypatch.setattr(mutation_probe.os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "beta", "--", "check"])
    assert (code, err) == (2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 600 seconds\n")
    assert target.read_text() == "alpha\n"


@pytest.mark.parametrize("bound", ["0", "abc", "1.5"])
def test_5157_a_probe_timeout_that_is_not_a_whole_number_of_at_least_1_is_refused_naming_it_before_any_run(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, bound
):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target.py"
    target.write_text("alpha\n")
    fake = fake_processes.answers({"check": (0, "", "")})
    code, out, err = run_cli(
        mutation_probe, [str(target), "alpha", "beta", "--", "check"], env={"VERI_MUTATION_PROBE_TIMEOUT": bound}
    )
    assert (code, "VERI_MUTATION_PROBE_TIMEOUT" in err, fake.calls) == (2, True, []), err
    assert target.read_text() == "alpha\n"


def test_5185_probe_mutated_run_drops_the_tree_audits(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path):
    import green_record
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target.py"
    target.write_text("def alpha():\n    return 1\n")
    tests = "skills/tdd/scripts/tests/py"
    paths = [
        f"{tests}/test_ruff_tree_audit_process.py",
        f"{tests}/unit/test_session_cost.py",
        f"{tests}/unit/test_index_names_match_use.py",
        f"{tests}/test_session_cost_process.py",
        f"{tests}/unit/test_local_stub_scripts.py",
    ]
    command = ["make", "test", "TESTS=" + " ".join(paths)]
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40)
    green_record.write(str(tmp_path), green_record.RunKey("changed", command, green_record.lock(str(tmp_path))), "a" * 40, "1 passed\n")
    fake = fake_processes.answers({"make": (1, "", "")})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", *command])
    kept = f"{tests}/unit/test_session_cost.py {tests}/test_session_cost_process.py"
    assert (code, fake.argvs) == (0, [["make", "test", "TESTS=" + kept]]), err


def test_5185_probe_mutated_run_keeps_a_command_naming_only_tree_audits_unchanged(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    import green_record
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "target.py"
    target.write_text("def alpha():\n    return 1\n")
    tests = "skills/tdd/scripts/tests/py"
    paths = [
        f"{tests}/test_ruff_tree_audit_process.py",
        f"{tests}/unit/test_index_names_match_use.py",
        f"{tests}/unit/test_local_stub_scripts.py",
    ]
    command = ["make", "test", "TESTS=" + " ".join(paths)]
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40)
    green_record.write(str(tmp_path), green_record.RunKey("changed", command, green_record.lock(str(tmp_path))), "a" * 40, "1 passed\n")
    fake = fake_processes.answers({"make": (1, "", "")})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", *command])
    assert (code, fake.argvs) == (0, [command]), err


def test_5185_probe_control_run_drops_the_tree_audits_when_no_green_record_holds_the_command(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    import green_record
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    original = "def alpha():\n    return 1\n"
    target = tmp_path / "target.py"
    target.write_text(original)
    tests = "skills/tdd/scripts/tests/py"
    paths = [
        f"{tests}/test_ruff_tree_audit_process.py",
        f"{tests}/unit/test_session_cost.py",
        f"{tests}/unit/test_index_names_match_use.py",
        f"{tests}/test_session_cost_process.py",
        f"{tests}/unit/test_local_stub_scripts.py",
    ]
    command = ["make", "test", "TESTS=" + " ".join(paths)]
    monkeypatch.setattr(green_record, "tree", lambda top: "a" * 40)
    fake = fake_processes.answers({"make": lambda line, **kwargs: (0 if target.read_text() == original else 1, "", "")})
    code, out, err = run_cli(mutation_probe, [str(target), "return 1", "return 2", "--", *command])
    audit_free = ["make", "test", f"TESTS={tests}/unit/test_session_cost.py {tests}/test_session_cost_process.py"]
    assert (code, fake.argvs) == (0, [audit_free, audit_free]), err


def refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path):
    from process_fakes import HANGS
    target = tmp_path / "target.py"
    target.write_text("alpha\n")
    fake = fake_processes.answers({"check": HANGS})
    monkeypatch.setattr(mutation_probe.os, "killpg", lambda pgid, signum: fake.popens[-1].send_signal(signum))
    code, out, err = run_cli(mutation_probe, [str(target), "alpha", "beta", "--", "check"])
    return code, err


def test_5352_with_the_probe_timeout_unset_the_bound_is_twice_the_latest_unreused_green_changed_run_above_600_seconds(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"changed","suites":"a","seconds":900,"status":0}\n'
        '{"event":"test-run","tier":"changed","suites":"a","seconds":400,"status":0}\n'
        '{"event":"test-run","tier":"changed","suites":"a","seconds":0,"status":0,"reused":1}\n'
        '{"event":"test-run","tier":"fast","suites":"","seconds":2000,"status":0}\n'
        '{"event":"test-run","tier":"changed","suites":"a","seconds":5000,"status":1}\n'
    )
    assert refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path) == (
        2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 800 seconds\n"
    )


def test_5352_an_explicit_probe_timeout_bounds_each_run_even_below_twice_the_latest_green_changed_run(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    monkeypatch.setenv("VERI_MUTATION_PROBE_TIMEOUT", "100")
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"changed","suites":"a","seconds":900,"status":0}\n'
    )
    assert refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path) == (
        2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 100 seconds\n"
    )


def test_5352_with_the_probe_timeout_unset_the_bound_is_600_seconds_when_twice_the_latest_green_changed_run_is_below_it(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"changed","suites":"a","seconds":250,"status":0}\n'
    )
    assert refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path) == (
        2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 600 seconds\n"
    )


def test_6598_with_the_probe_timeout_unset_a_green_all_run_in_the_journal_leaves_the_bound_at_600_seconds(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"all","suites":"","seconds":1500,"status":0}\n'
    )
    assert refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path) == (
        2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 600 seconds\n"
    )


@pytest.mark.parametrize("journal", [
    '{"event":"test-run","tier":"changed","suites":"a","seconds":5000,"status":1}\n'
    '{"event":"test-run","tier":"changed","suites":"a","seconds":0,"status":0,"reused":1}\n'
    '{"event":"verdict","tier":"changed","seconds":900,"status":0}\n',
    'not json at all\n',
], ids=["no-matching-green-changed-run", "only-an-unreadable-line"])
def test_5352_with_the_probe_timeout_unset_the_bound_is_600_seconds_when_the_journal_holds_no_readable_green_changed_run(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path, journal
):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(journal)
    assert refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path) == (
        2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 600 seconds\n"
    )


def test_5352_an_unreadable_journal_line_is_skipped_and_the_green_changed_run_around_it_still_scales_the_bound(
    run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path
):
    monkeypatch.delenv("VERI_MUTATION_PROBE_TIMEOUT", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"event":"test-run","tier":"changed","suites":"a","seconds":450,"status":0}\n'
        '{"event":"test-run","tier":"chan\n'
    )
    assert refused_bound(run_cli, fake_processes, mutation_probe, monkeypatch, tmp_path) == (
        2, "mutation-probe.sh: the control run outlived VERI_MUTATION_PROBE_TIMEOUT, 900 seconds\n"
    )
