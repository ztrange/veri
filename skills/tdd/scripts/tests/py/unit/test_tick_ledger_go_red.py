"""tick_ledger.main on a go-red step: ticked only on its probe's receipt."""
import importlib

import pytest


@pytest.fixture
def tick_ledger():
    return importlib.import_module("veri.tick_ledger")


GO_RED_STEP = ("- [ ] Go-red guard: the stacked refusal, probe `src/run.py` `if stacked:` → `if False:` on "
               "`tests/test_run.py::test_refuses_stacked` ⟦go-red⟧ ⟦criterion 3⟧\n")


GO_RED_PROBE = "probe `src/run.py` `if stacked:` → `if False:` on `tests/test_run.py::test_refuses_stacked`"


PROBED_SHA = "84603a1e8c0ffee0000000000000000000000000"


def go_red_receipt(tmp_path, probe=GO_RED_PROBE, sha=PROBED_SHA):
    """go-red-step.sh's receipt beside the ledger: line 1 the probe clause, line 2 the sha HEAD was at."""
    (tmp_path / "go-red-probed").write_text(f"{probe}\n{sha}\n")


@pytest.fixture
def resolving(monkeypatch, tick_ledger):
    """The shas the receipt's commit check resolves, faked at the wrapper: the set starts holding PROBED_SHA."""
    known = {PROBED_SHA}
    monkeypatch.setattr(tick_ledger, "commit_resolves", lambda root, sha: sha in known, raising=False)
    return known


def test_main_ticks_a_go_red_step_on_a_receipt_holding_its_probe_line_and_a_resolving_sha_4741(
        tmp_path, tick_ledger, resolving):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n" + GO_RED_STEP)
    go_red_receipt(tmp_path)

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "- [x] Go-red guard" in ledger.read_text()) == (0, True)


def test_main_refuses_a_go_red_tick_with_no_receipt_naming_it_leaving_the_ledger_byte_identical_4741(
        tmp_path, capsys, tick_ledger, resolving):
    ledger = tmp_path / "issue-7.md"
    seed = ("# Plan for #7\n\n" + GO_RED_STEP).encode()
    ledger.write_bytes(seed)

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "go-red-probed" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, seed)


def test_main_refuses_a_go_red_tick_on_a_receipt_naming_another_steps_probe_leaving_the_ledger_byte_identical_4741(
        tmp_path, capsys, tick_ledger, resolving):
    ledger = tmp_path / "issue-7.md"
    seed = ("# Plan for #7\n\n" + GO_RED_STEP).encode()
    ledger.write_bytes(seed)
    go_red_receipt(tmp_path, probe=GO_RED_PROBE.replace("test_refuses_stacked", "test_another_case"))

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "go-red-probed" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, seed)


def test_main_refuses_a_go_red_tick_on_a_receipt_whose_sha_does_not_resolve_leaving_the_ledger_byte_identical_4741(
        tmp_path, capsys, tick_ledger, resolving):
    ledger = tmp_path / "issue-7.md"
    seed = ("# Plan for #7\n\n" + GO_RED_STEP).encode()
    ledger.write_bytes(seed)
    go_red_receipt(tmp_path, sha="0123456789abcdef0123456789abcdef01234567")

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "go-red-probed" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, seed)


@pytest.mark.parametrize("name", ["HEAD", "main"])
def test_main_refuses_a_go_red_tick_on_a_receipt_whose_second_line_is_a_ref_name_that_resolves_leaving_the_ledger_byte_identical_4741(
        tmp_path, capsys, tick_ledger, resolving, name):
    ledger = tmp_path / "issue-7.md"
    seed = ("# Plan for #7\n\n" + GO_RED_STEP).encode()
    ledger.write_bytes(seed)
    go_red_receipt(tmp_path, sha=name)
    resolving.add(name)

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, f"its sha {name!r} names no commit" in capsys.readouterr().err, ledger.read_bytes()) == (
        2, True, seed)


def test_main_refuses_a_go_red_tick_whose_step_names_no_probe_leaving_the_ledger_byte_identical_4741(
        tmp_path, capsys, tick_ledger, resolving):
    ledger = tmp_path / "issue-7.md"
    seed = "# Plan for #7\n\n- [ ] Go-red guard: the stacked refusal ⟦go-red⟧ ⟦criterion 3⟧\n".encode()
    ledger.write_bytes(seed)
    go_red_receipt(tmp_path)

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "not the receipt of the probe" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, seed)


LEADING_GO_RED_STEP = ("- [ ] ⟦go-red⟧ Go-red guard: the stacked refusal, probe `src/run.py` `if stacked:` → `if False:` on "
                       "`tests/test_run.py::test_refuses_stacked` ⟦criterion 3⟧\n")


@pytest.mark.parametrize("received", [False, True], ids=["no-receipt", "matching-receipt"])
def test_main_refuses_a_leading_go_red_marker_as_misplaced_with_or_without_a_receipt_4443(
        tmp_path, capsys, tick_ledger, resolving, received):
    ledger = tmp_path / "issue-7.md"
    seed = ("# Plan for #7\n\n" + LEADING_GO_RED_STEP).encode()
    ledger.write_bytes(seed)
    if received:
        go_red_receipt(tmp_path)

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "must trail the step" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, seed)


def test_main_ticks_a_step_mentioning_go_red_in_backticks_with_no_receipt_4443(tmp_path, tick_ledger):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [ ] `⟦go-red⟧` steps run through go-red-step.sh ⟦criterion 3⟧\n")

    code = tick_ledger.main([str(ledger), "steps run through"])

    assert (code, "- [x] `⟦go-red⟧` steps" in ledger.read_text()) == (0, True)


def test_main_ticks_a_step_whose_go_red_marker_also_trails_it_on_its_probes_receipt_4443(
        tmp_path, tick_ledger, resolving):
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n" + LEADING_GO_RED_STEP.replace(" ⟦criterion 3⟧", " ⟦go-red⟧ ⟦criterion 3⟧"))
    go_red_receipt(tmp_path)

    code = tick_ledger.main([str(ledger), "Go-red guard"])

    assert (code, "- [x] ⟦go-red⟧ Go-red guard" in ledger.read_text()) == (0, True)
