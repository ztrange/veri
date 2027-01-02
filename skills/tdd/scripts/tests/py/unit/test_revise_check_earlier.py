"""In-process cases for veri/revise.py: the check-earlier call before a green or red re-verify (#4482, #4499)."""
import json

import pytest
from revise_support import LEDGER, REASON, RED_HALF, RED_REPORT, RED_VALUES, STEP, Fake, _red, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


def test_4482_green_called_again_runs_check_earlier_with_no_except_after_check_and_before_launching_verdict_green(revise):
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    steps = [(c[0], c[1][:1]) for c in fake.calls if c[0] in ("tests-frozen.sh", "detach-leaf.sh")]
    assert code == 3
    assert [s[0] if s[0] == "detach-leaf.sh" else s[1][0] for s in steps] == [
        "check", "check-earlier", "detach-leaf.sh"]
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", STEP)


def test_4482_green_a_check_earlier_exit_1_is_exit_1_launching_no_verdict_green(revise):
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("tests-frozen.sh", "check-earlier"): (1, "earlier test changed\n"),
                                           ("wait-leaf.sh", "verdict-green"): (3, "")})

    assert (code, fake.launched()) == (1, [])


def test_4482_green_on_a_replaces_case_step_passes_check_earlier_one_except_per_replaced_case(revise):
    step = "port it: replaces 'case one' and 'case two' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧"
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert code == 3
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", step, "--except", "case one", "--except", "case two")


def test_4499_green_on_a_step_a_reroute_rewrote_passes_check_earlier_each_rerouted_and_replaced_case_once_and_launches(revise):
    step = "port it: replaces 'case_one' and 'case_two' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧"
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    rewritten = "tests/test_b.py::test_earlier"
    events = [{"event": "reroute", "actor": "conductor", "step": step, "kind": "red", "case": case}
              for case in (rewritten, "case_one")]
    (revise.wt / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert code == 3
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", step, "--except", rewritten, "--except", "case_one",
        "--except", "case_two")
    assert fake.launched() == ["verdict-green"]


def test_4499_green_after_a_reroute_naming_two_cases_passes_check_earlier_one_except_per_case(revise):
    step = "port it: replaces 'case one' and 'case two' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧"
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    first, second = "tests/test_b.py::test_one", "tests/test_b.py::test_two"
    event = {"event": "reroute", "actor": "conductor", "step": step, "kind": "red", "case": first + " " + second}
    (revise.wt / ".tdd" / "events.jsonl").write_text(json.dumps(event) + "\n")
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert code == 3
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", step, "--except", first, "--except", second,
        "--except", "case one", "--except", "case two")


def test_4482_green_on_a_replaces_case_step_whose_cases_cannot_be_parsed_passes_check_earlier_no_except(revise):
    step = "port it, naming no case to replace ⟦replaces-case⟧ ⟦criterion 2⟧"
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert code == 3
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", step)


def test_4482_green_called_again_runs_check_earlier_in_the_worktree_where_the_relative_ledger_path_resolves(revise):
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert code == 3
    assert fake.call("tests-frozen.sh", "check-earlier")[2] == str(revise.wt)
    assert fake.call("tests-frozen.sh", "check")[2] == str(revise.wt)


def test_4482_red_on_a_rerouted_step_passes_check_earlier_one_except_per_case_the_route_named_before_verdict_red(revise):
    _red(revise)
    record = revise.wt / ".tdd" / "issue-12-red-half-rejected-wait"
    record.write_text(json.dumps({"conductor": None, "at": "verdict-red", "step": STEP, "values": {
        **RED_VALUES, "rerouted": ["tests/test_a.py", "tests/test_c.py"],
        "cases": ["tests/test_c.py::test_three", "tests/test_c.py::test_four"]}}))
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    names = fake.names()
    assert fake.launched() == ["revise-red-1", "verdict-red"]
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", STEP,
        "--except", "tests/test_c.py::test_three", "--except", "tests/test_c.py::test_four")
    assert names.index("tests-frozen.sh") < names.index("detach-leaf.sh", names.index("wait-leaf.sh"))


def test_4482_red_on_a_plain_step_no_reroute_touched_passes_check_earlier_no_except_before_verdict_red(revise):
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    names = fake.names()
    assert fake.launched() == ["revise-red-1", "verdict-red"]
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("check-earlier",)] == [
        ("check-earlier", ".tdd/issue-12.md", "--step", STEP)]
    assert names.index("tests-frozen.sh") < names.index("detach-leaf.sh", names.index("wait-leaf.sh"))


def test_4482_red_a_check_earlier_exit_1_is_exit_1_launching_no_verdict_red(revise):
    _red(revise)
    code, out, err, fake = revise(
        fake=Fake({("red-divergence.sh", None): (3, ""), ("tests-frozen.sh", "check-earlier"): (1, "earlier test changed\n")},
                  report=RED_REPORT),
        argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (1, ["revise-red-1"])


def test_4482_red_on_a_replaces_case_step_passes_check_earlier_one_except_per_replaced_case_before_verdict_red(revise):
    step = "port it: replaces 'case one' and 'case two' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 1⟧"
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "values": RED_VALUES, "step": step}))
    for name in ("develop-red.out", "revise-red-1.out"):
        (revise.wt / ".tdd" / name).write_text("the %s report\n" % name)
    (revise.wt / ".tdd" / "verify-red.reason").write_text(REASON)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-red"]
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", step, "--except", "case one", "--except", "case two")
