"""What the test_revise*.py files share: the run_script stand-in, the revise runner and the phase set-ups."""
import importlib
import json
import os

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


def make_revise(monkeypatch, run_cli, tmp_path):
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


HOLDS_REPORT = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: tests/test_b.py::test_two\nOUTCOME: REWRITTEN\n"


HOLDS_TRACKED = "tests/test_b.py\nveri/thing.py\n"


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


DSTEP = "the prompt says so ⟦diff-checked⟧ ⟦criterion 1⟧"


STEP_BASE = "c" * 40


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
