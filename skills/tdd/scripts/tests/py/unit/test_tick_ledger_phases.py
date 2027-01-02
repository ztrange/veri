"""tick_ledger.main with --phase, --phase-owed and --surround-short on a phased step."""
import importlib
import io
import sys

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


def test_main_with_phase_expand_marks_expand_done_on_the_phased_step_in_place_leaving_it_unchecked_and_every_other_line_unchanged(
        tmp_path, capsysbinary, tick_ledger):
    phased = "- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧"
    seed = ("# Plan for #42\n\n- [ ] add lowercasing\n" + phased + "\n- [ ] strip edge hyphens\n").encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    code = tick_ledger.main(["--phase", "expand", str(ledger), "rename the slug helper"])
    out, _ = capsysbinary.readouterr()

    assert (code, out, ledger.read_bytes()) == (
        0, b"", ("# Plan for #42\n\n- [ ] add lowercasing\n" + phased + " ⟂ expand done\n"
                 "- [ ] strip edge hyphens\n").encode())


def test_main_with_phase_marking_every_listed_phase_in_order_finishes_the_step_for_ledger_steps_next_unchecked_and_next_phase(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    ledger_steps = importlib.import_module("veri.ledger_steps")
    next_unchecked = importlib.import_module("veri.next_unchecked")
    phases = ("expand", "migrate", "contract-a", "contract-b")
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes((
        "# Plan for #42\n\n- [x] add lowercasing\n"
        "- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧\n"
        "- [ ] strip edge hyphens\n"
        "- [ ] split the slug module ⟦phases: expand, migrate⟧ ⟦criterion 2⟧\n").encode())

    codes = tuple(tick_ledger.main(["--phase", phase, str(ledger), "rename the slug helper"]) for phase in phases)
    capsysbinary.readouterr()
    answers = {}
    for name, module, argv in (("ledger-steps", ledger_steps, []), ("next-unchecked", next_unchecked, []),
                               ("next-phase", ledger_steps, ["next-phase"])):
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(ledger.read_bytes())))
        code = module.main(argv)
        answers[name] = (code, capsysbinary.readouterr()[0])
    states = [line.split(b"\t")[1] for line in answers["ledger-steps"][1].splitlines()]

    assert (codes, answers["ledger-steps"][0], states, answers["next-unchecked"], answers["next-phase"]) == (
        (0, 0, 0, 0), 0, [b"done", b"done", b"open", b"open"],
        (0, b"strip edge hyphens\n"), (0, b"expand\n"))


def test_main_with_phase_naming_a_phase_the_step_does_not_list_exits_2_leaving_the_ledger_byte_identical(
        tmp_path, capsysbinary, tick_ledger):
    seed = ("# Plan for #42\n\n- [ ] add lowercasing\n"
            "- [ ] split the slug module ⟦phases: expand, migrate⟧ ⟦criterion 2⟧\n"
            "- [ ] strip edge hyphens\n").encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    code = tick_ledger.main(["--phase", "contract-a", str(ledger), "split the slug module"])
    capsysbinary.readouterr()

    assert (code, ledger.read_bytes()) == (2, seed)


def test_main_with_phase_naming_a_listed_phase_before_an_earlier_unmarked_one_exits_2_leaving_the_ledger_byte_identical(
        tmp_path, capsysbinary, tick_ledger):
    seed = ("# Plan for #42\n\n- [ ] add lowercasing\n"
            "- [ ] split the slug module ⟦phases: expand, migrate⟧ ⟦criterion 2⟧\n"
            "- [ ] strip edge hyphens\n").encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    code = tick_ledger.main(["--phase", "migrate", str(ledger), "split the slug module"])
    capsysbinary.readouterr()

    assert (code, ledger.read_bytes()) == (2, seed)


