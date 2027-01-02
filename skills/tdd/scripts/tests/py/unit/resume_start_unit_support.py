"""What the resume-start.sh unit files share: the fake inner calls, the carried-rebase fakes and the run's files."""
import importlib
import os

PLAN_SHA = "c" * 40


PR_URL = "https://github.com/o/r/pull/77"


LEDGER = "# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n"


SPEC = "## Problem\n\nA thing.\n\n## Acceptance criteria\n\n- [x] first\n- [ ] second\n"


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout)."""

    def __init__(self, answers=None, pr=PR_URL + "\n", planned=LEDGER):
        self.answers, self.calls, self.pr, self.planned = dict(answers or {}), [], pr, planned

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "next-pending-refactor.sh":
            return 3, "", ""
        if base == "next-unchecked.sh":
            return 0, "two ⟦criterion 2⟧\n", ""
        if base == "ledger-steps.sh":
            return 0, "two ⟦criterion 2⟧\n", ""
        if base == "git" and args[:1] == ("log",):
            return 0, PLAN_SHA + " plan: scope #12 into 2 steps (#12)\n", ""
        if base == "ledger-growth.sh" and args[:1] == ("plan-sha",):
            return 0, PLAN_SHA + "\n", ""
        if base == "git" and args[:1] == ("show",):
            return 0, self.planned, ""
        if base == "git" and args == ("branch", "--show-current"):
            return 0, "tdd/12-a-thing\n", ""
        if base == "gh":
            return 0, self.pr, ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


BRANCH_BASE = "abc1234"  # the run's recorded branch base (#4375)


def make_resume(monkeypatch, run_cli, tmp_path):
    """resume(answers=None, fake=None, missing=(), verify_plan="skip", argv=None) runs resume-start for issue 12 from
    the main tree, the run's worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    resume_start = importlib.import_module("veri.resume_start")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(answers=None, fake=None, missing=(), verify_plan="skip", argv=None, stray=()):
        files = {"branch_base": (wt / ".tdd" / "issue-12-branch-base", BRANCH_BASE + "\n"),
                 "preflight": (wt / ".tdd" / "issue-12-preflight",
                               "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n" % wt
                               + "".join("stray=%s\n" % path for path in stray)),
                 "ledger": (wt / ".tdd" / "issue-12.md", LEDGER),
                 "run-start": (wt / ".tdd" / "issue-12-run-start",
                               "run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=%s\n" % verify_plan),
                 "spec": (wt / ".tdd" / "issue-12-spec.md", SPEC)}
        for key, (path, text) in files.items():
            if key not in missing and not path.exists():
                path.write_text(text)
        fake = fake or Fake(answers)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(resume_start, list(argv if argv is not None else ("12",)), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


ONTO, PRE = "d" * 40, "e" * 40


class Rebase(Fake):
    """A Fake whose `wait-leaf.sh <leaf>` answers come from <waits>, a {leaf: [code, ...]} each call taking the next
    (the last kept), and whose verdict-rebase REJECT and develop-rebase report are canned."""

    def __init__(self, answers=None, waits=None, **kw):
        base = {("git", "rev-parse"): (0, ONTO + "\n"), ("extract-result.sh", None): (0, "REBASE: RESOLVED\n"),
                ("rebase-onto-default.sh", "--resolved"): (0, BRANCH_BASE + "\n")}
        base.update(answers or {})
        super().__init__(base, **kw)
        self.waits = {leaf: list(codes) for leaf, codes in (waits or {}).items()}

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) == "wait-leaf.sh" and args[0] in self.waits:
            self.calls.append(("wait-leaf.sh", args, cwd, env, kw))
            codes = self.waits[args[0]]
            return (codes.pop(0) if len(codes) > 1 else codes[0]), "", ""
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)

    def launched(self):
        return [c[1][1] for c in self.calls if c[0] == "detach-leaf.sh"]

    def bails(self):
        return [c[1][:3] for c in self.calls if c[0] == "bail.sh"]


def _carry(resume):
    (resume.wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n"
        "conflict=a/one.py\nconflict=b/two.md\npre_rebase_sha=%s\n" % (resume.wt, PRE))
    for leaf in ("develop-rebase", "revise-rebase"):
        (resume.wt / ".tdd" / ("%s.out" % leaf)).write_text("report\n")


def _note(resume):
    return (resume.wt / ".tdd" / "resume-rebase-note.md").read_text()
