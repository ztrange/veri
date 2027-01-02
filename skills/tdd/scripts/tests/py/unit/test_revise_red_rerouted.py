"""In-process cases for veri/revise.py: a revised red on a rerouted step, its paths and its case (#5140, #5441, #6578)."""
import importlib
import json

import pytest
from revise_support import HOLDS_REPORT, HOLDS_TRACKED, RED_REPORT, RED_VALUES, STEP, Fake, _covered, _red, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("skip", ["", "pin\n"], ids=["pin on", "pin switched off"])
def test_6578_red_half_after_a_revised_holds_on_a_rerouted_step_whose_first_red_wrote_no_test_settles_its_own_test(
        revise, run_cli, tmp_path, skip):
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text(skip)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_b.py"],
                    "cases": ["tests/test_b.py::test_two"]}}))
    fake = Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT, revised=HOLDS_REPORT)
    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))
    assert code == 0, (out, err)

    code, out, err = run_cli(importlib.import_module("veri.red_half"), ["12"], cwd=str(tmp_path))

    assert code == 0, (out, err)
    settled = (revise.wt / ".tdd" / "issue-12-red-half").read_text().splitlines()
    assert "test_path=tests/test_a.py" in settled
    assert "red_test_id=tests/test_a.py::test_one" in settled


def test_6578_a_revised_holds_on_a_rerouted_step_whose_first_red_wrote_no_test_records_its_own_test_as_the_red_case(
        revise):
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_b.py", "tests/test_c.py"],
                    "cases": ["tests/test_b.py::test_two"]}}))
    fake = Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT, revised=HOLDS_REPORT)

    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))

    assert code == 0, (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == [
        ("record", "--step", STEP, "--red-case", "tests/test_a.py::test_one",
         "tests/test_b.py", "tests/test_c.py", "tests/test_a.py")]


def test_6578_a_revised_holds_on_a_step_no_route_touched_whose_first_red_wrote_no_test_records_no_frozen_test(revise):
    _red(revise)
    _covered(revise)
    fake = Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT)

    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == []


@pytest.mark.parametrize("answer", ["PASSES", "FAILS"])
def test_6578_a_revised_red_naming_no_test_on_a_rerouted_step_whose_first_red_wrote_none_keeps_its_own_test(
        revise, answer):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_b.py"], "cases": ["tests/test_b.py::test_two"]}}))
    fake = Fake({("red-divergence.sh", None): (3, "")}, report=HOLDS_REPORT,
                revised="AGAINST_UNMODIFIED: %s\nOUTCOME: REWRITTEN\n" % answer)

    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))

    assert code == 0, (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == [
        ("record", "--step", STEP, "--red-case", "tests/test_a.py::test_one", "tests/test_b.py", "tests/test_a.py")]


def test_6578_a_red_revise_on_a_rerouted_step_whose_first_red_wrote_no_test_restores_with_rerouted_paths_and_its_test(
        revise):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_b.py", "tests/test_c.py"],
                    "cases": ["tests/test_b.py::test_two"]}}))
    fake = Fake({("wait-leaf.sh", "revise-red-1"): (3, "")}, report=HOLDS_REPORT)

    code, out, err, fake = revise(fake=fake, argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1"]), (out, err)
    assert [c[1] for c in fake.calls if c[0] == "restore-production.sh"] == [
        ("tests/test_b.py", "tests/test_c.py", "tests/test_a.py")]
    names = fake.names()
    assert names.index("restore-production.sh") < names.index("detach-leaf.sh")


def test_5140_a_revised_red_pass_on_a_rerouted_step_records_the_rerouted_paths_and_keeps_the_rerouted_case(revise):
    """PRD 038.10: the step's own Red case stays the one recorded, over the rerouted paths then the revised one, and the
    re-saved wait record keeps the rejected record's test_path, target_test and `rerouted`."""
    _red(revise)
    rerouted = {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_c.py"],
                "cases": ["tests/test_c.py::test_three"]}
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "step": STEP, "values": rerouted}))
    report = "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_one\nAGAINST_UNMODIFIED: FAILS\n" \
             "OUTCOME: REWRITTEN\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("tests-frozen.sh", "record")[1] == (
        "record", "--step", STEP, "--red-case", "tests/test_a.py::test_one",
        "tests/test_a.py", "tests/test_c.py")
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert record["at"] == "verdict-red"
    assert (record["values"]["test_path"], record["values"]["target_test"], record["values"]["rerouted"]) == (
        "tests/test_a.py", "tests/test_a.py::test_one", ["tests/test_a.py", "tests/test_c.py"])
    assert not (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").exists()


def test_5441_a_revised_red_pass_on_a_rerouted_step_that_moved_the_case_records_the_revised_case(revise):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_c.py"]}}))
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("tests-frozen.sh", "record")[1] == (
        "record", "--step", STEP, "--red-case", "tests/test_b.py::test_two",
        "tests/test_a.py", "tests/test_c.py", "tests/test_b.py")


def test_5441_a_revised_red_pass_on_a_rerouted_step_that_moved_the_case_saves_the_revised_case_and_keeps_rerouted(
        revise):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_c.py"]}}))
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    values = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())["values"]
    assert (values["test_path"], values["target_test"], values["rerouted"]) == (
        "tests/test_b.py", "tests/test_b.py::test_two", ["tests/test_a.py", "tests/test_c.py"])


def test_5441_a_revised_red_pass_on_a_rerouted_step_that_renamed_the_own_case_records_the_renamed_case(revise):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_b.py"]}}))
    report = "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_renamed\nAGAINST_UNMODIFIED: FAILS\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("tests-frozen.sh", "record")[1] == (
        "record", "--step", STEP, "--red-case", "tests/test_a.py::test_renamed", "tests/test_a.py", "tests/test_b.py")


def test_5441_a_revised_red_pass_that_moved_the_own_case_into_a_rerouted_file_records_the_moved_case(revise):
    """A rerouted path is no proof of an in-place rewrite: the own case moved into a file the reroute also edited is
    not a case the route named, so the moved case is the one recorded and saved."""
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_b.py"],
                    "cases": ["tests/test_b.py::test_two"]}}))
    report = "TEST_PATH: tests/test_b.py\nTARGET_TEST: tests/test_b.py::test_moved\nAGAINST_UNMODIFIED: FAILS\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("tests-frozen.sh", "record")[1] == (
        "record", "--step", STEP, "--red-case", "tests/test_b.py::test_moved", "tests/test_a.py", "tests/test_b.py")
    values = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())["values"]
    assert (values["test_path"], values["target_test"]) == ("tests/test_b.py", "tests/test_b.py::test_moved")


def test_5441_a_revised_red_pass_that_rewrote_a_routed_case_in_place_keeps_the_steps_own_case(revise):
    """PRD 038.10: a revise of the case the route named, left where it was, keeps the step's own Red case."""
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-red", "step": STEP,
         "values": {**RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_b.py"],
                    "cases": ["tests/test_b.py::test_two"]}}))
    report = "TEST_PATH: tests/test_b.py\nTARGET_TEST: tests/test_b.py::test_two\nAGAINST_UNMODIFIED: FAILS\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("tests-frozen.sh", "record")[1] == (
        "record", "--step", STEP, "--red-case", "tests/test_a.py::test_one", "tests/test_a.py", "tests/test_b.py")
    values = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())["values"]
    assert (values["test_path"], values["target_test"]) == ("tests/test_a.py", "tests/test_a.py::test_one")
