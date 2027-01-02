"""The script stand-in, the diff fixture's body and the constants the test_diff_step*.py files share."""
import importlib
import json
import os

STEP = "the prompt says so ⟦diff-checked⟧ ⟦criterion 1⟧"
QUALITY = "a weak test is strengthened ⟦test-quality⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n"
STEP_BASE = "c" * 40
BRANCH_BASE = "abc1234"
FLIP = "FLIP: tests/test_a.py 'assert x == 1→assert x == 2'\n"


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout); extract-result.sh answers <report>."""

    def __init__(self, answers=None, report="SUITE: make unit 1 passed\n"):
        self.answers, self.calls, self.report, self.paths = dict(answers or {}), [], report, []

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        self.paths.append(name)
        for (script, first), (code, out, *err) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, "".join(err)
        if base == "git" and args[:2] == ("log", "-1"):
            return 0, STEP_BASE + "\n", ""
        if base == "extract-result.sh":
            return 0, self.report, ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "diff-leaf-deviation.sh":
            return 3, "", ""
        if base == "detect-test-command.sh":
            return 0, "make test TESTS=\"$1\"\n", ""
        if base == "step-tick.sh":
            return 0, "tick-ledger.sh .tdd/issue-12.md exit 0\nnext=cycle\n", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))

    def launched(self):
        return [c[1][1] for c in self.calls if c[0] == "detach-leaf.sh"]


def make_diff(monkeypatch, run_cli, tmp_path):
    """diff(answers=None, fake=None, step=STEP, skip=None, argv=("12",)) runs diff-step for issue 12 from the main tree,
    the run's worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    module = importlib.import_module("veri.diff_step")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / "tests").mkdir()
    (wt / "tests" / "test_a.py").write_text("assert x == 1\n")
    (wt / "app.py").write_text("a\n")

    def go(answers=None, fake=None, step=STEP, skip=None, argv=("12",), report=None):
        files = {(wt / ".tdd" / "issue-12-branch-base"): BRANCH_BASE + "\n",
                 (wt / ".tdd" / "issue-12-preflight"): "worktree=%s\nfast_cmd=make unit\n" % wt,
                 (wt / ".tdd" / "issue-12.md"): LEDGER % step,
                 (wt / ".tdd" / "issue-12-spec.md"): "# spec\n",
                 (wt / ".tdd" / "develop-diff.out"): "MARKER-4435 leaf output\n" + FLIP}
        for path, text in files.items():
            if not path.exists():
                path.write_text(text)
        if skip is not None:
            (wt / ".tdd" / "issue-12-skip-verify").write_text(skip + "\n")
        fake = fake or Fake(answers, **({"report": report} if report is not None else {}))
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(module, list(argv), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


def _short(args):
    return tuple(os.path.basename(a) if a.endswith(".sh") else a for a in args)


def _verified(diff, step=QUALITY, **kw):
    """A ⟦test-quality⟧ step's call after its verify-diff PASS; (code, stdout, stderr, fake)."""
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    return diff(step=step, **kw)


def _rejected(diff):
    path = diff.wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    return json.loads(path.read_text()) if path.exists() else None


POSSIBLE_BUG = "POSSIBLE-BUG: tests/test_a.py::test_split expects [300, 300, 300], code yields [300, 300, 299]\n"
