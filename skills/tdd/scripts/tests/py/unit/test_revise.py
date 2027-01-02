"""In-process cases for veri/revise.py, the module revise.sh is a shim over (PRD 038.9, #4433)."""
import importlib
import json
import os

import pytest
from revise_support import BRANCH_BASE, REASON, RED_REPORT, STEP, Fake, _red, _refactor, _short, make_revise


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    return make_revise(monkeypatch, run_cli, tmp_path)


def test_green_attempt_1_builds_the_prompt_posts_the_revise_comment_marks_it_and_launches_revise_green_1_exiting_3(
        revise):
    """PRD 038.9 criteria 1, 3, 12: REVISE.md sub-steps 2 and 3 for attempt 1 of green."""
    code, out, err, fake = revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-1")
    assert (revise.wt / ".tdd" / "verify-green-1.reason").read_text() == REASON
    assert [(c[0], c[1]) for c in fake.calls[:2]] == [
        ("build-develop-prompt.sh", ("revise", "green", ".tdd/issue-12-spec.md", STEP, "make unit",
                                     ".tdd/verify-green.reason", "make unit")),
        ("comment.sh", ("12", "revise", "green", "1"))]
    assert fake.calls[0][4]["out"] == ".tdd/revise-green-1.prompt"
    mark = fake.call("event.sh")
    assert mark[1] == ("revise", "budget=2")
    assert (mark[3]["VERI_PHASE"], mark[3]["VERI_ATTEMPT"], mark[3]["VERI_ACTOR"], mark[3]["VERI_STEP"]) == (
        "green", "1", "conductor", STEP)
    launch = fake.call("detach-leaf.sh")
    assert _short(launch[1]) == ("supervise.sh", "revise-green-1", "run-leaf.sh", ".tdd/revise-green-1.prompt",
                                 "--permission-mode", "bypassPermissions")
    assert (launch[3]["VERI_TEST_CMD"], launch[3]["VERI_ISSUE"], launch[3]["VERI_STEP"]) == ("make unit", "12", STEP)
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/revise-green-1.out", ".tdd/revise-green-1.err")
    assert fake.names()[-1] == "wait-leaf.sh"
    record = json.loads((revise.wt / ".tdd" / "issue-12-revise-wait").read_text())
    assert (record["at"], record["values"]["phase"], record["values"]["k"]) == ("revise-green-1", "green", 1)


@pytest.mark.parametrize("argv, missing", [(("12",), ()), (("12", "blue"), ()), (("x", "green"), ()),
                                           (("12", "green"), ("preflight",))])
def test_a_bad_phase_or_argument_or_a_missing_preflight_is_exit_2_before_any_inner_call(revise, argv, missing):
    """PRD 038.9 criterion 12."""
    code, out, err, fake = revise(argv=argv, missing=missing)

    assert (code, fake.calls) == (2, [])
    assert ("usage: revise.sh <n> <phase>" in err) == (missing == ())


def test_called_again_it_only_waits_then_checks_cost_and_frozen_tests_and_launches_verdict_green_exiting_3(revise):
    """PRD 038.9 criteria 1, 3, 13: REVISE.md sub-steps 3-5 up to the re-verify, with green-half's run-verdict.sh
    arguments and the run's recorded branch base."""
    first = revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})[0]
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    assert (first, code, out.splitlines()[-1]) == (3, 3, "waiting on verdict-green")
    assert [(c[0], c[1]) for c in fake.calls if c[0] != "extract-result.sh"][:4] == [
        ("wait-leaf.sh", ("revise-green-1",)), ("step-cost.sh", (STEP,)), ("step-budget.sh", ()),
        ("tests-frozen.sh", ("check", "--step", STEP))]
    assert fake.launched() == ["verdict-green"]
    launch = fake.call("detach-leaf.sh")
    assert _short(launch[1]) == ("supervise.sh", "verdict-green", "run-verdict.sh", "--step", STEP, "--fast-cmd",
                                 "make unit", "--branch-base", BRANCH_BASE, "green", ".tdd/issue-12-spec.md",
                                 "tests/test_a.py", "tests/test_a.py::test_one")
    assert (launch[3]["VERI_TEST_CMD"], launch[4]["out"], launch[4]["err"]) == (
        "make unit", ".tdd/verify-green.reason", ".tdd/verify-green.err")
    assert fake.calls[-1][:2] == ("wait-leaf.sh", ("verdict-green",))
    record = json.loads((revise.wt / ".tdd" / "issue-12-revise-wait").read_text())
    assert (record["at"], record["values"]["k"]) == ("verdict-green", 1)


