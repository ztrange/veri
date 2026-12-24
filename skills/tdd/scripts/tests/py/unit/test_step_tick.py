"""In-process cases for veri/step_tick.py, the module step-tick.sh is a shim over (PRD 038.3, #4435)."""
import importlib
import json
import os

import pytest

STEP = "the prompt says so ⟦diff-checked⟧ ⟦criterion 1⟧"
LEDGER = "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n"
BODY = "## Acceptance criteria\n\n- [ ] the prompt says so\n- [ ] two\n"
LEDGER_ROWS = "1\tdone\tstep\tzero\n2\tdone\tstep\tthe prompt says so\n3\topen\tstep\ttwo\n"


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout)."""

    def __init__(self, answers=None):
        self.answers, self.calls = dict(answers or {}), []

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "ledger-steps.sh" and args[:1] == ("last-done",):
            return 0, STEP + "\n", ""
        if base == "ledger-steps.sh" and args[:1] == ("criterion",):
            return 0, "the prompt says so\n", ""
        if base == "ledger-steps.sh":
            return 0, LEDGER_ROWS, ""
        if base == "gh":
            return 0, BODY, ""
        if base == "git" and args[:1] == ("status",):
            return 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


@pytest.fixture
def tick(monkeypatch, run_cli, tmp_path):
    """tick(answers=None, missing=(), argv=None, ledger=None, fake_class=Fake) runs step-tick for issue 12 from the main tree, the run's
    worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    step_tick = importlib.import_module("veri.step_tick")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(answers=None, missing=(), argv=None, ledger=None, fake_class=Fake):
        files = {"preflight": (wt / ".tdd" / "issue-12-preflight", "worktree=%s\nfast_cmd=make unit\n" % wt),
                 "ledger": (wt / ".tdd" / "issue-12.md", ledger or LEDGER % STEP)}
        for key, (path, text) in files.items():
            if key not in missing and not path.exists():
                path.write_text(text)
        fake = fake_class(answers)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(step_tick, list(argv if argv is not None else ("12",)), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


def test_4435_it_ticks_commits_under_the_diff_checked_subject_pushes_mirrors_and_ends_on_next(tick):
    """DST6: the close of a non-cycle step, in order, its last line the next stop."""
    code, out, err, fake = tick()

    assert code == 0, err
    assert [(c[0], c[1]) for c in fake.calls if c[0] != "stop-requested.sh"][:5] == [
        ("git", ("status", "--porcelain", "--untracked-files=all")),
        ("tick-ledger.sh", (".tdd/issue-12.md", STEP)),
        ("git", ("add", "-A")),
        ("git", ("commit", "-m", "chore: diff-checked — the prompt says so (#12)")),
        ("push-branch.sh", ())]
    names = fake.names()
    assert names.index("comment.sh") < names.index("criterion-finished.sh") < names.index("tick-issue-criterion.sh")
    assert fake.call("comment.sh")[1] == ("12", "step-done")
    assert fake.call("tick-issue-criterion.sh")[1] == ("12", "the prompt says so")
    mark = fake.call("event.sh")
    assert (mark[1], mark[3]["VERI_STEP"]) == (("step-done",), STEP)
    assert names.index("tick-issue-criterion.sh") < names.index("event.sh") < names.index("next-unchecked.sh")
    assert out.splitlines()[-1] == "next=cycle"


@pytest.mark.parametrize("given, named", [
    ({"missing": ("preflight",)}, ".tdd/issue-12-preflight"),
    ({"missing": ("ledger",)}, ".tdd/issue-12.md"),
    ({"argv": ()}, "usage: step-tick.sh <n>"),
    ({"argv": ("x",)}, "usage: step-tick.sh <n>"),
    ({"ledger": "# Plan for #12\n\n- [x] zero ⟦criterion 1⟧\n"}, "no open step"),
])
def test_4435_a_missing_preflight_or_ledger_or_a_bad_argument_is_exit_2_before_any_call(tick, given, named):
    """DST6, DST10: the refusal comes before any commit, so nothing is ticked, committed or pushed."""
    code, out, err, fake = tick(**given)

    assert (code, fake.calls) == (2, [])
    assert named in err


def test_4435_an_unforeseen_error_after_the_commit_is_exit_2_never_1(tick, monkeypatch):
    """The push may have landed, so no answer (2), never a designed stop the conductor would redo the tick on."""
    step_tick = importlib.import_module("veri.step_tick")

    def broken(*_):
        raise RuntimeError("mirror broke")

    monkeypatch.setattr(step_tick, "mirror", broken)
    code, out, err, fake = tick()

    assert (code, out.splitlines()[-1]) == (2, "stopped at tick RuntimeError mirror broke")


def test_4435_a_change_outside_tdd_stops_on_the_tree_check_before_the_tick_and_commit(tick):
    """PRD 027 D10: the tree is checked before the irreversible act, so no unverified change rides the tick."""
    code, out, err, fake = tick(answers={("git", "status"): (0, " M src/a.py\n?? .tdd/scratch\n")})

    assert (code, out.splitlines()[-1]) == (1, "stopped at tick tree-check src/a.py")
    assert not {"tick-ledger.sh", "push-branch.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("add",), ("commit",))]


def test_4435_a_cycle_step_is_exit_2_before_any_call(tick):
    """step-tick.sh closes only a step no cycle closes: a cycle step's close is step-close.sh's."""
    code, out, err, fake = tick(ledger=LEDGER % "one thing works ⟦criterion 1⟧")

    assert (code, fake.calls) == (2, [])
    assert "not a ⟦diff-checked⟧ step" in err


GO_RED = "Go-red guard: the stacked refusal, probe `src/run.py` `if stacked:` → `if False:` on `t.py::c` ⟦go-red⟧ ⟦criterion 1⟧"


def test_4443_a_go_red_step_closes_under_the_go_red_subject(tick):
    code, out, err, fake = tick(ledger=LEDGER % GO_RED)

    assert code == 0, err
    assert fake.call("tick-ledger.sh")[1] == (".tdd/issue-12.md", GO_RED)
    assert fake.call("git", "commit")[1] == (
        "commit", "-m", "test: go-red — Go-red guard: the stacked refusal, probe `src/run.py` `if stacked:` → "
        "`if False:` on `t.py::c` (#12)")
    assert out.splitlines()[-1] == "next=cycle"


SKILL_EDIT = "Edit `skills/tdd/SKILL-EDIT.md` to name the tick subject ⟦skill-edit⟧ ⟦criterion 9⟧"


def test_4450_a_skill_edit_step_closes_under_the_skill_edit_subject(tick):
    code, out, err, fake = tick(ledger=LEDGER % SKILL_EDIT)

    assert code == 0, err
    assert fake.call("git", "commit")[1] == (
        "commit", "-m", "chore: skill-edit — Edit `skills/tdd/SKILL-EDIT.md` to name the tick subject (#12)")


def test_4450_a_skill_edit_step_stops_on_the_tree_check_before_the_tick_commit_when_a_change_lies_outside_tdd(tick):
    code, out, err, fake = tick(missing=("receipt",), ledger=LEDGER % SKILL_EDIT,
                                answers={("git", "status"): (0, " M src/a.py\n")})

    assert (code, out.splitlines()[-1]) == (1, "stopped at tick tree-check src/a.py")
    assert not {"tick-ledger.sh", "push-branch.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("add",), ("commit",))]


def test_4481_an_already_ticked_criterion_still_marks_step_done_and_exits_0(tick):
    code, out, err, fake = tick(answers={("tick-issue-criterion.sh", None): (3, "")})

    assert code == 0, err
    assert ("event.sh", ("step-done",)) in [(c[0], c[1]) for c in fake.calls]
    assert out.splitlines()[-1] == "next=cycle"


def test_4709_a_step_only_quoting_diff_checked_in_its_prose_is_refused_as_not_a_diff_checked_step(tick):
    code, out, err, fake = tick(ledger=LEDGER % "document the `⟦diff-checked⟧` mark in `a.md` ⟦criterion 1⟧")

    assert (code, fake.calls) == (2, [])
    assert "not a ⟦diff-checked⟧ step" in err


@pytest.mark.parametrize("stop, outage, exit_code, line", [
    ((0, "at-ledger\n"), False, 1, "stopped at tick stop-requested.sh exit 0 at-ledger"),
    ((0, "now\n"), False, 1, "stopped at tick stop-requested.sh exit 0 now"),
    ((2, ""), False, 2, "stopped at tick stop-requested.sh exit 2"),
    ((0, "at-ledger\n"), True, 1, "stopped at tick stop-requested.sh exit 0 at-ledger"),
], ids=["at-ledger", "now", "unreadable", "at-ledger-github-down"])
def test_6287_a_pending_stop_is_asked_for_only_after_the_step_is_mirrored_and_marked_step_done(
        tick, monkeypatch, tmp_path, stop, outage, exit_code, line):
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    (tmp_path / ".git").mkdir()
    if outage:
        (tmp_path / ".tdd" / "github-outage").write_text("")

    code, out, err, fake = tick(answers={("stop-requested.sh", None): stop})

    assert (code, out.splitlines()[-1]) == (exit_code, line)
    made = [(c[0], c[1]) for c in fake.calls]
    tail = made[made.index(("push-branch.sh", ())) + 1:]
    tick_calls = [] if outage else [("gh", ("api", "repos/{owner}/{repo}/issues/12", "-q", ".body")),
                                    ("ledger-steps.sh", ("criterion", "1")),
                                    ("tick-issue-criterion.sh", ("12", "the prompt says so"))]
    assert tail == [("comment.sh", ("12", "step-done")), ("criterion-finished.sh", ("1",)), *tick_calls,
                    ("ledger-steps.sh", ("last-done",)), ("event.sh", ("step-done",)), ("stop-requested.sh", ())]
    if outage:
        queued = (tmp_path / ".tdd" / "github-queue").read_text().splitlines()
        assert [(e["type"], e["issue"], e["criterion"]) for e in map(json.loads, queued)] == [("tick", "12", 1)]


class TickingFake(Fake):
    """A Fake whose tick-ledger.sh checks the step off in the ledger."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) == "tick-ledger.sh":
            path = os.path.join(cwd, args[0])
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text.replace("- [ ] %s\n" % args[1], "- [x] %s\n" % args[1]))
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)


def test_6287_run_again_after_a_stop_it_writes_no_second_step_done_for_the_step_it_closed(tick):
    first = tick(answers={("stop-requested.sh", None): (0, "at-ledger\n")}, fake_class=TickingFake)[3]
    second = tick(fake_class=TickingFake)[3]

    marks = [(c[1], c[3]["VERI_STEP"]) for c in first.calls + second.calls
             if c[0] == "event.sh" and c[1] == ("step-done",)]
    assert marks == [(("step-done",), STEP)]


def test_6287_a_mirror_that_fails_stops_with_its_own_code_and_leaves_the_stop_request_unasked(tick):
    code, out, err, fake = tick(answers={("comment.sh", None): (2, ""),
                                         ("stop-requested.sh", None): (0, "at-ledger\n")})

    assert (code, out.splitlines()[-1].split()[-4:]) == (2, ["12", "step-done", "exit", "2"])
    assert "comment.sh" in out.splitlines()[-1]
    assert "stop-requested.sh" not in fake.names()
