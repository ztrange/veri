"""In-process cases for veri/revise.py, the module revise.sh is a shim over (PRD 038.9, #4433)."""
import importlib
import json
import os

import pytest

STEP = "one thing works ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n"
RED_HALF = ("step=%s\ntest_path=tests/test_a.py\ntarget_test=tests/test_a.py::test_one\n"
            "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n")
REASON = "VERDICT: REJECT\nthe green hardcodes the answer\n"
BRANCH_BASE = "abc1234"
STEP_START = "5eed5eed5eed5eed5eed5eed5eed5eed5eed5eed"  # the HEAD the step's Red leaf launched on


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout). extract-result.sh answers <report>, less its TEST_PATH: and
    TARGET_TEST: lines when reading a revise red report, which carries them only when the step's own red wrote no test
    (#4497); <revised>, when given, is a revise red report's answer as written."""

    def __init__(self, answers=None, report="OUTCOME: REWRITTEN\nAGAINST_UNMODIFIED: N/A\n", cost="1.00\n",
                 revised=None):
        self.answers, self.calls, self.report, self.cost = dict(answers or {}), [], report, cost
        self.revised = revised

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "extract-result.sh":
            if "revise-red" in kw.get("stdin", "") and self.revised is not None:
                return 0, self.revised, ""
            if "revise-red" in kw.get("stdin", ""):
                return 0, "".join(line for line in self.report.splitlines(True)
                                  if not line.startswith(("TEST_PATH:", "TARGET_TEST:"))), ""
            return 0, self.report, ""
        if base == "git" and args[:1] == ("rev-parse",):
            return 0, "abcdef0123456789abcdef0123456789abcdef01\n", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "step-cost.sh":
            return 0, self.cost, ""
        if base == "step-budget.sh":
            return 0, "12\n120\n", ""
        if base == "same-reject.sh":
            return 1, "", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))

    def launched(self):
        return [c[1][1] for c in self.calls if c[0] == "detach-leaf.sh"]