def test_on_a_revised_pass_it_posts_verify_revised_resaves_green_halfs_wait_at_verdict_green_and_exits_0(revise):
    """PRD 038.9 criterion 5: the stage, called again, finishes as after its own PASS."""
    rejected = revise.wt / ".tdd" / "issue-12-green-half-rejected-wait"
    rejected.write_text(json.dumps({"conductor": None, "at": "verdict-green",
                                    "values": {"test_path": "tests/test_a.py",
                                               "target_test": "tests/test_a.py::test_one"}, "step": STEP}))
    code, out, err, fake = revise()

    assert code == 0
    assert (fake.calls[-1][0], fake.calls[-1][1]) == ("comment.sh", ("12", "verify-revised", "green"))
    record = json.loads((revise.wt / ".tdd" / "issue-12-green-half-wait").read_text())
    assert (record["at"], record["values"]) == (
        "verdict-green", {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one",
                          "revised": True})
    assert not rejected.exists()
    assert not (revise.wt / ".tdd" / "issue-12-revise-wait").exists()


@pytest.mark.parametrize("same", [1, 2, 0])
def test_a_reverify_reject_spends_attempt_k_and_goes_on_to_k_plus_1_unless_same_reject_says_it_repeats(revise, same):
    """PRD 038.9 criteria 4 and 6: REVISE.md sub-step 1 for attempt 2; same-reject.sh exit 0 stops with exit 1."""
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                           ("wait-leaf.sh", "revise-green-2"): (3, ""),
                                           ("same-reject.sh", None): (same, "")})

    assert fake.call("same-reject.sh")[1] == (".tdd/verify-green-1.reason", ".tdd/verify-green.reason")
    comments = [c[1] for c in fake.calls if c[0] == "comment.sh"]
    if same:
        assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2")
        assert comments == [("12", "revise", "green", "1"), ("12", "revise", "green", "2")]
        assert [c[3]["VERI_ATTEMPT"] for c in fake.calls if c[0] == "event.sh"] == ["1", "2"]
        assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2"]
    else:
        assert (code, out.splitlines()[-1]) == (
            1, "stopped at 1 same-reject.sh .tdd/verify-green-1.reason .tdd/verify-green.reason exit 0")
        assert (comments, fake.launched()) == ([("12", "revise", "green", "1")], ["revise-green-1", "verdict-green"])


def test_once_revise_budget_attempts_are_spent_it_stops_with_exit_1_naming_the_budget_launching_nothing_more(
        revise, monkeypatch):
    """PRD 038.9 criteria 6 and 12: REVISE_BUDGET read through tunables; never a develop-exhausted leaf."""
    monkeypatch.setenv("REVISE_BUDGET", "1")
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (1, "")})

    assert (code, out.splitlines()[-1]) == (1, "stopped at budget REVISE_BUDGET=1 attempts spent")
    assert [c[1] for c in fake.calls if c[0] == "comment.sh"] == [("12", "revise", "green", "1")]
    assert fake.launched() == ["revise-green-1", "verdict-green"]
    assert [c[1] for c in fake.calls if c[0] == "build-develop-prompt.sh"][1:] == []


