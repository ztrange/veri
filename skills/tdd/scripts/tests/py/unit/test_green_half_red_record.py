"""In-process cases for veri/green_half.py: the red half's record and its step against the open one (#4342)."""
import importlib
import json

import pytest
from green_half_support import (
    LEDGER,
    RED_HALF,
    STEP,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


def test_after_seam_settle_red_half_green_half_launches_develop_green_with_the_settled_values_4342(green, run_cli):
    """SC7: a Red done by hand hands back through seam-settle.sh, and green-half runs as after a clean red-half.sh."""
    wt = green.wt
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(LEDGER % STEP)
    settled = run_cli(importlib.import_module("veri.seam_settle"),
                      ["12", "red-half", "test_path=checks/hand_check.py", "target_test=hand_case"],
                      cwd=str(wt.parent.parent.parent))
    code, out, err, fake = green(answers={("wait-leaf.sh", "verdict-green"): (3, "")}, missing=("red-half",))

    assert settled[0] == 0
    assert (wt / ".tdd" / "issue-12-red-half").read_text() == (
        "step=%s\ntest_path=checks/hand_check.py\ntarget_test=hand_case\nred_test_id=checks/hand_check.py::hand_case\n"
        "against_unmodified=FAILS\n" % STEP)
    assert code == 3
    assert fake.call("build-develop-prompt.sh")[1] == ("green", ".tdd/issue-12-spec.md", STEP, "make unit",
                                                       "checks/hand_check.py", "hand_case", "make unit")
    assert fake.launched() == ["develop-green", "verdict-green"]


def test_it_compares_its_records_step_with_the_open_one_through_ledger_same_step_4342(green, monkeypatch):
    """SC3: the stage reads a step through ledger.same_step and no rule of its own."""
    asked = []
    monkeypatch.setattr(importlib.import_module("veri.ledger"), "same_step",
                        lambda one, other: asked.append((one, other)) or True)
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (3, "")}, red_step="another step")

    assert (code, fake.launched()) == (3, ["develop-green"])
    assert sorted(asked[0]) == sorted(("another step", STEP))


def test_a_record_step_differing_only_by_marks_is_rewritten_with_the_ledgers_and_the_stage_uses_the_ledgers_4342(green):
    """SC1: the open step comes from the ledger; a stale step in the record is rewritten with it."""
    stale = "one thing works ⟦added⟧ ⟦criterion 3⟧"
    code, out, err, fake = green(answers={("wait-leaf.sh", "develop-green"): (3, "")}, red_step=stale)

    assert (code, fake.call("build-develop-prompt.sh")[1][2]) == (3, STEP)
    assert (green.wt / ".tdd" / "issue-12-red-half").read_text() == RED_HALF % STEP


def test_each_record_rewrite_writes_one_record_refreshed_event_naming_stage_key_old_and_new_4342(green):
    """SC2, under the VERI_EVENT_STRICT=1 the hermetic fixture sets."""
    stale = "one thing works ⟦added⟧ ⟦criterion 3⟧"
    green(answers={("wait-leaf.sh", "develop-green"): (3, "")}, red_step=stale)

    events = [json.loads(line) for line in (green.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    refreshed = [e for e in events if e["event"] == "record-refreshed"]
    assert [(e["stage"], e["key"], e["old"], e["new"], e["issue"]) for e in refreshed] == [
        ("green-half", "step", stale, STEP, "12")]