@pytest.fixture
def revise(monkeypatch, run_cli, tmp_path):
    """revise(answers=None, fake=None, missing=(), argv=("12", "green")) runs revise for issue 12 from the main tree,
    the run's worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    module = importlib.import_module("veri.revise")
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(answers=None, fake=None, missing=(), argv=("12", "green")):
        files = {"branch_base": (wt / ".tdd" / "issue-12-branch-base", BRANCH_BASE + "\n"),
                 "preflight": (wt / ".tdd" / "issue-12-preflight", "worktree=%s\nfast_cmd=make unit\n" % wt),
                 "ledger": (wt / ".tdd" / "issue-12.md", LEDGER % STEP),
                 "spec": (wt / ".tdd" / "issue-12-spec.md", "# spec\n"),
                 "red-half": (wt / ".tdd" / "issue-12-red-half", RED_HALF % STEP),
                 "step-start": (wt / ".tdd" / "issue-12-step-start", "step=%s\nsha=%s\n" % (STEP, STEP_START)),
                 "reason": (wt / ".tdd" / "verify-green.reason", REASON),
                 "revised": (wt / ".tdd" / "revise-green-1.out", "the revise-green-1 report\n"),
                 "revised-2": (wt / ".tdd" / "revise-green-2.out", "the revise-green-2 report\n")}
        for key, (path, text) in files.items():
            if key not in missing and not path.exists():
                path.write_text(text)
        fake = fake or Fake(answers)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(module, list(argv), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


def _short(args):
    return tuple(os.path.basename(a) if a.endswith(".sh") else a for a in args)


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


RED_REPORT = "TEST_PATH: tests/test_b.py\nTARGET_TEST: tests/test_b.py::test_two\nAGAINST_UNMODIFIED: FAILS\n" \
             "OUTCOME: REWRITTEN\n"
RED_VALUES = {"refresh": 0, "test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}


def _red(revise):
    """The files a rejected red leaves: red-half's rejected record, the reports and the reason."""
    (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-red", "values": RED_VALUES, "step": STEP}))
    for name in ("develop-red.out", "revise-red-1.out"):
        (revise.wt / ".tdd" / name).write_text("the %s report\n" % name)
    (revise.wt / ".tdd" / "verify-red.reason").write_text(REASON)


def _covered(revise):
    """The worktree's test files defining the cases the HOLDS reports' COVERING_TESTS: lines name."""
    (revise.wt / "tests").mkdir()
    (revise.wt / "tests" / "test_b.py").write_text("def test_two():\n    pass\n")
    (revise.wt / "tests" / "test_c.py").write_text("def test_three():\n    pass\n")
    (revise.wt / "tests" / "b.test.ts").write_text("describe('GET /b', () => {\n  it('answers two', () => {});\n});\n")


def test_red_restores_production_gates_the_prediction_and_on_pass_records_and_resaves_red_halfs_wait(revise):
    """PRD 038.9 criteria 1, 4, 5: REVISE.md sub-steps 3-5 for red, red-half's record not needed. The test checked,
    recorded and saved is RED_REPORT's tests/test_b.py, which develop-red.out and the revise report both name."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    names = fake.names()
    assert code == 0, out
    assert fake.call("restore-production.sh")[1] == ("tests/test_b.py",)
    assert names.index("restore-production.sh") < names.index("detach-leaf.sh")
    gate = fake.call("red-divergence.sh")
    assert (gate[1], gate[4]["stdin"], gate[4]["out"]) == (
        (".tdd/red-prediction.md", ".tdd/red-run-output.txt"), "the revise-red-1.out report\n",
        ".tdd/verify-red.reason")
    assert fake.launched() == ["revise-red-1", "verdict-red"]
    verdict = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert _short(verdict[1])[-4:] == ("red", ".tdd/issue-12-spec.md", "tests/test_b.py", "tests/test_b.py::test_two")
    tail = [(c[0], c[1]) for c in fake.calls[names.index("wait-leaf.sh", names.index("red-divergence.sh")) + 1:]]
    assert tail == [("tests-frozen.sh", ("record", "--step", STEP, "--red-case", "tests/test_b.py::test_two",
                                         "tests/test_b.py")),
                    ("red-setup.sh", ("record", "12")), ("comment.sh", ("12", "verify-revised", "red"))]
    assert fake.call("red-setup.sh")[4]["stdin"] == "the revise-red-1.out report\n"
    assert [c[4]["stdin"] for c in fake.calls if c[0] == "extract-result.sh"][0] == "the develop-red.out report\n"
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["at"], record["values"]) == ("verdict-red", {
        **RED_VALUES, "test_path": "tests/test_b.py", "target_test": "tests/test_b.py::test_two", "revised": True})
    assert not (revise.wt / ".tdd" / "issue-12-red-half-rejected-wait").exists()


def test_4692_a_revised_red_reporting_against_unmodified_passes_with_a_why_re_verifies_as_pin_with_no_divergence_gate(revise):
    """REVISE.md sub-steps 4-5: `AGAINST_UNMODIFIED: PASSES — <why>` is a pin, so verdict-pin, never verdict-red."""
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS",
                                "AGAINST_UNMODIFIED: PASSES — the case passes on the unmodified tree")
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin"], err
    assert "red-divergence.sh" not in fake.names()
    assert code == 0, err
    verdict = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")
    words = list(verdict[1])
    assert words[words.index("pin") + 1:words.index("pin") + 2] == [".tdd/issue-12-spec.md"], words


@pytest.mark.parametrize("at_base", [0, 1, 2])
def test_6441_a_plain_steps_revised_red_reporting_passes_runs_fails_at_base_on_the_revised_case_then_verify_pin(
        revise, at_base):
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("fails-at-base.sh", None): (at_base, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    seen = [(c[0], c[1], c[2]) if c[0] == "fails-at-base.sh" else c[1][1]
            for c in fake.calls if c[0] in ("fails-at-base.sh", "detach-leaf.sh")]
    assert seen == ["revise-red-1", ("fails-at-base.sh", ("12", "tests/test_b.py::test_two"), str(revise.wt)),
                    "verdict-pin"], (code, out, err)
    assert code == 0, err


def test_6739_a_plain_steps_revised_red_reporting_passes_records_no_frozen_test_past_its_verify_pin_pass(revise):
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [(c[0], c[1]) for c in fake.calls
            if c[0] == "red-setup.sh" or c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == [
        ("red-setup.sh", ("record", "12"))]


def test_6739_a_replaces_case_steps_revised_red_reporting_passes_records_its_replacement_case_past_the_pin(revise):
    step = "port it: replaces 'case one' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧"
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == [
        ("record", "--step", step, "--red-case", "tests/test_b.py::test_two", "tests/test_b.py")]


def test_6441_with_pin_switched_off_a_plain_steps_revised_passes_still_runs_fails_at_base_on_the_revised_case(revise):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12-skip-verify").write_text("pin\n")
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", "tests/test_b.py::test_two")], (out, err)


def test_6441_a_plain_steps_revised_passes_with_a_bare_target_test_hands_fails_at_base_the_full_case_id(revise):
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES").replace(
        "tests/test_b.py::test_two", "test_two")
    code, out, err, fake = revise(fake=Fake(report=report, revised=report), argv=("12", "red"), missing=("red-half",))

    assert [c[1] for c in fake.calls if c[0] == "fails-at-base.sh"] == [("12", "tests/test_b.py::test_two")], (out, err)


@pytest.mark.parametrize("step", [
    "port it: replaces 'case one' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 2⟧",
    "repair the red check ⟦ci-repair⟧ ⟦criterion 2⟧"])
def test_6441_a_replaces_case_or_ci_repair_steps_revised_red_reporting_passes_launches_verify_pin_without_fails_at_base(
        revise, step):
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))

    assert ("fails-at-base.sh" in fake.names(), fake.launched(), code) == (
        False, ["revise-red-1", "verdict-pin"], 0), (out, err)


def test_6323_a_replacement_steps_revised_red_reporting_passes_spends_the_attempt_and_launches_the_next_never_verify_pin(
        revise):
    step = "one thing works ⟦replacement⟧ ⟦criterion 1⟧"
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "revise-red-2"], (code, out, err)
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    assert reason.startswith("REASON:") and "⟦replacement⟧" in reason, reason


def test_6660_a_red_green_branch_repair_steps_revised_red_reporting_passes_spends_the_attempt_and_launches_no_verdict_pin(
        revise):
    step = "fix what verify-branch rejected: a blank line is skipped ⟦branch-repair⟧"
    _red(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "revise-red-2"], (code, out, err)
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    assert reason.startswith("REASON:") and "⟦branch-repair⟧" in reason, reason


def test_6323_a_replacement_steps_revised_holds_naming_an_unadded_case_spends_the_attempt_and_launches_the_next(
        revise):
    step = "one thing works ⟦replacement⟧ ⟦criterion 1⟧"
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text(LEDGER % step)
    (revise.wt / ".tdd" / "issue-12-step-start").write_text("step=%s\nsha=%s\n" % (step, STEP_START))
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"]), (out, err)
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    assert reason.startswith("REASON:") and "tests/test_b.py::test_two" in reason, reason


def test_6323_a_replacement_steps_revised_holds_naming_only_earlier_replacement_steps_cases_re_verifies_as_pin_over_them(
        revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    earlier = "the component reads a line ⟦replacement⟧"
    step = "one thing works ⟦replacement⟧ ⟦criterion 1⟧"
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s\n- [ ] %s\n" % (earlier, step))
    (revise.wt / ".tdd" / "issue-12-step-start").write_text("step=%s\nsha=%s\n" % (step, STEP_START))
    added = {"tests/test_b.py": "test_two", "tests/test_c.py": "test_three"}
    monkeypatch.setattr(case_history, "step_commits", lambda text, issue: {"a1"} if text == earlier else set())
    monkeypatch.setattr(case_history, "cases_at", lambda rev, path: {added[path]: ""} if rev == "a1" else {})
    covering = ["tests/test_b.py::test_two", "tests/test_c.py::test_three"]
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\nOUTCOME: REWRITTEN\n" % " | ".join(covering)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, "tests/test_b.py\ntests/test_c.py\n")},
                                            report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin"], (code, out, err)
    words = list(next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", *covering]
    assert (revise.wt / ".tdd" / "verify-red.reason").read_text() == REASON


def _missing_reroute(revise, own_against, added="TARGET_TEST: tests/test_c.py::test_added\nAGAINST_UNMODIFIED: PASSES\n",
                     events=({"kind": "missing", "case": "the widget rounds down"},)):
    """A step whose own Red reported <own_against> and whose `missing` reroute added a case reporting <added>, its
    `reroute` <events> naming the step."""
    (revise.wt / ".tdd" / "develop-red.out").write_text(
        "TEST_PATH: tests/test_a.py\nTARGET_TEST: tests/test_a.py::test_one\nAGAINST_UNMODIFIED: %s\n" % own_against)
    (revise.wt / ".tdd" / "develop-red-missing.out").write_text("TEST_PATH: tests/test_c.py\n" + added)
    (revise.wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps({"event": "reroute", "actor": "conductor", "step": STEP, **e}) + "\n" for e in events))


def _revised_pin(revise):
    """revise red whose revised report PASSES: (code, err, verdict-pin's words or None)."""
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake(report=report), argv=("12", "red"), missing=("red-half",))
    verdict = next((c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin"), None)
    return code, err, (None if verdict is None else list(verdict[1]))



def test_5042_a_revised_pin_on_a_pin_step_with_a_missing_reroute_keeps_its_own_case_and_passes_no_missing_test(revise):
    """#3324: on a pin step (its own Red PASSES) the pin judges the step's own case against the step's criterion, so a
    `missing` reroute adds no --missing-test, whose behaviour that case does not assert."""
    _red(revise)
    _missing_reroute(revise, "PASSES")
    code, err, words = _revised_pin(revise)

    assert "--missing-test" not in words, words
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/test_b.py::test_two"], (code, err)



def test_4770_a_revised_red_reporting_holds_re_verifies_as_pin_over_its_covering_tests_with_no_restore(revise):
    """PRD 044.2, #4907: a revised red whose report says `AGAINST_UNMODIFIED: HOLDS` is re-verified as a pin over the
    tracked ids its `COVERING_TESTS:` line names, each its own argument with its spaces; no restore-production.sh
    after the revise leaf, and no TEST_PATH: of that report (a revise red report never carries one)."""
    _red(revise)
    _covered(revise)
    first = revise(fake=Fake({("wait-leaf.sh", "revise-red-1"): (3, "")}, report=RED_REPORT),
                   argv=("12", "red"), missing=("red-half",))[0]
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: HOLDS") \
        + "COVERING_TESTS: tests/b.test.ts::GET /b > answers two | tests/test_c.py::test_three\n"
    tracked = "tests/b.test.ts\ntests/test_c.py\nveri/thing.py\n"
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, tracked),
                                             ("wait-leaf.sh", "verdict-pin"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert (first, fake.launched()) == (3, ["verdict-pin"]), (code, out, err)
    assert "restore-production.sh" not in fake.names()
    words = list(fake.call("detach-leaf.sh")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/b.test.ts::GET /b > answers two",
                                              "tests/test_c.py::test_three"]


HOLDS_REPORT = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: tests/test_b.py::test_two\nOUTCOME: REWRITTEN\n"
HOLDS_TRACKED = "tests/test_b.py\nveri/thing.py\n"


def test_4770_a_holds_steps_red_revise_after_its_verify_pin_reject_restores_nothing_and_launches_the_next_attempt(
        revise):
    """PRD 044.2: a step whose own develop-red.out says `AGAINST_UNMODIFIED: HOLDS` names no TEST_PATH:, so its red
    revise restores no production file at any attempt, and a verify-pin REJECT launches attempt 2 on REVISE_BUDGET."""
    _red(revise)
    _covered(revise)
    (revise.wt / ".tdd" / "verify-pin.reason").write_text("VERDICT: REJECT\nthe covering ids miss the criterion\n")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("wait-leaf.sh", "verdict-pin"): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "verdict-pin", "revise-red-2"]), (out, err)
    assert "restore-production.sh" not in fake.names()


def test_4770_a_holds_steps_red_revise_whose_verify_pin_passes_records_the_pass_with_no_test_path(revise):
    """PRD 044.2: a HOLDS step's red revise wrote no test, so its verify-pin PASS is recorded with no TEST_PATH: the
    verify-revised comment posted and red-half's wait re-saved at verdict-pin, exit 0."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, (out, err)
    assert ("comment.sh", ("12", "verify-revised", "red")) in [(c[0], c[1]) for c in fake.calls]
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["at"], record["values"]["revised"]) == ("verdict-pin", True)


def test_4779_a_revised_holds_runs_the_holds_step_gate_on_the_steps_start_before_verify_pin(revise):
    """CY425, PRD 044 D9: a revised red answering HOLDS goes through holds-step.sh, the same empty-diff gate a first-try
    HOLDS does, over the step's start and its COVERING_TESTS: ids, before verdict-pin."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    gate = fake.call("holds-step.sh")
    assert gate[1] == ("12", STEP_START, "tests/test_b.py::test_two")
    assert fake.names().index("holds-step.sh") < [c[1][1] if c[0] == "detach-leaf.sh" else None
                                                  for c in fake.calls].index("verdict-pin")


def test_4779_a_revised_holds_whose_worktree_differs_from_its_launch_head_stops_with_exit_2_and_no_verify_pin(revise):
    """CY425: holds-step.sh exit 2 (the revise leaf edited a file, or a case never ran) bails: no verdict-pin, so a
    production edit is never retired uncommitted on verify-pin's word."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("holds-step.sh", None): (2, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (2, ["revise-red-1"]), (out, err)
    assert "holds-step.sh" in out.splitlines()[-1]


def test_4779_a_revised_holds_whose_covering_case_fails_spends_the_attempt_and_launches_the_next(revise):
    """CY425: holds-step.sh exit 1 (a named case fails) is a REJECT spending the attempt, its reason the failing gate:
    no verdict-pin, attempt 2 launched on REVISE_BUDGET."""
    _red(revise)
    _covered(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("holds-step.sh", None): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"]), (out, err)
    assert "holds-step.sh" in (revise.wt / ".tdd" / "verify-red-2.reason").read_text()


@pytest.mark.parametrize("record", [None, "step=an earlier step\nsha=%s\n" % STEP_START, "step=%s\nsha=\n" % STEP])
def test_4779_a_revised_holds_with_no_step_start_recorded_for_its_step_stops_with_exit_2_running_no_gate(revise, record):
    """CY425: with no start recorded for this step (no file, another step's, or no sha) there is nothing to gate
    against: exit 2, holds-step.sh never run with an empty or stale start and no verdict-pin."""
    _red(revise)
    if record is not None:
        (revise.wt / ".tdd" / "issue-12-step-start").write_text(record)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT),
                                  argv=("12", "red"), missing=("red-half", "step-start"))

    assert (code, fake.launched()) == (2, ["revise-red-1"]), (out, err)
    assert "holds-step.sh" not in fake.names()


HOLDS_THEN_WRITTEN = "TEST_PATH: tests/test_n.py\nTARGET_TEST: tests/test_n.py::test_new\n" \
                     "AGAINST_UNMODIFIED: PASSES\nOUTCOME: REWRITTEN\n"


def test_4779_a_holds_steps_red_revise_that_writes_a_passing_test_re_verifies_as_pin_over_that_test(
        revise):
    """PIN.md PN15: a HOLDS step's verify-pin REJECT sends a revise leaf that may write a test instead; its develop-red.out
    names no TEST_PATH:, so the test is the revise report's TEST_PATH: and TARGET_TEST:, re-verified as pin over that one
    id and saved as the step's Red case."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT,
                                            revised=HOLDS_THEN_WRITTEN),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    words = list(next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/test_n.py::test_new"]
    record = json.loads((revise.wt / ".tdd" / "issue-12-red-half-wait").read_text())
    assert (record["values"]["test_path"], record["values"]["target_test"]) == (
        "tests/test_n.py", "tests/test_n.py::test_new")


def test_4779_a_holds_steps_red_revise_that_writes_a_failing_test_re_verifies_as_red_over_that_test(revise):
    """PIN.md PN15: a revise leaf answering a HOLDS step's verify-pin REJECT with a test that FAILS is re-verified as red
    over the revise report's TEST_PATH: and TARGET_TEST:, the prediction gated first."""
    _red(revise)
    written = HOLDS_THEN_WRITTEN.replace("AGAINST_UNMODIFIED: PASSES", "AGAINST_UNMODIFIED: FAILS")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED), ("red-divergence.sh", None): (3, "")},
                                            report=HOLDS_REPORT, revised=written),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-red"]), (out, err)
    verdict = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-red")
    assert _short(verdict[1])[-4:] == ("red", ".tdd/issue-12-spec.md", "tests/test_n.py", "tests/test_n.py::test_new")


