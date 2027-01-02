"""The run_script stand-in, inputs and close runner the unit/test_step_close*.py files share."""
import hashlib
import importlib
import json
import os

STEP = "one thing works ⟦criterion 1⟧"


LEDGER = "# Plan for #12\n\n- [x] %s ⟂ refactor pending\n- [ ] two ⟦criterion 2⟧\n"


GREEN_SHA = "d" * 40


VERDICT_LOG = "FLAGS: none\nVERDICT: PASS\n"


REFACTOR_HALF = ("step=%s\ngreen_sha=" + GREEN_SHA + "\ncount=1\nbudget=5\nstopped=nothing-left\n"
                 "verdict_log=" + hashlib.sha256(VERDICT_LOG.encode()).hexdigest() + "\n"
                 "touched=src/a.py,tests/test_a.py\n")


BODY = "## Acceptance criteria\n\n- [ ] one thing works\n- [ ] two\n"


LEDGER_ROWS = "1\tdone\tstep\tone thing works\n2\topen\tstep\ttwo\n3\topen\tfull-suite\tfull\n"


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout)."""

    def __init__(self, answers=None, porcelain=""):
        self.answers, self.calls, self.porcelain = dict(answers or {}), [], porcelain

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "git" and args[:2] == ("log", "-1"):
            return 0, GREEN_SHA + "\n", ""
        if base == "git" and args[:2] == ("status", "--porcelain"):
            return 0, self.porcelain, ""
        if base == "ledger-steps.sh" and args[:1] == ("last-done",):
            return 0, STEP + "\n", ""
        if base == "ledger-steps.sh" and args[:1] == ("criterion",):
            return 0, "one thing works\n", ""
        if base == "ledger-steps.sh":
            return 0, LEDGER_ROWS, ""
        if base == "gh":
            return 0, BODY, ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


def make_close(monkeypatch, run_cli, tmp_path):
    """close(answers=None, fake=None, missing=(), step=STEP, half=None, argv=None) runs step-close for issue 12 from
    the main tree, the run's worktree at .tdd/wt/12; returns
    (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    step_close = importlib.import_module("veri.step_close")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()

    def go(answers=None, fake=None, missing=(), step=STEP, half=None, argv=None, ledger=None):
        files = {"preflight": (wt / ".tdd" / "issue-12-preflight", "worktree=%s\nfast_cmd=make unit\n" % wt),
                 "ledger": (wt / ".tdd" / "issue-12.md", ledger or LEDGER % step),
                 "refactor-half": (wt / ".tdd" / "issue-12-refactor-half", half or REFACTOR_HALF % step),
                 "stage": (wt / ".tdd" / "stage-rl.t", "100\n"),
                 "verdict": (wt / ".tdd" / "verify-refactor.log", VERDICT_LOG)}
        for key, (path, text) in files.items():
            if key not in missing and not path.exists():
                path.write_text(text)
        fake = fake or Fake(answers)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(step_close, list(argv if argv is not None else ("12",)), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


def _named(fake):
    return [(c[0], c[1][:1]) for c in fake.calls]


def _queued(tmp_path):
    """The (type, issue, criterion) of each entry in the main tree's GitHub queue, in file order."""
    with open(tmp_path / ".tdd" / "github-queue") as f:
        return [(e["type"], e["issue"], e["criterion"]) for e in map(json.loads, f.read().splitlines())]