def test_main_without_phase_refuses_a_phased_step_with_exit_2_naming_phase_leaving_the_ledger_byte_identical_while_a_plain_step_still_ticks_1385(
        tmp_path, capsysbinary, tick_ledger):
    seed = ("# Plan for #42\n\n"
            "- [ ] split the slug module ⟦phases: expand, migrate⟧ ⟦criterion 2⟧\n"
            "- [ ] strip edge hyphens\n").encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    phased_code = tick_ledger.main([str(ledger), "split the slug module"])
    _, phased_err = capsysbinary.readouterr()
    phased_ledger = ledger.read_bytes()
    plain_code = tick_ledger.main([str(ledger), "strip edge hyphens"])

    assert (phased_code, phased_err.count(b"\n"), b"--phase" in phased_err, phased_ledger) == (2, 1, True, seed)
    assert (plain_code, *capsysbinary.readouterr(), ledger.read_bytes()) == (
        0, b"", b"", seed.replace(b"- [ ] strip", b"- [x] strip"))


def test_main_refuses_phase_with_refactor_pending_in_either_order_with_exit_2_naming_both_flags_leaving_the_ledger_byte_identical_1385(
        tmp_path, capsysbinary, tick_ledger):
    seed = ("# Plan for #42\n\n"
            "- [ ] split the slug module ⟦phases: expand, migrate⟧ ⟦criterion 2⟧\n"
            "- [ ] strip edge hyphens\n").encode()
    ledger = tmp_path / "ledger.md"
    results = {}
    for flags in (["--refactor-pending", "--phase", "expand"], ["--phase", "expand", "--refactor-pending"]):
        ledger.write_bytes(seed)
        code = tick_ledger.main([*flags, str(ledger), "split the slug module"])
        out, err = capsysbinary.readouterr()
        results[tuple(flags)] = (code, out, err.count(b"\n"), b"--phase" in err, b"--refactor-pending" in err,
                                 ledger.read_bytes())

    assert results == {
        ("--refactor-pending", "--phase", "expand"): (2, b"", 1, True, True, seed),
        ("--phase", "expand", "--refactor-pending"): (2, b"", 1, True, True, seed),
    }


def test_main_with_phase_owed_marks_the_next_unmarked_phase_owed_leaving_the_step_unchecked_and_refuses_an_unlisted_or_later_phase_with_exit_2_leaving_the_ledger_byte_identical_1410(
        tmp_path, capsysbinary, tick_ledger):
    phased = ("- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧"
              " ⟂ expand done ⟂ migrate done")
    seed = ("# Plan for #42\n\n- [x] add lowercasing\n" + phased + "\n- [ ] strip edge hyphens\n\n"
            "## Owed steps\n\n- rename the slug helper: contract-a\n").encode()
    ledger = tmp_path / "ledger.md"
    results = {}
    for phase in ("contract-c", "contract-b", "contract-a"):
        ledger.write_bytes(seed)
        code = tick_ledger.main(["--phase-owed", phase, str(ledger), "rename the slug helper"])
        out, _ = capsysbinary.readouterr()
        results[phase] = (code, out, ledger.read_bytes())

    assert results == {
        "contract-c": (2, b"", seed),
        "contract-b": (2, b"", seed),
        "contract-a": (0, b"", seed.replace(phased.encode(), (phased + " ⟂ contract-a owed").encode())),
    }


def test_main_after_phase_owed_keeps_the_contract_owed_refusing_to_mark_it_done_or_tick_the_step_with_exit_2_and_leaves_its_owed_bullet_unchanged_1410(
        tmp_path, capsysbinary, tick_ledger):
    phased = ("- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a⟧ ⟦criterion 1⟧"
              " ⟂ expand done ⟂ migrate done")
    bullet = "- rename the slug helper: contract-a"
    seed = ("# Plan for #42\n\n" + phased + "\n- [ ] strip edge hyphens\n\n## Owed steps\n\n" + bullet + "\n").encode()
    owed = seed.replace(phased.encode(), (phased + " ⟂ contract-a owed").encode())
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    codes = [tick_ledger.main(argv) for argv in (
        ["--phase-owed", "contract-a", str(ledger), "rename the slug helper"],
        ["--phase", "contract-a", str(ledger), "rename the slug helper"],
        [str(ledger), "rename the slug helper"],
    )]
    capsysbinary.readouterr()
    text = ledger.read_bytes().decode()
    step = next(line for line in text.split("\n") if "rename the slug helper ⟦" in line)

    assert (codes, ledger.read_bytes()) == ([0, 2, 2], owed)
    assert (step.startswith("- [ ] "), step.endswith(" ⟂ contract-a owed"), " ⟂ contract-a done" in step,
            text.split("## Owed steps\n\n")[1]) == (True, True, False, bullet + "\n")