def test_4779_a_holds_steps_red_revise_that_writes_a_test_but_names_no_test_path_stops_with_exit_2(revise):
    """A HOLDS step's revise report answering PASSES or FAILS with no TEST_PATH: names no test to verify: revise stops
    with exit 2 naming the missing line, launching no verifier."""
    _red(revise)
    written = HOLDS_THEN_WRITTEN.replace("TEST_PATH: tests/test_n.py\n", "")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT,
                                            revised=written),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (2, ["revise-red-1"]), (out, err)
    assert "TEST_PATH" in out.splitlines()[-1]


def test_6441_a_red_revise_that_deletes_the_added_test_and_holds_an_existing_case_passes_pin_and_records_no_frozen_test(
        revise):
    """A verify-pin REJECT naming an existing case: the revise leaf deletes the step's added test and reports HOLDS with
    that case, so the verify-pin PASS finds no added test to freeze."""
    _red(revise)
    _covered(revise)
    (revise.wt / "tests" / "test_b.py").unlink()
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    held = HOLDS_REPORT.replace("tests/test_b.py::test_two", "tests/test_c.py::test_three")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, "tests/test_c.py\n")}, report=added,
                                            revised=held),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)
    assert [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",)] == []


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


def test_4770_a_revised_red_whose_covering_tests_name_an_untracked_path_stops_with_exit_2(revise):
    """PRD 044.2: a revised red's `COVERING_TESTS:` id whose path `git ls-files` does not list is refused by
    covering_tests, and revise stops with exit 2 naming it, launching no verdict-pin."""
    _red(revise)
    report = HOLDS_REPORT.replace("tests/test_b.py::test_two", "tests/test_z.py::test_nine")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, out.splitlines()[-1]) == (2, "stopped at 4 COVERING_TESTS: tests/test_z.py is not tracked"), err
    assert "verdict-pin" not in fake.launched()


