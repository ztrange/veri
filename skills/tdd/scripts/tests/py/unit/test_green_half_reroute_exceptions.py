"""In-process cases for veri/green_half.py: the cases a step's reroutes except from the earlier check (#4499)."""
import json
import shlex

import pytest
from green_half_support import (
    STEP,
    _after,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


def test_4499_check_earlier_excepts_each_case_this_steps_reroutes_named_once_past_an_unreadable_line_and_not_another_steps(green):
    mine, other = "tests/test_b.py::test_mine", "tests/test_c.py::test_other"
    lines = [{"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": mine},
             {"event": "reroute", "actor": "conductor", "step": "another step ⟦criterion 2⟧", "kind": "red",
              "case": other},
             {"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": mine}]
    journal = "\n".join([json.dumps(lines[0]), "{not json", json.dumps(lines[1]), json.dumps(lines[2])]) + "\n"
    (green.wt / ".tdd" / "events.jsonl").write_text(journal)

    code, out, err, fake = green()

    tail = _after(fake, "suite-reported.sh")
    assert tail[1][:2] == ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step", STEP, "--except", mine))
    assert "verdict-green" in fake.launched()


def test_4499_a_reroute_naming_two_cases_excepts_each_on_its_own_once_in_order(green):
    first, second = "tests/test_b.py::test_one", "tests/test_b.py::test_two"
    lines = [{"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": first + " " + second},
             {"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": second}]
    (green.wt / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))

    code, out, err, fake = green()

    tail = _after(fake, "suite-reported.sh")
    assert tail[1][:2] == ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step", STEP,
                                               "--except", first, "--except", second))
    assert "verdict-green" in fake.launched()


def test_5630_a_reroute_naming_two_ids_with_spaces_excepts_each_whole_id_once(green):
    first, second = "tests/a.test.js::an answer here", "tests/a.test.js::another title"
    case = shlex.quote(first) + " " + shlex.quote(second)
    event = {"event": "reroute", "actor": "conductor", "step": STEP, "kind": "red", "case": case}
    (green.wt / ".tdd" / "events.jsonl").write_text(json.dumps(event) + "\n")

    code, out, err, fake = green()

    tail = _after(fake, "suite-reported.sh")
    assert tail[1][:2] == ("tests-frozen.sh", ("check-earlier", ".tdd/issue-12.md", "--step", STEP,
                                               "--except", first, "--except", second))