def test_main_with_phase_owed_refuses_a_phase_other_than_a_contract_with_exit_2_naming_it_and_leaving_the_ledger_byte_identical_1430(
        tmp_path, capsysbinary, tick_ledger):
    listed = "- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧"
    marks = {
        "expand": "",
        "migrate": " ⟂ expand done",
        "contract-a": " ⟂ expand done ⟂ migrate done",
        "contract-b": " ⟂ expand done ⟂ migrate done ⟂ contract-a done",
    }
    ledger = tmp_path / "ledger.md"
    seeds, results = {}, {}
    for phase, done in marks.items():
        seeds[phase] = ("# Plan for #42\n\n" + listed + done + "\n- [ ] strip edge hyphens\n").encode()
        ledger.write_bytes(seeds[phase])
        code = tick_ledger.main(["--phase-owed", phase, str(ledger), "rename the slug helper"])
        out, err = capsysbinary.readouterr()
        results[phase] = (code, out, phase.encode() in err, ledger.read_bytes())

    def owed(phase):
        line = listed + marks[phase]
        return seeds[phase].replace(line.encode(), (line + f" ⟂ {phase} owed").encode())

    assert results == {
        "expand": (2, b"", True, seeds["expand"]),
        "migrate": (2, b"", True, seeds["migrate"]),
        "contract-a": (0, b"", False, owed("contract-a")),
        "contract-b": (0, b"", False, owed("contract-b")),
    }


def test_main_with_phase_owed_marks_only_skill_md_contract_a_and_contract_b_owed_refusing_any_other_spelling_with_exit_2_leaving_the_ledger_byte_identical_1446(
        tmp_path, capsysbinary, tick_ledger):
    listed = {
        "contract-a": "- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧",
        "contract (a)": "- [ ] rename the slug helper ⟦phases: expand, migrate, contract (a), contract (b)⟧ ⟦criterion 1⟧",
    }
    cases = {
        "expand": (listed["contract-a"], ""),
        "contract-a": (listed["contract-a"], " ⟂ expand done ⟂ migrate done"),
        "contract-b": (listed["contract-a"], " ⟂ expand done ⟂ migrate done ⟂ contract-a done"),
        "contract (a)": (listed["contract (a)"], " ⟂ expand done ⟂ migrate done"),
        "contract (b)": (listed["contract (a)"], " ⟂ expand done ⟂ migrate done ⟂ contract (a) done"),
    }
    ledger = tmp_path / "ledger.md"
    seeds, results = {}, {}
    for phase, (step, done) in cases.items():
        seeds[phase] = ("# Plan for #42\n\n" + step + done + "\n- [ ] strip edge hyphens\n").encode()
        ledger.write_bytes(seeds[phase])
        code = tick_ledger.main(["--phase-owed", phase, str(ledger), "rename the slug helper"])
        out, err = capsysbinary.readouterr()
        results[phase] = (code, out, ledger.read_bytes())

    def owed(phase):
        line = "".join(cases[phase])
        return seeds[phase].replace(line.encode(), (line + f" ⟂ {phase} owed").encode())

    assert results == {
        "expand": (2, b"", seeds["expand"]),
        "contract-a": (0, b"", owed("contract-a")),
        "contract-b": (0, b"", owed("contract-b")),
        "contract (a)": (2, b"", seeds["contract (a)"]),
        "contract (b)": (2, b"", seeds["contract (b)"]),
    }