def test_4692_a_revised_red_reporting_against_unmodified_fails_with_a_why_still_gates_and_re_verifies_as_red(revise):
    """`AGAINST_UNMODIFIED: FAILS — <why>` stays a red: red-divergence.sh, then verdict-red, never verdict-pin."""
    _red(revise)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS",
                                "AGAINST_UNMODIFIED: FAILS — the case fails on the unmodified tree")
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert "red-divergence.sh" in fake.names(), err
    assert fake.launched() == ["revise-red-1", "verdict-red"], err


def test_6441_a_revised_red_reporting_holds_with_a_why_gates_through_holds_step_then_verify_pin_with_no_divergence_gate(
        revise):
    """`AGAINST_UNMODIFIED: HOLDS — <why>`, as develop-revise.md writes it, takes the bare HOLDS's route."""
    _red(revise)
    _covered(revise)
    added = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    held = HOLDS_REPORT.replace("AGAINST_UNMODIFIED: HOLDS",
                                "AGAINST_UNMODIFIED: HOLDS — an existing case already makes the check")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED),
                                             ("red-divergence.sh", None): (3, "")}, report=added, revised=held),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin"], (code, out, err)
    assert "red-divergence.sh" not in fake.names()
    assert fake.call("holds-step.sh")[1] == ("12", STEP_START, "tests/test_b.py::test_two")
    words = list(next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-pin")[1])
    assert words[words.index("pin") + 1:] == [".tdd/issue-12-spec.md", "tests/test_b.py::test_two"]
    assert code == 0, err


def test_6441_a_revised_holds_with_a_why_on_a_step_that_wrote_no_test_needs_no_test_path_or_target_test(revise):
    _red(revise)
    _covered(revise)
    held = HOLDS_REPORT.replace("AGAINST_UNMODIFIED: HOLDS",
                                "AGAINST_UNMODIFIED: HOLDS — an existing case already makes the check")
    code, out, err, fake = revise(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=HOLDS_REPORT,
                                            revised=held),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (0, ["revise-red-1", "verdict-pin"]), (out, err)


@pytest.mark.parametrize("gate", [0, 1, 2])
def test_a_red_prediction_gate_exit_0_1_or_2_spends_the_attempt_without_a_verifier(revise, gate):
    """PRD 038.9 criterion 4: REVISE.md sub-step 4; only exit 3 (matched) re-verifies."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (gate, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"])
    reason = (revise.wt / ".tdd" / "verify-red.reason").read_text()
    if gate == 1:
        assert reason == "REASON: prediction not written before the run\n"
    if gate == 2:
        assert reason == "REASON: the revised red carries no readable PREDICTION: line\n"


@pytest.mark.parametrize("phase, line", [("green", "OUTCOME: IMPOSSIBLE"), ("red", "OUTCOME: IMPOSSIBLE"),
                                         ("green", "WRONG_TEST: the test asserts x"),
                                         ("green", "SUPERSEDED: tests/test_c.py::test_c")])
def test_it_stops_with_exit_1_naming_the_report_line_that_routes_the_revise_elsewhere(revise, phase, line):
    """PRD 038.9 criterion 7 (RVS7): those answers are the conductor's routes, never another attempt or verifier."""
    _red(revise)
    report = (RED_REPORT if phase == "red" else "OUTCOME: REWRITTEN\nAGAINST_UNMODIFIED: N/A\n") + line + "\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", phase))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 " + line)
    assert fake.launched() == ["revise-%s-1" % phase]


GREEN_SHA = "c" * 40
REF_VALUES = {"green_sha": GREEN_SHA, "budget": 3, "touched": "src/a.py", "test_path": "tests/test_a.py",
              "ran": True, "count": 1, "stopped": "nothing-left", "candidates": [], "flags": []}


def _refactor(revise):
    """The files a rejected refactor leaves: the step refactor-pending, refactor-half's rejected record, the report
    and the reason."""
    (revise.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] %s ⟂ refactor pending\n"
                                                    "- [ ] two ⟦criterion 2⟧\n" % STEP)
    (revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait").write_text(
        json.dumps({"conductor": None, "at": "verdict-refactor", "values": REF_VALUES, "step": STEP}))
    (revise.wt / ".tdd" / "revise-refactor-1.out").write_text("the revise-refactor-1 report\n")
    (revise.wt / ".tdd" / "verify-refactor.reason").write_text(REASON)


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


@pytest.mark.parametrize("gate, marked", [(0, True), (1, False), (2, True)])
def test_a_diverged_or_unreadable_red_prediction_writes_the_mark_and_preserves_the_attempt_best_effort(
        revise, gate, marked):
    """PRD 038.9 RVS4: REVISE.md sub-step 4's exit 0 or 2 (a PREDICTION: DIVERGED report gates 0) is marked
    `prediction-diverged` and its tree preserved; preserve-attempt.sh's failure goes on."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (gate, ""),
                                             ("preserve-attempt.sh", None): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    marks = [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("prediction-diverged",)]
    preserved = [c[1] for c in fake.calls if c[0] == "preserve-attempt.sh"]
    assert (code, fake.launched()) == (3, ["revise-red-1", "revise-red-2"])
    assert (len(marks), preserved) == ((1, [("12", STEP, "revise-red", "1", "prediction-diverged")]) if marked
                                       else (0, []))
    if marked:
        assert (marks[0][1], marks[0][3]["VERI_ACTOR"], marks[0][3]["VERI_STEP"]) == (
            ("prediction-diverged",), "conductor", STEP)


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


def test_a_missing_refactor_half_rejected_record_is_exit_2_before_any_call_4433(revise):
    """Review of #4437: refactor's values live only in refactor-half's rejected record, so without it no answer can be
    had (2), never a designed stop (1)."""
    _refactor(revise)
    (revise.wt / ".tdd" / "issue-12-refactor-half-rejected-wait").unlink()
    code, out, err, fake = revise(argv=("12", "refactor"))

    assert (code, fake.launched()) == (2, [])
    assert out.splitlines()[-1] == "stopped at 1 no .tdd/issue-12-refactor-half-rejected-wait"


def test_a_tests_frozen_record_exit_2_on_a_revised_red_pass_is_exit_2_4433(revise):
    """Review of #4437 (RVS8): the record could not answer, so the PASS is not recorded and no comment posts."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""), ("tests-frozen.sh", "record"): (2, "")},
                                            report=RED_REPORT), argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (2, ["revise-red-1", "verdict-red"])
    record_at = next(i for i, c in enumerate(fake.calls) if c[0] == "tests-frozen.sh" and c[1][:1] == ("record",))
    assert "comment.sh" not in fake.names()[record_at:]
    assert not (revise.wt / ".tdd" / "issue-12-red-half-wait").exists()


