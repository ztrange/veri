"""In-process cases for veri/step_close.py: the refactor-half record it reads, refreshes and settles (#4342)."""
import hashlib
import importlib
import json

import pytest
from step_close_support import REFACTOR_HALF, STEP, VERDICT_LOG, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


def test_a_record_lacking_a_key_with_a_committed_source_gains_it_with_an_empty_old_value_4342(close):
    """SC1, SC2: the source's value is written into a record that lacks the key; the event's old value is empty."""
    lacking = "".join(line + "\n" for line in (REFACTOR_HALF % STEP).splitlines() if not line.startswith("verdict_log="))
    code, out, err, fake = close(half=lacking)

    verdict = hashlib.sha256(VERDICT_LOG.encode()).hexdigest()
    assert (code, (close.wt / ".tdd" / "issue-12-refactor-half").read_text()) == (0, lacking + "verdict_log=" + verdict + "\n")
    events = [json.loads(line) for line in (close.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["key"], e["old"]) for e in events if e["event"] == "record-refreshed"] == [("verdict_log", "")]


def test_4029_a_revised_pass_whose_log_flags_uncovered_spec_stops_it_though_the_record_lacks_the_line_4342(close):
    """#4029's case, restored under S1: the record is a cache, so the log's `uncovered-spec` FLAGS (their committed
    source) are written into it, and a revised PASS's uncovered behaviour is never skipped."""
    (close.wt / ".tdd" / "verify-refactor.log").write_text("FLAGS: uncovered-spec | a later verdict's flag\nVERDICT: PASS\n")
    code, out, err, fake = close()

    record = (close.wt / ".tdd" / "issue-12-refactor-half").read_text()
    assert (code, fake.calls) == (1, [])
    assert out.splitlines()[-1] == "stopped at 6 uncovered_spec=a later verdict's flag"
    assert record.endswith("uncovered_spec=a later verdict's flag\n")
    events = [json.loads(line) for line in (close.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [(e["key"], e["old"], e["new"]) for e in events if e["event"] == "record-refreshed"][-1] == (
        "uncovered_spec", "", "a later verdict's flag")


def test_a_refactor_half_record_that_exists_but_cannot_be_read_is_exit_2_not_the_seam_4342(close):
    """SC4's split: only a missing record is the exit-1 seam; one that cannot be read (here a directory) is no answer."""
    (close.wt / ".tdd" / "issue-12-refactor-half").mkdir()
    code, out, err, fake = close()

    assert (code, fake.calls, "seam=" in out) == (2, [], False)


def test_a_refused_record_refreshed_event_stops_it_with_exit_2_and_leaves_the_record_4342(close, monkeypatch):
    """SC2: a rewrite whose event is refused stops the stage (exit 2) before the record is written."""
    monkeypatch.setattr(importlib.import_module("veri.step_close").fused_step.event, "mark_at", lambda *a, **k: 2)
    stale = REFACTOR_HALF % "one thing works ⟦added⟧ ⟦criterion 1⟧"
    code, out, err, fake = close(half=stale)

    assert (code, fake.calls) == (2, [])
    assert out.splitlines()[-1] == "stopped at step-close record-refreshed event refused"
    assert (close.wt / ".tdd" / "issue-12-refactor-half").read_text() == stale


def test_log_flags_the_record_was_settled_after_add_nothing_to_it_4342(close):
    """#4029's rule reads the log's flags only for a verdict the record was not settled after: a log an earlier step
    left behind, which refactor-half saw and wrote no `uncovered_spec=` for, does not stop the close."""
    left = "FLAGS: uncovered-spec | an earlier step's flag\nVERDICT: PASS\n"
    (close.wt / ".tdd" / "verify-refactor.log").write_text(left)
    settled = REFACTOR_HALF.replace(hashlib.sha256(VERDICT_LOG.encode()).hexdigest(),
                                    hashlib.sha256(left.encode()).hexdigest()) % STEP
    code, out, err, fake = close(half=settled)

    assert (code, (close.wt / ".tdd" / "issue-12-refactor-half").read_text()) == (0, settled)


def test_a_refused_record_refreshed_event_for_a_gained_uncovered_spec_line_stops_it_with_exit_2_4342(close, monkeypatch):
    """SC2 for #4029's flags: a gained `uncovered_spec=` line whose event is refused stops the stage (exit 2), the
    line not written."""
    event = importlib.import_module("veri.step_close").fused_step.event
    mark_at = event.mark_at
    monkeypatch.setattr(event, "mark_at", lambda place, name, fields=(), *a, **kw: 2 if "key=uncovered_spec" in fields
                        else mark_at(place, name, fields, *a, **kw))
    (close.wt / ".tdd" / "verify-refactor.log").write_text("FLAGS: uncovered-spec | a later verdict's flag\nVERDICT: PASS\n")
    code, out, err, fake = close()

    assert (code, fake.calls) == (2, [])
    assert out.splitlines()[-1] == "stopped at step-close record-refreshed event refused"
    assert "uncovered_spec=" not in (close.wt / ".tdd" / "issue-12-refactor-half").read_text()


def test_a_hand_revised_pass_settled_by_seam_settle_plans_its_uncovered_spec_flags_before_any_close_4342(
        close, run_cli, tmp_path):
    """#4029's hand path (RF74): verify-refactor REJECT, a revise, then a PASS whose log flags uncovered-spec, all by
    hand. step-close stops at the seam, `seam-settle.sh <n> refactor-half` writes the record from the log as it stands,
    and the re-run step-close stops on that flag (exit 1) as the automatic path's record makes it, never ticking the
    step done with the flag unplanned."""
    (close.wt / ".tdd" / "verify-refactor.log").write_text("FLAGS: uncovered-spec | a revised verdict's flag\nVERDICT: PASS\n")
    code, out, err, fake = close(missing=("refactor-half",))
    assert (code, out.splitlines()[-1]) == (1, "seam=step-close code=1 reason=record next=seam-settle.sh 12 refactor-half")

    settled = run_cli(importlib.import_module("veri.seam_settle"), ["12", "refactor-half"], cwd=str(tmp_path))
    assert settled[0] == 0
    code, out, err, fake = close()

    assert (code, fake.calls) == (1, [])
    assert out.splitlines()[-1] == "stopped at 6 uncovered_spec=a revised verdict's flag"


EARLIER_PASS = {"event": "verdict", "phase": "refactor", "step": "an earlier step", "verdict": "PASS"}


@pytest.mark.parametrize("journal, flagged", [
    ([EARLIER_PASS, {"event": "verify-refactor-skipped", "step": STEP, "reason": "nothing-landed"}], False),
    ([{"event": "verify-refactor-skipped", "step": STEP, "reason": "switched-off"}, EARLIER_PASS], False),
    ([{"event": "verify-refactor-skipped", "step": STEP, "reason": "nothing-landed"},
      {"event": "verdict", "phase": "refactor", "step": STEP, "verdict": "PASS"}], True),
    ([{"event": "verify-refactor-skipped", "step": STEP, "reason": "nothing-landed"},
      {"event": "verdict", "phase": "green", "step": STEP, "verdict": "PASS"}], False),
], ids=["nothing-landed", "switched-off", "verified-after-the-skip", "a-green-verdict-after-the-skip"])
def test_a_hand_refactor_whose_verify_was_skipped_settles_no_flag_of_an_earlier_steps_log_and_closes_4342(
        close, run_cli, tmp_path, journal, flagged):
    """A hand refactor that skipped its verify (the `verify-refactor-skipped` event for the open step, SKILL.md
    Refactor 5, with no refactor `verdict` for the step after it) leaves `.tdd/verify-refactor.log` an earlier step's:
    `seam-settle.sh <n> refactor-half` names its hash but records none of its `uncovered_spec=` flags, as
    refactor-half.sh's own skip does, so step-close closes the step rather than stopping on another step's flag. A
    refactor verdict for the step after the skip makes the log the step's, its flags recorded and stopping the close."""
    left = "FLAGS: uncovered-spec | the log's flag\nVERDICT: PASS\n"
    (close.wt / ".tdd" / "verify-refactor.log").write_text(left)
    (close.wt / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in journal))
    code, out, err, fake = close(missing=("refactor-half",))
    assert (code, out.splitlines()[-1]) == (1, "seam=step-close code=1 reason=record next=seam-settle.sh 12 refactor-half")

    settled = run_cli(importlib.import_module("veri.seam_settle"), ["12", "refactor-half"], cwd=str(tmp_path))
    record = (close.wt / ".tdd" / "issue-12-refactor-half").read_text()
    assert (settled[0], "uncovered_spec=the log's flag\n" in record) == (0, flagged)
    assert "verdict_log=%s\n" % hashlib.sha256(left.encode()).hexdigest() in record

    code, out, err, fake = close()

    assert (code, out.splitlines()[-1] == "stopped at 6 uncovered_spec=the log's flag") == (int(flagged), flagged)