def test_main_accepts_a_ledger_written_to_skill_md_phase_line_end_to_end_next_phase_printing_contract_a_and_phase_and_phase_owed_both_marking_it_1446(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    ledger_steps = importlib.import_module("veri.ledger_steps")
    phased = "- [ ] rename the slug helper ⟦phases: expand, migrate, contract-a, contract-b⟧ ⟦criterion 1⟧"
    seed = ("# Plan for #42\n\n- [x] add lowercasing\n" + phased + "\n- [ ] strip edge hyphens\n").encode()
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(seed)

    marked = [tick_ledger.main(["--phase", phase, str(ledger), "rename the slug helper"]) for phase in ("expand", "migrate")]
    capsysbinary.readouterr()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(ledger.read_bytes())))
    next_code = ledger_steps.main(["next-phase"])
    next_out, _ = capsysbinary.readouterr()
    ready = ledger.read_bytes()
    results = {}
    for flag in ("--phase", "--phase-owed"):
        ledger.write_bytes(ready)
        code = tick_ledger.main([flag, "contract-a", str(ledger), "rename the slug helper"])
        results[flag] = (code, *capsysbinary.readouterr(), ledger.read_bytes())

    line = phased + " ⟂ expand done ⟂ migrate done"
    assert (marked, next_code, next_out, ready, results) == (
        [0, 0], 0, b"contract-a\n", seed.replace(phased.encode(), line.encode()), {
            "--phase": (0, b"", b"", ready.replace(line.encode(), (line + " ⟂ contract-a done").encode())),
            "--phase-owed": (0, b"", b"", ready.replace(line.encode(), (line + " ⟂ contract-a owed").encode())),
        })


def test_main_with_phase_seam_marks_seam_done_on_a_legacy_step_after_which_next_phase_prints_surround_4106(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    ledger_steps = importlib.import_module("veri.ledger_steps")
    step = "wrap parse() in src/parse.py:10-80 through bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(("# Plan for #4106\n\n- [ ] " + step + "\n").encode())

    code = tick_ledger.main(["--phase", "seam", str(ledger), "wrap parse() in src/parse.py:10-80"])
    capsysbinary.readouterr()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(ledger.read_bytes())))
    next_code = ledger_steps.main(["next-phase"])

    assert (code, ledger.read_text(), next_code, capsysbinary.readouterr()[0]) == (
        0, "# Plan for #4106\n\n- [ ] " + step + " ⟂ seam done\n", 0, b"surround\n")


def test_main_with_phase_surround_marks_surround_done_after_seam_done_after_which_next_phase_exits_3_4107(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    ledger_steps = importlib.import_module("veri.ledger_steps")
    step = "wrap parse() in src/parse.py:10-80 through bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(("# Plan for #4107\n\n- [ ] " + step + "\n").encode())

    code = tick_ledger.main(["--phase", "surround", str(ledger), "wrap parse() in src/parse.py:10-80"])
    capsysbinary.readouterr()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(ledger.read_bytes())))
    next_code = ledger_steps.main(["next-phase"])

    assert (code, ledger.read_text(), next_code, capsysbinary.readouterr()[0]) == (
        0, "# Plan for #4107\n\n- [ ] " + step + " ⟂ surround done\n", 3, b"")


def test_main_with_surround_short_records_the_one_free_relaunch_on_the_step_and_a_resumed_run_that_spent_it_gets_exit_1_4108(
        tmp_path, monkeypatch, capsysbinary, tick_ledger):
    ledger_steps = importlib.import_module("veri.ledger_steps")
    step = "wrap parse() in src/parse.py:10-80 through bin/parse ⟦phases: seam,surround⟧ ⟦criterion 1⟧ ⟂ seam done"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(("# Plan for #4108\n\n- [ ] " + step + "\n").encode())

    first = tick_ledger.main(["--surround-short", str(ledger), "wrap parse() in src/parse.py:10-80"])
    capsysbinary.readouterr()
    recorded = ledger.read_text()
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(ledger.read_bytes())))
    next_code = ledger_steps.main(["next-phase"])
    next_out = capsysbinary.readouterr()[0]
    resumed = tick_ledger.main(["--surround-short", str(ledger), "wrap parse() in src/parse.py:10-80"])
    resumed_err = capsysbinary.readouterr()[1]

    assert (first, recorded, next_code, next_out) == (
        0, "# Plan for #4108\n\n- [ ] " + step + " ⟂ surround short\n", 0, b"surround\n")
    assert (resumed, ledger.read_text(), b"surround-short" in resumed_err) == (1, recorded, True)