def test_a_tests_frozen_record_exit_1_on_a_revised_red_pass_spends_the_attempt_with_its_stdout_the_reason_4433(revise):
    """Review of #4437 (REVISE.md sub-step 5): the step's own Red case is gone, a verify-red REJECT that spends
    REVISE_BUDGET, so attempt 2 launches on that reason."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""),
                                             ("tests-frozen.sh", "record"): (1, "tests/test_b.py::test_two gone\n"),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, fake.launched()) == (3, ["revise-red-1", "verdict-red", "revise-red-2"])
    assert (revise.wt / ".tdd" / "verify-red-2.reason").read_text() == "tests/test_b.py::test_two gone\n"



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


@pytest.mark.parametrize("setup_code", [2, 3])
def test_5140_a_red_setup_record_exit_2_or_3_still_records_the_revised_red_pass(revise, setup_code):
    """red-setup.sh record answers 2 or 3 when there is no setup to record; the PASS is recorded all the same."""
    _red(revise)
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""),
                                             ("red-setup.sh", "record"): (setup_code, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert code == 0, err
    assert fake.call("red-setup.sh")[1] == ("record", "12")
    assert fake.names()[-1] == "comment.sh"
    assert (revise.wt / ".tdd" / "issue-12-red-half-wait").exists()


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


DSTEP = "the prompt says so ⟦diff-checked⟧ ⟦criterion 1⟧"
STEP_BASE = "c" * 40
RENAMED = ("step renamed and changed test cases, so the step must be split: "
           "tests/test_a.py::test_old -> test_new\n")


def _diff_files(revise, reason=REASON, rejected=True, step=DSTEP):
    """A ⟦diff-checked⟧ step diff-step.sh rejected: its ledger, its reason and its rejected record."""
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(LEDGER % step)
    (tdd / "verify-diff.reason").write_text(reason)
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\nSUITE: ok\n")
    if rejected:
        (tdd / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
            {"conductor": None, "at": "verdict-diff", "step": step,
             "values": {"step_base": STEP_BASE, "leaf": "develop-diff"}}))


def test_4435_diff_attempt_1_launches_revise_diff_1_from_the_diff_reason_with_no_red_half_record(revise):
    """DST7: the diff phase joins revise.sh (S10); a diff step has no Red, so no red-half record is read."""
    _diff_files(revise)
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-diff-1"), err
    assert fake.call("build-develop-prompt.sh")[1] == ("revise", "diff", ".tdd/issue-12-spec.md", DSTEP, "make unit",
                                                       ".tdd/verify-diff.reason", "make unit")
    assert fake.launched() == ["revise-diff-1"]
    assert (revise.wt / ".tdd" / "verify-diff-1.reason").read_text() == REASON


def test_4435_diff_after_its_leaf_it_runs_no_cost_check_and_re_verifies_against_the_original_step_base(revise):
    """DST7: suite-reported.sh and diff-leaf-deviation.sh for revise-diff-<k>, then verdict-diff on the step base the
    rejection was about; no step-cost line, no prediction check."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  answers={("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-diff"), err
    names = fake.names()
    assert not {"step-cost.sh", "red-divergence.sh", "tests-frozen.sh"} & set(names)
    assert [(c[0], c[1]) for c in fake.calls if c[0] in ("suite-reported.sh", "diff-leaf-deviation.sh")] == [
        ("suite-reported.sh", ("revise-diff-1",)),
        ("diff-leaf-deviation.sh", ("revise-diff-1", STEP_BASE, ".tdd/issue-12.md"))]
    launch = fake.call("detach-leaf.sh")
    assert _short(launch[1]) == ("supervise.sh", "verdict-diff", "run-verdict.sh", "--step", DSTEP, "--fast-cmd",
                                 "make unit", "--branch-base", BRANCH_BASE, "diff", ".tdd/issue-12-spec.md",
                                 STEP_BASE)


def test_4435_diff_a_revised_pass_re_saves_diff_steps_wait_naming_the_revise_leaf(revise):
    """DST7, S15: diff-step.sh called again goes on from its verdict to the flip check and the tick,
    reading the FLIP: line of the revise leaf that made the last commit."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))

    assert code == 0, err
    record = json.loads((revise.wt / ".tdd" / "issue-12-diff-step-wait").read_text())
    assert (record["at"], record["values"]["step_base"], record["values"]["leaf"]) == (
        "verdict-diff", STEP_BASE, "revise-diff-1")
    assert not (revise.wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert fake.call("comment.sh", "12")[1] == ("12", "verify-revised", "diff")


def test_4435_diff_a_reject_naming_a_case_renamed_and_changed_stops_exit_1_with_no_leaf(revise):
    """DST7, #2594: the plan split is the conductor's, so no revise leaf runs and no attempt is spent."""
    _diff_files(revise, reason=RENAMED)
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))

    assert code == 1, err
    assert (fake.launched(), [c for c in fake.calls if c[0] == "event.sh"]) == ([], [])
    assert "renamed and changed" in out.splitlines()[-1]


def test_4435_diff_with_no_rejected_record_is_exit_2(revise):
    _diff_files(revise, rejected=False)
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))

    assert (code, fake.launched()) == (2, [])
    assert out.splitlines()[-1] == "stopped at 1 no .tdd/issue-12-diff-step-rejected-wait"


def test_4435_diff_a_revise_report_of_outcome_impossible_stops_exit_1_before_any_check_or_re_verify(revise):
    """DST7: the diff phase's route, as refactor's: the leaf says the step cannot be met as stated."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  fake=Fake(report="OUTCOME: IMPOSSIBLE\n"))

    assert code == 1, err
    assert out.splitlines()[-1] == "stopped at 3 OUTCOME: IMPOSSIBLE"
    assert (fake.launched(), "suite-reported.sh" in fake.names()) == ([], False)


WHY = "OUTCOME: IMPOSSIBLE — the step asks for two behaviours"


def _phase(revise, phase):
    """The files a REJECT of <phase> leaves; the fixture's keyword arguments for its call."""
    if phase == "red":
        _red(revise)
    elif phase == "refactor":
        _refactor(revise)
    elif phase == "diff":
        _diff_files(revise)
        return {"missing": ("red-half",)}
    return {}


@pytest.mark.parametrize("phase", ["red", "green", "refactor", "diff"])
@pytest.mark.parametrize("line", ["OUTCOME: IMPOSSIBLE", WHY])
def test_4435_both_forms_of_outcome_impossible_the_revise_prompts_ask_for_stop_every_phase_exit_1(revise, phase, line):
    """`OUTCOME: REWRITTEN | IMPOSSIBLE — <why>` (develop-revise.md, develop-revise-diff.md) is routed, as is the bare
    `OUTCOME: IMPOSSIBLE` develop-revise.md asks for with a MISSING_TEST: line: neither is another attempt."""
    kw = _phase(revise, phase)
    report = (RED_REPORT if phase == "red" else "OUTCOME: REWRITTEN\n") + line + "\n"
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=report),
                                  argv=("12", phase), **kw)

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 " + line), err
    assert fake.launched() == ["revise-%s-1" % phase]


@pytest.mark.parametrize("line", ["OUTCOME: IMPOSSIBLE—no spaces round the dash", "OUTCOME: IMPOSSIBLEX",
                                  "OUTCOME: REWRITTEN — IMPOSSIBLE was not the answer"])
def test_4435_an_outcome_line_of_neither_form_routes_nothing(revise, line):
    """The match is the prompts' two forms exactly, no looser."""
    code, out, err, fake = revise(fake=Fake(report="OUTCOME: REWRITTEN\n" + line + "\n"))

    assert not out.splitlines()[-1].startswith("stopped at 3"), out
    assert "verdict-green" in fake.launched()


