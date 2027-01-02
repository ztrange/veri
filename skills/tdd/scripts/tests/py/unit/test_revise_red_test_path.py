"""In-process cases for veri/revise.py: the test a revised red is verified and recorded over (#4497, #4870)."""
import json
import os

import pytest
from revise_support import REASON, RED_VALUES, STEP, Fake, _short, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


class Echo(Fake):
    """A Fake whose extract-result.sh answers the report it is handed, so each report names only its own keys."""

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "extract-result.sh":
            self.calls.append(("extract-result.sh", args, kw.get("cwd"), kw.get("env"), kw))
            return 0, kw["stdin"], ""
        return super().__call__(name, *args, **kw)


def test_4497_red_attempt_2_takes_the_test_path_from_develop_red_out_when_revise_red_1_out_names_none(revise):
    """The revise report names no TEST_PATH, so attempt 2's red values come from red's own report."""
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "values": RED_VALUES, "step": STEP}))
    (revise.wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_one\nAGAINST_UNMODIFIED: FAILS\n")
    (revise.wt / ".tdd" / "revise-red-1.out").write_text("OUTCOME: REWRITTEN\nAGAINST_UNMODIFIED: FAILS\n")
    (revise.wt / ".tdd" / "verify-red.reason").write_text(REASON)
    (revise.wt / ".tdd" / "events.jsonl").write_text(json.dumps(
        {"event": "revise", "actor": "conductor", "step": STEP, "phase": "red", "attempt": "1", "budget": "2"}) + "\n")
    code, out, err, fake = revise(fake=Echo({("wait-leaf.sh", "revise-red-2"): (3, "")}), argv=("12", "red"))

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-red-2")
    assert fake.call("restore-production.sh")[1] == ("tests/test_a.py",)
    assert fake.launched() == ["revise-red-2"]


def test_4497_a_matched_revised_red_verifies_and_records_develop_red_outs_test_when_its_report_names_none(revise):
    """REVISE.md sub-steps 4-5: verdict-red, tests-frozen.sh and the wait record take red's own report's test when the
    revise report carries neither TEST_PATH: nor TARGET_TEST:."""
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "values": RED_VALUES, "step": STEP}))
    (revise.wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_one\nAGAINST_UNMODIFIED: FAILS\n")
    (revise.wt / ".tdd" / "revise-red-1.out").write_text(
        "OUTCOME: REWRITTEN\nAGAINST_UNMODIFIED: FAILS\nPREDICTION: AssertionError\n")
    (revise.wt / ".tdd" / "verify-red.reason").write_text(REASON)
    code, out, err, fake = revise(fake=Echo({("red-divergence.sh", None): (3, "")}), argv=("12", "red"),
                                  missing=("red-half",))

    assert code == 0, out
    verdict = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert _short(verdict[1])[-2:] == ("tests/test_a.py", "tests/test_a.py::test_one")
    assert fake.call("tests-frozen.sh", "record")[1][-2:] == ("tests/test_a.py::test_one", "tests/test_a.py")
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["values"]["test_path"], record["values"]["target_test"]) == (
        "tests/test_a.py", "tests/test_a.py::test_one")


def test_a_revised_red_whose_report_names_its_moved_case_verifies_records_and_saves_that_id_4870(revise):
    """#4870 criterion 5: a revise leaf that hoisted the `it` out of its `describe` reports the moved case's
    TEST_PATH: and TARGET_TEST:, so verdict-red, tests-frozen.sh record --red-case and red-half's wait record take that
    id, not develop-red.out's stale one."""
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "values": RED_VALUES, "step": STEP}))
    (revise.wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: src/a.test.ts\nTARGET_TEST: src/a.test.ts::outer > returns empty\nAGAINST_UNMODIFIED: FAILS\n")
    (revise.wt / ".tdd" / "revise-red-1.out").write_text(
        "OUTCOME: REWRITTEN\nTEST_PATH: src/a.test.ts\nTARGET_TEST: src/a.test.ts::returns empty\n"
        "AGAINST_UNMODIFIED: FAILS\nPREDICTION: AssertionError\n")
    (revise.wt / ".tdd" / "verify-red.reason").write_text(REASON)
    code, out, err, fake = revise(fake=Echo({("red-divergence.sh", None): (3, "")}), argv=("12", "red"),
                                  missing=("red-half",))

    assert code == 0, out
    verdict = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert _short(verdict[1])[-2:] == ("src/a.test.ts", "src/a.test.ts::returns empty")
    assert fake.call("tests-frozen.sh", "record")[1][-2:] == ("src/a.test.ts::returns empty", "src/a.test.ts")
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["values"]["test_path"], record["values"]["target_test"]) == (
        "src/a.test.ts", "src/a.test.ts::returns empty")


def _revised_red_keeps_develop_red_outs_case(revise, lines):
    """A revised red whose report carries <lines> verifies, records and saves develop-red.out's case."""
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "values": RED_VALUES, "step": STEP}))
    (revise.wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: src/a.test.ts\nTARGET_TEST: src/a.test.ts::outer > returns empty\nAGAINST_UNMODIFIED: FAILS\n")
    (revise.wt / ".tdd" / "revise-red-1.out").write_text(
        "OUTCOME: REWRITTEN\n" + lines + "AGAINST_UNMODIFIED: FAILS\nPREDICTION: AssertionError\n")
    (revise.wt / ".tdd" / "verify-red.reason").write_text(REASON)
    code, out, err, fake = revise(fake=Echo({("red-divergence.sh", None): (3, "")}), argv=("12", "red"),
                                  missing=("red-half",))

    assert code == 0, out
    verdict = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert _short(verdict[1])[-2:] == ("src/a.test.ts", "src/a.test.ts::outer > returns empty")
    assert fake.call("tests-frozen.sh", "record")[1][-2:] == ("src/a.test.ts::outer > returns empty", "src/a.test.ts")
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["values"]["test_path"], record["values"]["target_test"]) == (
        "src/a.test.ts", "src/a.test.ts::outer > returns empty")


def test_a_revised_red_whose_report_names_test_path_and_target_test_none_keeps_develop_red_outs_case_4870(revise):
    """#4870 criterion 5: `NONE` names no moved case, so develop-red.out's id is the one verified and recorded."""
    _revised_red_keeps_develop_red_outs_case(revise, "TEST_PATH: NONE\nTARGET_TEST: NONE\n")


def test_a_revised_red_whose_report_names_only_target_test_keeps_develop_red_outs_pair_4870(revise):
    """#4870 criterion 5: a report naming one key of the pair is no moved case, so develop-red.out's pair stands."""
    _revised_red_keeps_develop_red_outs_case(revise, "TARGET_TEST: src/a.test.ts::returns empty\n")