def test_the_attempt_is_read_from_the_open_steps_revise_events_for_the_phase_so_a_resumed_call_goes_on_at_the_next(
        revise):
    """PRD 038.9 criterion 2: one earlier `revise` mark of this step's green makes this call attempt 2; marks of
    another phase, another step or another actor do not count."""
    def mark(step, phase, actor="conductor"):
        return json.dumps({"event": "revise", "actor": actor, "step": step, "phase": phase, "attempt": "1",
                           "budget": "2"}) + "\n"
    (revise.wt / ".tdd" / "events.jsonl").write_text(
        mark(STEP, "green") + mark(STEP, "red") + mark("zero ⟦criterion 1⟧", "green") + mark(STEP, "green", "leaf"))
    code, out, err, fake = revise(answers={("wait-leaf.sh", "revise-green-2"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2")
    assert fake.call("comment.sh")[1] == ("12", "revise", "green", "2")
    assert fake.call("same-reject.sh")[1] == (".tdd/verify-green-1.reason", ".tdd/verify-green.reason")


@pytest.mark.parametrize("frozen", [1, 2])
def test_a_tests_frozen_check_exit_1_spends_the_attempt_without_a_verifier_and_its_exit_2_is_exit_2(revise, frozen):
    """PRD 038.9 criteria 4 and 8: REVISE.md sub-step 4's green check."""
    code, out, err, fake = revise(answers={("tests-frozen.sh", "check"): (frozen, "tests/test_a.py\n"),
                                           ("wait-leaf.sh", "revise-green-2"): (3, "")})

    assert "verdict-green" not in fake.launched()
    if frozen == 1:
        assert (code, fake.launched()) == (3, ["revise-green-1", "revise-green-2"])
        assert "tests/test_a.py" in (revise.wt / ".tdd" / "verify-green.reason").read_text()
        assert (revise.wt / ".tdd" / "verify-green-2.reason").read_text() == (
            revise.wt / ".tdd" / "verify-green.reason").read_text()
    else:
        assert (code, out.splitlines()[-1]) == (2, "stopped at 4 tests-frozen.sh check --step %s exit 2" % STEP)


def test_a_refused_revise_green_attempt_is_reverted_to_its_frozen_content_and_its_reason_says_so_4898(revise):
    """#4898 criterion 2: a refused attempt's frozen-file change is restored, so the next attempt and
    develop-exhausted do not inherit a tree the freeze refuses."""
    code, out, err, fake = revise(answers={("tests-frozen.sh", "check"): (1, "tests/test_a.py\n"),
                                           ("wait-leaf.sh", "revise-green-2"): (3, "")})

    assert (revise.wt / ".tdd" / "verify-green-2.reason").read_text() == (
        "REASON: the revise changed a frozen test file, reverted to its frozen content: tests/test_a.py\n")
    restore = fake.call("tests-frozen.sh", "restore")
    assert (restore[1], str(restore[2])) == (("restore", "--step", STEP), str(revise.wt))


def test_a_tests_frozen_restore_exit_2_after_a_refused_revise_green_attempt_is_exit_2_4898(revise):
    """#4898 criterion 2: a restore that gives no answer leaves the tree unknown, so no next attempt is launched."""
    code, out, err, fake = revise(answers={("tests-frozen.sh", "check"): (1, "tests/test_a.py\n"),
                                           ("tests-frozen.sh", "restore"): (2, ""),
                                           ("wait-leaf.sh", "revise-green-2"): (3, "")})

    assert (code, out.splitlines()[-1]) == (2, "stopped at 4 tests-frozen.sh restore --step %s exit 2" % STEP)


def test_with_the_phase_switched_off_it_marks_the_skip_writes_skipped_and_goes_on_as_on_a_pass(revise):
    """PRD 038.9 criterion 4 (ADR-0033): no verifier; the stage's record is re-saved past its verdict (at `skipped`,
    its verify comment `posted`), since wait-leaf.sh reads a `skipped` exit file as 2 and the stage's own switched-off
    branch waits on nothing."""
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("green\n")
    code, out, err, fake = revise()

    assert (code, fake.launched()) == (0, ["revise-green-1"])
    assert fake.call("event.sh", "verify-green-skipped")[1] == ("verify-green-skipped", "reason=switched-off")
    assert (revise.wt / ".tdd" / "verdict-green.exit").read_text().strip() == "skipped"
    assert (fake.calls[-1][0], fake.calls[-1][1]) == ("comment.sh", ("12", "verify-revised", "green"))
    record = json.loads((revise.wt / ".tdd" / "issue-12-green-half-wait").read_text())
    assert (record["at"], record["values"]) == (
        "skipped", {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one", "posted": True,
                    "revised": True})


@pytest.mark.parametrize("answer, last", [
    (("build-develop-prompt.sh", None), "build-develop-prompt.sh"),
    (("detach-leaf.sh", None), "detach-leaf.sh"),
    (("wait-leaf.sh", "revise-green-1"), "wait-leaf.sh"),
    (("wait-leaf.sh", "verdict-green"), "wait-leaf.sh")],
    ids=["prompt", "launch", "supervisor", "verifier"])
def test_a_prompt_supervisor_or_verifier_exit_2_is_exit_2_with_nothing_after_it(revise, answer, last):
    """PRD 038.9 criterion 8: no answer could be obtained; a prompt's 2 posts no comment, writes no mark."""
    code, out, err, fake = revise(answers={answer: (2, "")})

    assert (code, fake.names()[-1]) == (2, last)
    if answer[0] == "build-develop-prompt.sh":
        assert not {"comment.sh", "event.sh", "detach-leaf.sh"} & set(fake.names())


@pytest.mark.parametrize("phase", ["green", "refactor"])
def test_green_and_refactor_without_a_red_half_record_for_the_step_stop_on_the_record_seam_line_with_exit_1(
        revise, phase):
    """PRD 038.9 criterion 11 (PRD 038.1 SC4): the record is a designed hand-off, never an exit 2."""
    _refactor(revise) if phase == "refactor" else None
    code, out, err, fake = revise(argv=("12", phase), missing=("red-half",))

    assert (code, fake.calls) == (1, [])
    assert out.splitlines()[-1] == ("seam=revise code=1 reason=record next=seam-settle.sh 12 red-half test_path=… "
                                    "target_test=…")


@pytest.mark.parametrize("phase", ["green", "red"])
def test_it_prints_one_line_per_call_and_never_a_calls_output_or_the_reason_file(revise, phase):
    """PRD 038.9 criterion 14: the leaf's, the suite's (tests-frozen.sh's file list) and the reason file stay out."""
    class Marked(Fake):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) in ("extract-result.sh", "step-cost.sh", "step-budget.sh"):
                return code, out, err
            return code, "OUT<%d>\n" % len(self.calls) + out, err

    _red(revise)
    fake = Marked({("red-divergence.sh", None): (3, "")}, report=RED_REPORT if phase == "red" else
                  "OUTCOME: REWRITTEN\nAGAINST_UNMODIFIED: N/A\n")
    code, out, err, fake = revise(fake=fake, argv=("12", phase))

    lines = out.splitlines()
    assert code == 0
    assert not [line for line in lines if "OUT<" in line or "REJECT" in line or "hardcodes" in line]
    assert len(lines) == len(fake.calls)
    assert all(line.rsplit(" exit ", 1)[-1].isdigit() for line in lines)


# Inner calls REVISE.md does not name, each by name with its reason.
NAMED_ELSEWHERE = {
    "stop-requested.sh": "FC8: the stop check *Launching a leaf* states before every leaf, which REVISE.md defers to",
    "step-budget.sh": "RH4: the budget *The step's cost check* weighs step-cost.sh's figure against",
    "extract-result.sh": "FC2: *Launching a leaf* reads a leaf's report only through it",
    "copied-code.sh": "PRD 063.1: LEGACY.md names it, a replacement step being its only caller",
}


def test_every_inner_call_in_the_ordered_list_is_a_script_revise_md_names():
    """FC19 for revise.sh (PRD 038.9 RVS15): the prose stays the fallback, so it names every script the call makes."""
    from pathlib import Path
    revise_module = importlib.import_module("veri.revise")
    prose = (Path(revise_module.__file__).resolve().parents[2] / "REVISE.md").read_text()

    assert [name for name in revise_module.CALLS if "$S/" + name not in prose and name not in NAMED_ELSEWHERE] == []


def test_4547_a_missing_reason_file_exits_2_naming_it_with_no_traceback(revise):
    """#4547 criterion 3: revise without `.tdd/verify-green.reason` is a refusal naming the file, not a FileNotFoundError."""
    code, out, err, fake = revise(missing=("reason",))

    assert code == 2
    assert "verify-green.reason" in err
    assert "Traceback" not in err


def test_4734_a_red_revise_opened_while_a_steps_refactor_is_pending_names_that_step_not_the_next_unchecked(revise):
    """#4734: step 1 ticked `⟂ refactor pending`, a REJECT recorded for its red reroute: the revise is step 1's."""
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n"
                                                    "- [ ] two ⟦criterion 2⟧\n" % STEP)
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-red-1"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 3, out
    assert fake.call("build-develop-prompt.sh")[1][:4] == ("revise", "red", ".tdd/issue-12-spec.md", STEP)
    mark = fake.call("event.sh")
    assert (mark[1][0], mark[3]["VERI_PHASE"], mark[3]["VERI_STEP"]) == ("revise", "red", STEP)


def test_4860_green_re_verify_runs_the_fast_and_changed_tiers_through_timed_test_run_before_relaunching_verdict_green(
        revise, monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.run_line"), "run_lines",
                        lambda root=".", branch_base="": importlib.import_module("veri.run_line").OWN)
    revise(answers={("wait-leaf.sh", "revise-green-1"): (3, "")})
    (revise.wt / ".tdd" / "green-pre-run-affected.out").write_text("tests/test_a.py\n")
    code, out, err, fake = revise(answers={("wait-leaf.sh", "verdict-green"): (3, "")})

    names = fake.names()
    runs = [c[1][:1] for c in fake.calls if c[0] == "timed-test-run.sh"]
    assert (code, runs) == (3, [("fast",), ("changed",)]), out
    last = max(i for i, name in enumerate(names) if name == "timed-test-run.sh")
    assert last < names.index("detach-leaf.sh")