def test_4435_diff_a_one_commit_revise_leaf_deviation_exit_3_goes_on_to_the_re_verify(revise):
    """diff-leaf-deviation.sh exit 3 (the one-commit flow) is the normal case, never a stop."""
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), answers={
        ("diff-leaf-deviation.sh", None): (3, ""), ("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, out.splitlines()[-1], fake.launched()) == (3, "waiting on verdict-diff", ["verdict-diff"]), err


def test_6574_diff_the_revised_caller_breaks_run_in_slices_and_the_next_call_only_waits_on_them(revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    _diff_files(revise)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (tdd / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": step,
         "values": {"step_base": STEP_BASE, "leaf": "develop-diff"}}))
    (revise.wt / "app.py").write_text("one = strip(a)\n")
    (tdd / "revise-diff-1.out").write_text(
        "OUTCOME: REWRITTEN\nCALLER_BREAK: app.py | strip(a) | strip(z)\nSUITE: make unit 1 passed\n")
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    answers = {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n"),
               ("detach-command.sh", "wait"): (3, "")}
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})

    second = revise(argv=("12", "diff"), missing=("red-half",), answers=answers)
    third = revise(argv=("12", "diff"), missing=("red-half",), answers=answers)

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (second, third)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1])[:3] for c in second[3].calls if c[0] == "detach-command.sh"]
    assert started == [("start", "caller-breaks", "break-check.sh"), ("wait", "caller-breaks")]
    assert [(c[0], c[1][:2]) for c in third[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]
    assert second[3].launched() == third[3].launched() == []
    record = json.loads((tdd / "issue-12-revise-wait").read_text())
    assert (record["at"], record["values"]["k"]) == ("caller-breaks", 1)


def test_6574_diff_a_revised_caller_break_row_with_no_answer_stops_with_exit_2_and_launches_no_leaf(
        revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    _diff_files(revise)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (tdd / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": step,
         "values": {"step_base": STEP_BASE, "leaf": "develop-diff"}}))
    (revise.wt / "app.py").write_text("one = strip(a)\n")
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\n%s\nSUITE: make unit 1 passed\n" % row)
    (tdd / "caller-breaks.out").write_text("%s: no-answer\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})

    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), answers={
        ("git", "rev-list"): (0, STEP_BASE + "\n"), ("detach-command.sh", "wait"): (1, "2\n"),
        ("wait-leaf.sh", "verdict-diff"): (3, ""), ("wait-leaf.sh", "revise-diff-2"): (3, "")})

    assert (code, fake.launched()) == (2, []), (out, err)


def test_4435_an_outcome_impossible_line_with_no_dash_routes_nothing(revise):
    code, out, err, fake = revise(fake=Fake(report="OUTCOME: REWRITTEN\nOUTCOME: IMPOSSIBLE foo\n"))

    assert not out.splitlines()[-1].startswith("stopped at 3"), out
    assert "verdict-green" in fake.launched()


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


@pytest.mark.parametrize("phase", ["red", "green", "refactor"])
def test_4500_with_no_veri_issue_exported_it_builds_the_revise_prompt_with_the_runs_issue_and_step_and_launches(
        revise, phase):
    """build-develop-prompt.sh refuses a revise prompt without VERI_ISSUE, so revise.sh hands it VERI_ISSUE=<n> and
    VERI_STEP, as its leaf launch does, rather than relying on the caller's environment."""
    _phase(revise, phase)
    report = RED_REPORT if phase == "red" else "OUTCOME: REWRITTEN\n"
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "revise-%s-1" % phase): (3, "")}, report=report),
                                  argv=("12", phase))

    env = fake.call("build-develop-prompt.sh")[3] or {}
    assert (env.get("VERI_ISSUE"), env.get("VERI_STEP")) == ("12", STEP)
    assert fake.launched() == ["revise-%s-1" % phase]
    assert code == 3, err


def test_4547_a_missing_reason_file_exits_2_naming_it_with_no_traceback(revise):
    """#4547 criterion 3: revise without `.tdd/verify-green.reason` is a refusal naming the file, not a FileNotFoundError."""
    code, out, err, fake = revise(missing=("reason",))

    assert code == 2
    assert "verify-green.reason" in err
    assert "Traceback" not in err


