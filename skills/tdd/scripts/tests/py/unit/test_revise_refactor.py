"""In-process cases for veri/revise.py: the refactor phase and a replacement step's copied-code check (#6325)."""
import importlib
import json

import pytest
from revise_support import GREEN_SHA, LEDGER, RED_HALF, REF_VALUES, STEP, _refactor, _short, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


def test_refactor_runs_no_step_cost_reverifies_with_refactor_halfs_green_sha_and_on_pass_resaves_its_wait(revise):
    """PRD 038.9 criteria 1 and 5: refactor-half's values come back from its rejected record (D1)."""
    _refactor(revise)
    code, out, err, fake = revise(argv=("12", "refactor"))

    assert code == 0, out
    assert not {"step-cost.sh", "tests-frozen.sh"} & set(fake.names())
    assert fake.call("build-develop-prompt.sh")[1][:4] == ("revise", "refactor", ".tdd/issue-12-spec.md", STEP)
    verdict = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert _short(verdict[1])[-6:] == ("--step-green", GREEN_SHA, "refactor", ".tdd/issue-12-spec.md",
                                       "tests/test_a.py", GREEN_SHA)
    assert (fake.calls[-1][0], fake.calls[-1][1]) == ("comment.sh", ("12", "verify-revised", "refactor"))
    record = json.loads((revise.wt / ".tdd" / "issue-12-refactor-half-wait").read_text())
    assert (record["at"], record["values"]) == ("verdict-refactor", dict(REF_VALUES, revised=True))
    assert not (revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait").exists()


def test_4544_refactor_reverifies_with_the_stored_step_green_as_its_bounds_and_green_sha_as_its_range(revise):
    """A record refactor-half saved with its step's green tick re-verifies with it as `--step-green` and the ledger's
    last commit as `<base-sha>`, the launch refactor-half made; a record without one bounds by green_sha, as before."""
    _refactor(revise)
    step_green = "d" * 40
    (revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-refactor", "values": dict(REF_VALUES, step_green=step_green), "step": STEP}))
    code, out, err, fake = revise(argv=("12", "refactor"))

    args = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1][1]
    assert (code, args[args.index("--step-green") + 1], args[-1]) == (0, step_green, GREEN_SHA), out


def test_refactor_switched_off_resaves_refactor_halfs_wait_past_its_verify_with_the_comment_posted(revise):
    """PRD 038.9 criterion 4: refactor-half re-entered at `skipped` goes straight to its finish, posting no second
    verify-refactor comment (`posted`) and rerunning no check."""
    _refactor(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("refactor\n")
    code, out, err, fake = revise(argv=("12", "refactor"))

    assert (code, fake.launched()) == (0, ["revise-refactor-1"])
    record = json.loads((revise.wt / ".tdd" / "issue-12-refactor-half-wait").read_text())
    assert (record["at"], record["values"]) == ("skipped", dict(REF_VALUES, posted=True, revised=True))


@pytest.mark.parametrize("phase", ["green", "refactor"])
def test_a_replacement_steps_revise_whose_copied_code_exits_1_spends_the_attempt_and_launches_the_next_never_a_verifier_6325(
        revise, phase):
    """PRD 063.1: the revise leaf's tree is checked before the re-verify, and the copied lines are the reason."""
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    copied = "src/new.py:3-7\na = 1\nb = 2\nc = 3\nd = 4\ne = 5\n"
    if phase == "refactor":
        _refactor(revise)
        rejected = revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"
        rejected.write_text(json.dumps(dict(json.loads(rejected.read_text()), step=step)))
        (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n" % step)
    else:
        (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    code, out, err, fake = revise(answers={("copied-code.sh", None): (1, copied),
                                           ("wait-leaf.sh", "revise-%s-2" % phase): (3, "")}, argv=("12", phase))

    assert (code, fake.launched()) == (3, ["revise-%s-1" % phase, "revise-%s-2" % phase]), out + err
    assert fake.call("copied-code.sh")[1:3] == (("12",), str(revise.wt))
    assert copied.strip() in (revise.wt / ".tdd" / ("verify-%s.reason" % phase)).read_text()
    assert "copied-code.sh" in importlib.import_module("veri.revise").CALLS


@pytest.mark.parametrize("phase", ["green", "refactor"])
def test_a_replacement_steps_revise_with_its_verifier_switched_off_still_spends_the_attempt_on_copied_code_6325(
        revise, phase):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 3⟧"
    if phase == "refactor":
        _refactor(revise)
        rejected = revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"
        rejected.write_text(json.dumps(dict(json.loads(rejected.read_text()), step=step)))
        (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n" % step)
    else:
        (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("%s\n" % phase)
    code, out, err, fake = revise(answers={("copied-code.sh", None): (1, "src/new.py:3-7\n"),
                                           ("wait-leaf.sh", "revise-%s-2" % phase): (3, "")}, argv=("12", phase))

    assert (code, fake.launched()) == (3, ["revise-%s-1" % phase, "revise-%s-2" % phase]), out + err
    assert "verify-%s-skipped" % phase not in [c[1][0] for c in fake.calls if c[0] == "event.sh"]
    assert not (revise.wt / ".tdd" / ("verdict-%s.exit" % phase)).exists()


@pytest.mark.parametrize("phase", ["green", "refactor"])
def test_an_unmarked_steps_revise_never_calls_copied_code_and_launches_its_verifier_6325(revise, phase):
    if phase == "refactor":
        _refactor(revise)
    code, out, err, fake = revise(answers={("copied-code.sh", None): (1, "src/new.py:3-7\n")}, argv=("12", phase))

    assert (code, fake.launched()) == (0, ["revise-%s-1" % phase, "verdict-%s" % phase]), out + err
    assert "copied-code.sh" not in fake.names()


@pytest.mark.parametrize("phase", ["green", "refactor"])
def test_a_replacement_steps_revise_whose_copied_code_exits_3_goes_on_to_launch_the_reverify_6325(revise, phase):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    if phase == "refactor":
        _refactor(revise)
        rejected = revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"
        rejected.write_text(json.dumps(dict(json.loads(rejected.read_text()), step=step)))
        (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n" % step)
    else:
        (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    code, out, err, fake = revise(answers={("copied-code.sh", None): (3, "")}, argv=("12", phase))

    assert (code, fake.launched()) == (0, ["revise-%s-1" % phase, "verdict-%s" % phase]), out + err
    assert fake.call("copied-code.sh")[1:3] == (("12",), str(revise.wt))


@pytest.mark.parametrize("phase", ["green", "refactor"])
def test_a_replacement_steps_revise_whose_copied_code_exits_2_stops_at_2_with_no_verifier_and_no_further_attempt_6325(
        revise, phase):
    step = "one thing is replaced ⟦replacement⟧ ⟦criterion 2⟧"
    if phase == "refactor":
        _refactor(revise)
        rejected = revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait"
        rejected.write_text(json.dumps(dict(json.loads(rejected.read_text()), step=step)))
        (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n" % step)
    else:
        (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-red-half").write_text(RED_HALF % step)
    code, out, err, fake = revise(answers={("copied-code.sh", None): (2, "")}, argv=("12", phase))

    assert (code, fake.launched()) == (2, ["revise-%s-1" % phase]), out + err
    last = out.splitlines()[-1]
    assert last.startswith("stopped at ") and last.endswith(" copied-code.sh 12 exit 2"), last


def test_a_missing_refactor_half_rejected_record_is_exit_2_before_any_call_4433(revise):
    """Review of #4437: refactor's values live only in refactor-half's rejected record, so without it no answer can be
    had (2), never a designed stop (1)."""
    _refactor(revise)
    (revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait").unlink()
    code, out, err, fake = revise(argv=("12", "refactor"))

    assert (code, fake.launched()) == (2, [])
    assert out.splitlines()[-1] == "stopped at 1 no .tdd/issue-12-refactor-half-rejected-wait"
