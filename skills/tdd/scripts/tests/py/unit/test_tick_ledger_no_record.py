"""tick_ledger.main ticks a step with no mutation record and no pin recheck receipt."""
import importlib
import sys

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


@pytest.mark.parametrize("control", ["prove the go-red with mutation-probe.sh --before 84603a1e8",
                                     "the go-red control is scripts/smoke-core.mjs at ab20a4945"])
def test_main_ticks_a_step_naming_a_go_red_control_with_no_mutation_record_present_4741(tmp_path, tick_ledger,
                                                                                         control):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [ ] A refused start leaves no temp directory behind: {control} "
                      "⟦added⟧ ⟦criterion 3⟧\n")

    code = tick_ledger.main([str(ledger), "A refused start"])

    assert (code, (tmp_path / "issue-7-mutations.md").exists(), "- [x] A refused start" in ledger.read_text()) == (
        0, False, True)


def test_main_ticks_a_step_mentioning_go_red_control_bare_with_neither_wording_and_no_mutation_record_exiting_0_2952(
        tmp_path, tick_ledger):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] A refused start leaves no temp directory behind: the go-red control "
                      "needs no record here ⟦added⟧ ⟦criterion 3⟧\n")

    code = tick_ledger.main([str(ledger), "A refused start"])

    assert (code, "- [x] A refused start" in ledger.read_text()) == (0, True)


def test_main_ticks_a_already_satisfied_step_with_no_mutation_record_exiting_0_2952(tmp_path, tick_ledger):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] the PR body lists the cogs ⟦added⟧ ⟦already-satisfied⟧ ⟦criterion 4⟧\n")

    code = tick_ledger.main([str(ledger), "the PR body lists the cogs"])

    assert (code, "- [x] the PR body lists the cogs" in ledger.read_text()) == (0, True)


def test_main_ticks_a_human_owed_step_with_no_mutation_record_exiting_0_2952(tmp_path, tick_ledger):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] the PR body lists the cogs ⟦added⟧ ⟦human-owed⟧ ⟦criterion 4⟧\n")

    code = tick_ledger.main([str(ledger), "the PR body lists the cogs"])

    assert (code, "- [x] the PR body lists the cogs" in ledger.read_text()) == (0, True)


def test_main_ticks_a_skill_edit_step_with_no_mutation_record_exiting_0_2952(tmp_path, tick_ledger):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] the PR body lists the cogs ⟦added⟧ ⟦skill-edit⟧ ⟦criterion 4⟧\n")

    code = tick_ledger.main([str(ledger), "the PR body lists the cogs"])

    assert (code, "- [x] the PR body lists the cogs" in ledger.read_text()) == (0, True)


def test_main_ticks_a_diff_checked_step_with_no_pin_recheck_receipt_exiting_0_and_changing_the_ledger_4741(
        tmp_path, capsysbinary, monkeypatch, tick_ledger):
    monkeypatch.setattr(sys.modules["tests_frozen"], "rerecord_earlier", lambda *args: 0)
    seed = "# Plan for #7\n\n- [ ] the PR body lists the cogs ⟦diff-checked⟧ ⟦criterion 4⟧\n"
    led = tmp_path / "issue-7.md"
    led.write_text(seed)

    code = tick_ledger.main([str(led), "the PR body lists the cogs"])

    assert (code, led.read_text()) == (0, seed.replace("- [ ]", "- [x]"))


def test_main_ticks_a_step_not_marked_diff_checked_with_no_pin_recheck_receipt_for_a_plain_refactor_pending_and_phase_tick_2972(
        tmp_path, capsysbinary, tick_ledger):
    phased = "- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧"
    runs = {
        "plain": ([], "- [ ] add lowercasing ⟦criterion 2⟧", "add lowercasing"),
        "pending": (["--refactor-pending"], "- [ ] add lowercasing ⟦criterion 2⟧", "add lowercasing"),
        "phase": (["--phase", "expand"], phased, "rename the slug helper"),
    }
    results = {}
    for name, (flags, step, matcher) in runs.items():
        directory = tmp_path / name
        directory.mkdir()
        led = directory / "issue-7.md"
        led.write_text("# Plan for #7\n\n" + step + "\n")
        code = tick_ledger.main([*flags, str(led), matcher])
        _, err = capsysbinary.readouterr()
        results[name] = (code, b"pin-recheck.sh" in err, led.read_text() != "# Plan for #7\n\n" + step + "\n")

    assert results == {name: (0, False, True) for name in runs}
