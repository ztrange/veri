"""Cases for veri/verify.py that start a real process: verify.sh green on a replaces-case step."""
import importlib

import pytest

from verify_process_support import (
    answering_leaf,
    based,
    no_ambient_leaf_args,  # noqa: F401
    write_inputs,
)


def test_verify_sh_green_exits_2_when_the_named_cases_check_cannot_read_the_suite_after_a_pass_1507(
        run_cli, tmp_path, monkeypatch, fake_processes):
    write_inputs(tmp_path)
    answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: the named cases are gone.")
    verify = importlib.import_module("veri.verify")
    monkeypatch.setattr(verify.replaces_case_survivors, "survivors", lambda step: (2, "", ""))

    code, out, _ = run_cli(
        verify, [*based(tmp_path), "--step", "the replacement takes over: replaces 'stale first' in tests/demo.py"
                 " ⟦replaces-case⟧ ⟦criterion 1⟧", "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
        env={"HOME": str(tmp_path)},
        cwd=tmp_path)

    assert code == 2


def test_verify_sh_green_returns_the_leafs_pass_unchanged_on_a_step_without_replaces_case_even_when_its_text_names_a_surviving_case_1507(
        run_cli, tmp_path, monkeypatch, fake_processes):
    write_inputs(tmp_path)
    (tmp_path / "tests" / "demo.py").write_text('verdict "stale first" 0\n')
    answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: fine.")
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(tmp_path), "--step", "the replacement takes over: replaces 'stale first' in tests/demo.py"
                 " ⟦criterion 2⟧", "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
        env={"HOME": str(tmp_path)},
        cwd=tmp_path)

    assert (code, out) == (0, "fine.\n")


def test_verify_sh_green_returns_the_leafs_pass_with_exit_0_on_a_replaces_case_step_whose_every_named_case_is_gone_1507(
        run_cli, tmp_path, monkeypatch, fake_processes):
    write_inputs(tmp_path)
    (tmp_path / "tests" / "demo.py").write_text('verdict "kept case" 0\n')
    answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: the named cases are gone.")
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(tmp_path), "--step", "the replacement takes over: replaces 'stale first', 'stale second' in tests/demo.py"
                 " ⟦replaces-case⟧ ⟦criterion 2⟧", "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
        env={"HOME": str(tmp_path)},
        cwd=tmp_path)

    assert (code, out) == (0, "the named cases are gone.\n")


def test_verify_sh_green_returns_the_leafs_pass_with_exit_0_on_a_step_naming_the_replaces_case_mark_without_a_replaces_clause_1603(
        run_cli, tmp_path, monkeypatch, fake_processes):
    write_inputs(tmp_path)
    answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: fine.")
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(tmp_path), "--step", "the Red prompt describes the \u27e6replaces-case\u27e7 mark \u27e6criterion 1\u27e7",
                 "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
        env={"HOME": str(tmp_path)},
        cwd=tmp_path)

    assert (code, out) == (0, "fine.\n")


def test_verify_sh_green_returns_the_leafs_pass_with_exit_0_on_a_replaces_case_step_with_a_quoted_case_but_no_suite_path_1603(
        run_cli, tmp_path, monkeypatch, fake_processes):
    write_inputs(tmp_path)
    answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: fine.")
    verify = importlib.import_module("veri.verify")

    code, out, _ = run_cli(
        verify, [*based(tmp_path), "--step", "the Red prompt says replaces 'stale first' \u27e6replaces-case\u27e7 \u27e6criterion 4\u27e7",
                 "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
        env={"HOME": str(tmp_path)},
        cwd=tmp_path)

    assert (code, out) == (0, "fine.\n")


@pytest.mark.parametrize("suite, check", [
    ('verdict "kept case" 0\n', None),
    ('verdict "stale first" 0\n', None),
    ('verdict "kept case" 0\n', 2),
], ids=["every-named-case-gone", "a-named-case-survives", "the-check-cannot-answer"])
def test_verify_sh_green_returns_the_leafs_reject_with_exit_1_and_its_own_reason_on_a_replaces_case_step_whatever_the_named_cases_check_would_say_1507(
        suite, check, run_cli, tmp_path, monkeypatch, fake_processes):
    write_inputs(tmp_path)
    (tmp_path / "tests" / "demo.py").write_text(suite)
    answering_leaf(monkeypatch, fake_processes, "VERDICT: REJECT\nREASON: the replacement asserts nothing.")
    verify = importlib.import_module("veri.verify")
    if check is not None:
        monkeypatch.setattr(verify.replaces_case_survivors, "survivors", lambda step: (check, "", ""))

    code, out, _ = run_cli(
        verify, [*based(tmp_path), "--step", "the replacement takes over: replaces 'stale first' in tests/demo.py"
                 " ⟦replaces-case⟧ ⟦criterion 1⟧", "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"],
        env={"HOME": str(tmp_path)},
        cwd=tmp_path)

    assert (code, out) == (1, "the replacement asserts nothing.\n")