def test_4732_a_step_split_of_the_step_with_no_step_added_after_it_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    split = {"event": "step-split", "anchor": STEP, "text": STEP, "added": "1"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), split)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_4732_a_step_split_that_replaced_a_different_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    other = "another step ⟦criterion 9⟧"
    split = {"event": "step-split", "anchor": other, "text": other, "added": "1"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), split)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_5472_revise_marks_recorded_before_an_add_ledger_step_insertion_of_the_same_step_do_not_count_toward_spent(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "add-ledger-step", "step": "- [ ] one thing works ⟦added⟧ ⟦criterion 1⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), dict(mark, attempt="3"), added)))

    assert module.spent(str(tmp_path), STEP, "green") == 0


def test_5472_an_add_ledger_step_insertion_of_a_different_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "add-ledger-step", "step": "- [ ] another step ⟦added⟧ ⟦criterion 9⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), dict(mark, attempt="3"), added)))

    assert module.spent(str(tmp_path), STEP, "green") == 3


def test_5472_a_conductor_step_added_anchor_mark_for_the_same_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "conductor", "step": "- [ ] one thing works ⟦added⟧ ⟦criterion 1⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), dict(mark, attempt="3"), added)))

    assert module.spent(str(tmp_path), STEP, "green") == 3


def test_5472_conductor_green_revise_marks_after_an_add_ledger_step_insertion_of_the_same_step_count_again_toward_spent(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    added = {"event": "step-added", "actor": "add-ledger-step", "step": "- [ ] one thing works ⟦added⟧ ⟦criterion 1⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), added, mark, dict(mark, attempt="2"))))

    assert module.spent(str(tmp_path), STEP, "green") == 2


class Compares(Fake):
    """A Fake whose same-reject.sh compares its two reason files' text as they stand at the call: 0 same, 1 not."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) == "same-reject.sh":
            self.calls.append(("same-reject.sh", args, cwd, env, kw))
            self.compared = []
            for path in args:
                with open(os.path.join(cwd, path)) as f:
                    self.compared.append(f.read())
            return (0 if self.compared[0] == self.compared[1] else 1), "", ""
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)


def test_4735_after_a_pin_reject_attempt_2_compares_the_prior_red_reason_with_the_pins_and_launches(revise):
    """A red revise re-checked as a pin and REJECTed: same-reject.sh sees the pin verifier's reason, not the stale red
    one, so a pin reason unlike the prior red reason is no same reject and revise-red-2 is launched."""
    _red(revise)
    pin_reason = "VERDICT: REJECT\nthe case pins behaviour the tree already has\n"
    (revise.wt / ".tdd" / "verify-pin.reason").write_text(pin_reason)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Compares({("wait-leaf.sh", "verdict-pin"): (1, ""),
                                                 ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin", "revise-red-2"], (code, out, err)
    assert fake.compared == [REASON, pin_reason]


def test_4770_a_red_revises_verify_pin_reject_launches_the_next_red_revise_comparing_the_pin_reason_with_no_route(
        revise):
    """PRD 044.2: a red revise's verify-pin REJECT goes straight to attempt k+1 on REVISE_BUDGET, the pin's reason
    copied to `.tdd/verify-red.reason` as the prior reason, and no route script is called."""
    _red(revise)
    pin_reason = "VERDICT: REJECT\nthe pinned case misses the criterion\n"
    (revise.wt / ".tdd" / "verify-pin.reason").write_text(pin_reason)
    report = RED_REPORT.replace("AGAINST_UNMODIFIED: FAILS", "AGAINST_UNMODIFIED: PASSES")
    code, out, err, fake = revise(fake=Fake({("wait-leaf.sh", "verdict-pin"): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=report),
                                  argv=("12", "red"), missing=("red-half",))

    assert fake.launched() == ["revise-red-1", "verdict-pin", "revise-red-2"], (code, out, err)
    assert code == 3, out
    assert (revise.wt / ".tdd" / "verify-red.reason").read_text() == pin_reason
    route = "pin-reject" + "-route.sh"
    assert route not in fake.names()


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



class _Reverified(Fake):
    """A Fake whose verdict-green wait, like the re-verify it stands for, writes <reason> to `.tdd/verify-green.reason`."""

    def __init__(self, wt, reason, **kw):
        super().__init__(**kw)
        self.wt, self.reason = wt, reason

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "wait-leaf.sh" and args[:1] == ("verdict-green",):
            (self.wt / ".tdd" / "verify-green.reason").write_text(self.reason)
        return super().__call__(name, *args, **kw)


@pytest.mark.parametrize("reason, last, launched", [
    ("TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\nthe comment states the rationale\n",
     (1, "stopped at 5 TEST_TEXT: .tdd/verify-green.reason"), ["revise-green-1", "verdict-green"]),
    ("VERDICT: REJECT\nthe green still hardcodes the answer\n",
     (3, "waiting on revise-green-2"), ["revise-green-1", "verdict-green", "revise-green-2"])])
def test_4885_a_reverify_reject_carrying_test_text_stops_for_the_route_and_one_carrying_none_launches_k_plus_1(
        revise, reason, last, launched):
    """#4885: a revise-green attempt's re-verify REJECT whose reason names frozen test-file text is not Green's to
    fix, so no further attempt of REVISE_BUDGET is spent on it; run-step.sh routes it."""
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                                   ("wait-leaf.sh", "revise-green-2"): (3, "")})
    code, out, err, fake = revise(fake=fake)

    assert (code, out.splitlines()[-1]) == last, out + err
    assert fake.launched() == launched


def test_5593_a_reverify_reject_mixing_test_text_with_a_production_finding_launches_k_plus_1(revise):
    reason = ("TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\n"
              "src/app.py:12 hardcodes the answer\ntests/test_a.py:3 the comment states the rationale\n")
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                                   ("wait-leaf.sh", "revise-green-2"): (3, "")})
    code, out, err, fake = revise(fake=fake)

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2"), out + err
    assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2"]


def test_5346_a_reverify_reject_holding_only_a_missing_test_line_spends_the_attempt_and_launches_k_plus_1(revise):
    reason = "MISSING_TEST: tests/test_a.py::test_empty: empty input\nVERDICT: REJECT\nno case pins empty input\n"
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, ""),
                                                   ("wait-leaf.sh", "revise-green-2"): (3, "")})
    code, out, err, fake = revise(fake=fake)

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2"), out + err
    assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2"]
    assert [c[3]["VERI_ATTEMPT"] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)] == ["1", "2"]


def test_4970_after_a_test_text_stop_the_steps_next_reject_is_charged_attempt_2_not_a_budget_stop(
        revise, monkeypatch):
    """#4970: the TEST_TEXT: re-verify REJECT that stopped the loop spends no REVISE_BUDGET attempt, so the step's
    next green REJECT is attempt 2 of 2, launched, not a `revise-exhausted` stop."""
    monkeypatch.setenv("REVISE_BUDGET", "2")
    test_text = "TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\nthe comment states the rationale\n"
    first = _Reverified(revise.wt, test_text, answers={("wait-leaf.sh", "verdict-green"): (1, "")})
    code, out, err, first = revise(fake=first)
    assert code == 1, out + err
    (revise.wt / ".tdd" / "events.jsonl").write_text("".join(
        json.dumps({"event": "revise", "actor": c[3]["VERI_ACTOR"], "step": c[3]["VERI_STEP"],
                    "phase": c[3]["VERI_PHASE"], "attempt": c[3]["VERI_ATTEMPT"], "budget": "2"}) + "\n"
        for c in first.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)))
    (revise.wt / ".tdd" / "issue-12-revise-wait").unlink(missing_ok=True)
    (revise.wt / ".tdd" / "verify-green.reason").write_text(REASON)
    code, out, err, fake = revise(answers={("wait-leaf.sh", "revise-green-2"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-green-2"), out + err
    assert [c[3]["VERI_ATTEMPT"] for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)] == ["2"]


def test_4970_a_reverify_reject_carrying_no_missing_test_launches_k_plus_1_marks_revise_and_spends_revise_budget(
        revise, monkeypatch):
    """#4970: a revise-green attempt's re-verify REJECT with no `MISSING_TEST:` line is still Green's to revise:
    revise-green-2 is launched under its own `revise` mark, and past REVISE_BUDGET the loop stops at the budget."""
    monkeypatch.setenv("REVISE_BUDGET", "2")
    reason = "VERDICT: REJECT\nthe green still hardcodes the answer\n"
    fake = _Reverified(revise.wt, reason, answers={("wait-leaf.sh", "verdict-green"): (1, "")})
    code, out, err, fake = revise(fake=fake)

    assert fake.launched() == ["revise-green-1", "verdict-green", "revise-green-2", "verdict-green"], out + err
    assert [(c[1], c[3]["VERI_ATTEMPT"]) for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("revise",)] == [
        (("revise", "budget=2"), "1"), (("revise", "budget=2"), "2")]
    assert (code, out.splitlines()[-1]) == (1, "stopped at budget REVISE_BUDGET=2 attempts spent"), out + err


def test_4885_a_red_revise_reverify_reject_beside_a_stale_test_text_green_reason_launches_k_plus_1(revise):
    """#4885: after a test-text reroute `.tdd/verify-green.reason` still holds its `TEST_TEXT:` line while the red
    revise runs; only green's loop stops on it, so verify-red's REJECT spends attempt k+1."""
    _red(revise)
    (revise.wt / ".tdd" / "verify-green.reason").write_text("TEST_TEXT: tests/test_a.py:3\nVERDICT: REJECT\nstale\n")
    code, out, err, fake = revise(fake=Fake({("red-divergence.sh", None): (3, ""),
                                             ("wait-leaf.sh", "verdict-red"): (1, ""),
                                             ("wait-leaf.sh", "revise-red-2"): (3, "")}, report=RED_REPORT),
                                  argv=("12", "red"), missing=("red-half",))

    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-red-2"), out + err
    assert fake.launched() == ["revise-red-1", "verdict-red", "revise-red-2"]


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


def test_4860_red_refactor_and_diff_re_verifies_run_no_tier_through_timed_test_run(revise):
    _red(revise)
    red = revise(fake=Fake({("red-divergence.sh", None): (3, "")}, report=RED_REPORT), argv=("12", "red"),
                 missing=("red-half",))[3]
    _refactor(revise)
    refactor = revise(argv=("12", "refactor"))[3]
    _diff_files(revise)
    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    diff = revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "verdict-diff"): (3, "")})[3]

    assert [fake.launched()[-1] for fake in (red, refactor, diff)] == ["verdict-red", "verdict-refactor",
                                                                     "verdict-diff"]
    assert [name for fake in (red, refactor, diff) for name in fake.names()
            if name in ("timed-test-run.sh", "affected-suites.sh")] == []


def test_5639_revise_marks_before_a_passing_replanned_event_naming_the_step_do_not_count_but_a_later_mark_does(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    log = tmp_path / ".tdd" / "events.jsonl"
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    replanned = {"event": "replanned", "verdict": "pass", "step": STEP}
    log.write_text("".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), replanned)))

    assert module.spent(str(tmp_path), STEP, "green") == 0

    with log.open("a") as f:
        f.write(json.dumps(dict(mark, attempt="1")) + "\n")
    assert module.spent(str(tmp_path), STEP, "green") == 1


def test_5639_a_replanned_event_naming_the_step_with_verdict_reject_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    replanned = {"event": "replanned", "verdict": "reject", "step": STEP}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), replanned)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_5639_a_passing_replanned_event_naming_another_step_leaves_the_spent_count_alone(tmp_path):
    module = importlib.import_module("veri.revise")
    (tmp_path / ".tdd").mkdir()
    mark = {"event": "revise", "actor": "conductor", "step": STEP, "phase": "green", "attempt": "1", "budget": "2"}
    replanned = {"event": "replanned", "verdict": "pass", "step": "another step ⟦criterion 9⟧"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in (mark, dict(mark, attempt="2"), replanned)))

    assert module.spent(str(tmp_path), STEP, "green") == 2


def test_6660_a_revised_extra_code_step_whose_revise_report_lacks_a_line_for_a_behaviour_spends_the_attempt(revise):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    _diff_files(revise, step=step)
    report = "OUTCOME: REWRITTEN\nSUITE: ok\nNEEDED: a cam lifts | the goal asks for it\n"
    revise(argv=("12", "diff"), missing=("red-half",),
           fake=Fake({("wait-leaf.sh", "revise-diff-1"): (3, "")}, report=report))
    (revise.wt / ".tdd" / "revise-diff-2.out").write_text(report)

    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), fake=Fake(
        {("wait-leaf.sh", "verdict-diff"): (3, ""), ("wait-leaf.sh", "revise-diff-2"): (3, "")}, report=report))

    assert (code, fake.launched()) == (3, ["revise-diff-2"]), out + err
    said = (revise.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in said, "a cam lifts" in said) == (True, False)


class EchoesReport(Fake):
    """extract-result.sh answers the report it is handed, so each leaf's own lines are told apart."""

    def __call__(self, name, *args, **kw):
        answered = super().__call__(name, *args, **kw)
        return (0, kw["stdin"], "") if os.path.basename(name) == "extract-result.sh" else answered


def test_6660_a_revised_extra_code_steps_verifier_is_handed_the_revise_reports_lines_not_the_first_attempts(revise):
    extra_code = importlib.import_module("veri.extra_code")
    step = extra_code.step(["a cam lifts"])
    _diff_files(revise, step=step)
    (revise.wt / ".tdd" / "develop-diff.out").write_text("SUITE: ok\nNOT_NEEDED: a cam lifts | nothing asks for it\n")
    (revise.wt / ".tdd" / "revise-diff-1.out").write_text(
        "OUTCOME: REWRITTEN\nSUITE: ok\nNEEDED: a cam lifts | the goal asks for it\n")
    revise(argv=("12", "diff"), missing=("red-half",),
           fake=EchoesReport({("wait-leaf.sh", "revise-diff-1"): (3, "")}))

    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",),
                                  fake=EchoesReport({("wait-leaf.sh", "verdict-diff"): (3, "")}))

    assert (code, fake.launched()) == (3, ["verdict-diff"]), out + err
    launch = fake.call("detach-leaf.sh")[1]
    assert launch[launch.index("--step") + 1] == (
        "delete the extra code of what verify-branch rejected: a cam lifts\n"
        "NEEDED: a cam lifts | the goal asks for it\n"
        " ⟦diff-checked⟧ ⟦branch-repair⟧")


def test_6661_diff_a_revised_break_neither_run_notices_spends_no_attempt_and_gets_the_only_pair_of_steps(
        revise, monkeypatch, run_cli, tmp_path):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    fused = importlib.import_module("veri.fused")
    diff_step = importlib.import_module("veri.diff_step")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
    _diff_files(revise, step=step)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (revise.wt / "app.py").write_text("one = strip(a)\ntwo = strip(b)\n")
    rejected_row, row = "CALLER_BREAK: app.py | strip(b) | strip(y)", "CALLER_BREAK: app.py | strip(a) | strip(z)"
    (tdd / "develop-diff.out").write_text(rejected_row + "\nSUITE: make unit 1 passed\n")
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\n%s\nSUITE: make unit 1 passed\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    runs = [row + ": unpinned\n"] * 2

    class Runs(Fake):
        """Each started check prints the next of <runs>."""

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                (tdd / "caller-breaks.out").write_text(runs.pop(0))
            return super().__call__(name, *args, **kw)

    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    code, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",), fake=Runs(
        {("git", "rev-list"): (0, STEP_BASE + "\n"), ("wait-leaf.sh", "verdict-diff"): (3, "")}))

    assert (code, out.splitlines()[-1], runs, fake.launched()) == (
        3, "waiting on verdict-diff", [], ["verdict-diff"]), (out, err)

    passed, out, err, fake = revise(argv=("12", "diff"), missing=("red-half",))
    assert (passed, fake.launched()) == (0, []), (out, err)
    monkeypatch.setattr(fused, "run_script", Fake())
    finished, out, err = run_cli(diff_step, ["12"], cwd=str(tmp_path))

    assert finished == 0, (out, err)
    ledger = (tdd / "issue-12.md").read_text()
    added = [line for line in ledger.split(step + "\n", 1)[1].splitlines() if line.startswith("- [ ] ")]
    assert [("strip(a)" in line, "strip(b)" in line) for line in added] == [(True, False)] * 2, ledger
    assert ["⟦diff-checked⟧" in line for line in added] == [True, False], ledger
    assert ["⟦replacement⟧" in line for line in added] == [False, True], ledger


