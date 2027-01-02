"""In-process cases for veri/revise.py: red-half called after a revised red passed verify-pin (#6441)."""
import importlib
import json

import pytest
from revise_support import (
    HOLDS_REPORT,
    HOLDS_TRACKED,
    LEDGER,
    RED_REPORT,
    RED_VALUES,
    STEP,
    STEP_START,
    Fake,
    _covered,
    _red,
    make_revise,
)


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


def test_6441_red_half_called_after_a_revised_holds_passes_pin_stops_naming_the_covering_ids_and_settles_no_red(
        revise, run_cli, tmp_path):
    _red(revise)
    _covered(revise)
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    ids = "tests/test_c.py::test_three | tests/b.test.ts::GET /b > answers two"
    held = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\nOUTCOME: REWRITTEN\n" % ids
    fake = Fake({("git", "ls-files"): (0, "tests/test_c.py\ntests/b.test.ts\n")}, report=added, revised=held)
    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))
    assert code == 0, (out, err)

    code, out, err = run_cli(importlib.import_module("veri.red_half"), ["12"], cwd=str(tmp_path))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 verify-pin PASS: " + ids), err
    assert not (revise.wt / ".tdd" / "issue-12-red-half").exists()


def test_6441_red_half_called_after_a_revised_passes_with_pin_switched_off_stops_on_the_pin_path_and_settles_no_red(
        revise, run_cli, tmp_path):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=added), argv=("12", "red"), missing=("red-half",))
    assert (code, fake.launched()) == (0, ["revise-red-1"]), (out, err)
    frozen_records = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)]
    assert frozen_records == []

    code, out, err = run_cli(importlib.import_module("veri.red_half"), ["12"], cwd=str(tmp_path))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 verify-pin PASS: tests/test_b.py::test_two"), err
    assert not (revise.wt / ".tdd" / "issue-12-red-half").exists()


def test_6441_red_half_called_after_a_revised_holds_with_pin_switched_off_stops_naming_the_covering_ids_and_settles_no_red(
        revise, run_cli, tmp_path):
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    ids = "tests/test_c.py::test_three | tests/b.test.ts::GET /b > answers two"
    held = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\nOUTCOME: REWRITTEN\n" % ids
    fake = Fake({("git", "ls-files"): (0, "tests/test_c.py\ntests/b.test.ts\n")}, report=added, revised=held)
    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))
    assert (code, fake.launched()) == (0, ["revise-red-1"]), (out, err)

    code, out, err = run_cli(importlib.import_module("veri.red_half"), ["12"], cwd=str(tmp_path))

    assert code == 1, err
    assert out.splitlines()[-1] == "stopped at 2 verify-pin PASS: " + ids
    assert not (revise.wt / ".tdd" / "issue-12-red-half").exists()


@pytest.mark.parametrize("skip", ["", "pin\n"], ids=["pin on", "pin switched off"])
@pytest.mark.parametrize("answer", ["PASSES", "HOLDS"])
def test_6441_red_half_called_after_a_ci_repair_steps_revised_red_passes_pin_settles_the_red_for_green(
        revise, run_cli, tmp_path, answer, skip):
    """RED.md: a `⟦ci-repair⟧` step's test failed on CI and may pass here, so it goes on to Green, never to the pin."""
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text(skip)
    step = "repair the red check ⟦ci-repair⟧ ⟦criterion 2⟧"
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-step-start").write_text("step=%s\nsha=%s\n" % (step, STEP_START))
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    fake = Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=added,
                revised=HOLDS_REPORT if answer == "HOLDS" else added)
    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))
    assert code == 0, (out, err)

    code, out, err = run_cli(importlib.import_module("veri.red_half"), ["12"], cwd=str(tmp_path))

    assert code == 0, (out, err)
    settled = (revise.wt / ".tdd" / "issue-12-red-half").read_text().splitlines()
    assert "red_test_id=tests/test_b.py::test_two" in settled


@pytest.mark.parametrize("skip", ["", "pin\n"], ids=["pin on", "pin switched off"])
@pytest.mark.parametrize("answer", ["PASSES", "HOLDS"])
def test_6441_red_half_called_after_a_rerouted_steps_revised_red_passes_pin_settles_the_steps_own_red_for_green(
        revise, run_cli, tmp_path, answer, skip):
    """The pin judged the older case the route edited, never the step's own Red case, which still asks for its code."""
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text(skip)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_b.py"],
                    "cases": ["tests/test_b.py::test_two"]}}))
    own = "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_one\nAGAINST_UNMODIFIED: FAILS\n"
    passes = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    fake = Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=own,
                revised=HOLDS_REPORT if answer == "HOLDS" else passes)
    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))
    assert code == 0, (out, err)
    assert fake.call("tests-frozen.sh", "record")[1] == (
        "record", "--step", STEP, "--red-case", "tests/test_a.py::test_one", "tests/test_a.py", "tests/test_b.py")

    code, out, err = run_cli(importlib.import_module("veri.red_half"), ["12"], cwd=str(tmp_path))

    assert code == 0, (out, err)
    settled = (revise.wt / ".tdd" / "issue-12-red-half").read_text().splitlines()
    assert "red_test_id=tests/test_a.py::test_one" in settled