def test_6661_diff_the_revised_second_caller_break_run_is_sliced_and_the_next_call_only_waits_on_it(
        revise, monkeypatch):
    case_history = importlib.import_module("veri.case_history")
    retire_pins = importlib.import_module("veri.retire_pins")
    caller_breaks = importlib.import_module("veri.caller_breaks")
    step = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    row = "CALLER_BREAK: app.py | strip(a) | strip(z)"
    _diff_files(revise, step=step)
    tdd = revise.wt / ".tdd"
    (tdd / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] move the caller ⟦phases: migrate, contract-b⟧\n- [ ] %s\n" % step)
    (revise.wt / "app.py").write_text("one = strip(a)\n")
    (tdd / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    (tdd / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\n%s\nSUITE: make unit 1 passed\n" % row)
    monkeypatch.setattr(case_history, "step_commits", lambda *a: {STEP_BASE})
    monkeypatch.setattr(retire_pins, "reject_wrong_deletions", lambda *a: None)
    monkeypatch.setattr(caller_breaks, "naming_tests", lambda *a: ["tests/test_slow_app.py"])
    answered = tdd / "caller-breaks.out"

    class Runs(Fake):
        """A started check has no output, and is still running until <answered> holds some."""

        def __call__(self, name, *args, **kw):
            result = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "detach-command.sh" and args[0] == "start":
                answered.write_text("")
            if os.path.basename(name) == "detach-command.sh" and args[0] == "wait":
                return (1, "2\n", "") if answered.read_text() else (3, "", "")
            return result

    def call():
        return revise(argv=("12", "diff"), missing=("red-half",), fake=Runs(
            {("git", "rev-list"): (0, STEP_BASE + "\n"), ("affected-suites.sh", None): (0, "tests/test_a.py\n")}))

    revise(argv=("12", "diff"), missing=("red-half",), answers={("wait-leaf.sh", "revise-diff-1"): (3, "")})
    call()
    answered.write_text(row + ": unpinned\n")

    third = call()
    fourth = call()

    assert [(c, out.splitlines()[-1]) for c, out, _, _ in (third, fourth)] == [(3, "waiting on caller-breaks")] * 2
    started = [_short(c[1]) for c in third[3].calls if c[0] == "detach-command.sh" and c[1][0] == "start"]
    assert started == [("start", "caller-breaks", "break-check.sh",
                        ".tdd/caller-breaks.jsonl", "tests/test_slow_app.py", "--", "make", "unit")]
    assert [(c[0], c[1][:2]) for c in fourth[3].calls] == [("detach-command.sh", ("wait", "caller-breaks"))]
    assert third[3].launched() == fourth[3].launched() == []
