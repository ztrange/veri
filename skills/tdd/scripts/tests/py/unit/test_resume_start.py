"""In-process cases for veri/resume_start.py, the module resume-start.sh is a shim over (PRD 038.6, #4389)."""
import importlib
import os

import pytest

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


@pytest.fixture
def resume(monkeypatch, run_cli, tmp_path):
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


@pytest.mark.parametrize("argv", [(), ("x",), ("12", "13")])
def test_4389_bad_arguments_print_the_usage_and_exit_2_with_no_inner_call(resume, argv):
    code, out, err, fake = resume(argv=argv)

    assert (code, "resume-start.sh <n>" in err, fake.calls) == (2, True, [])


@pytest.mark.parametrize("missing, named", [("preflight", ".tdd/issue-12-preflight"), ("ledger", ".tdd/issue-12.md"),
                                            ("run-start", ".tdd/issue-12-run-start")])
def test_4389_a_missing_input_is_exit_2_before_any_inner_call_named_on_stderr(resume, missing, named):
    code, out, err, fake = resume(missing=(missing,))

    assert (code, fake.calls) == (2, [])
    assert named in err


def _seq(fake):
    return [(c[0], c[1][:2]) for c in fake.calls]


def _scripts(fake):
    return [c[0] for c in fake.calls if c[0] not in ("git", "gh")]


def test_4389_a_clean_resume_asks_for_a_pending_refactor_then_the_step_marks_and_comments_and_reads_the_pr(resume):
    code, out, err, fake = resume(stray=("tests/t.py", "x.py"))

    assert [c for c in _seq(fake) if c[1][:1] not in (("log",), ("show",), ("plan-sha",))] == [
        ("next-pending-refactor.sh", ()), ("next-unchecked.sh", ()), ("ledger-steps.sh", ("current-or-last-done",)),
        ("event.sh", ("resume",)), ("comment.sh", ("12", "resuming")), ("git", ("branch", "--show-current")),
        ("gh", ("api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing"))]
    assert {c[4].get("stdin") for c in fake.calls if c[0] != "git" and c[1][:1] != ("plan-sha",)} - {None} == {LEDGER}
    assert {c[2] for c in fake.calls} == {str(resume.wt)}
    mark = fake.call("event.sh")[3]
    assert (mark["VERI_ISSUE"], mark["VERI_ACTOR"], mark["VERI_STEP"]) == ("12", "conductor", "two ⟦criterion 2⟧")
    comment = fake.call("comment.sh")[1]
    assert comment[2] == "--note-file"
    note = (resume.wt / comment[3]).read_text()
    assert ("two ⟦criterion 2⟧" in note, "`tests/t.py`" in note, "`x.py`" in note) == (True, True, True)
    assert fake.call("gh")[1][2:] == ("-q", ".[0].html_url // empty")
    assert code == 0


def test_6255_a_resume_that_discarded_nothing_marks_the_resume_event_and_posts_no_comment(resume):
    code, out, err, fake = resume()

    marked = [c[1][:1] for c in fake.calls if c[0] == "event.sh"]
    posted = [c[1] for c in fake.calls if c[0] == "comment.sh"]
    assert (code, marked, posted) == (0, [("resume",)], [])


def test_4389_a_ledger_grown_beyond_its_plan_commit_with_no_record_is_recorded_and_committed_after_no_pending_refactor(
        resume):
    code, out, err, fake = resume(fake=Fake(planned="# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n"))

    assert fake.call("ledger-growth.sh", "plan-sha")[4]["stdin"] == PLAN_SHA + " plan: scope #12 into 2 steps (#12)\n"
    assert fake.call("git", "show")[1] == ("show", PLAN_SHA + ":.tdd/issue-12.md")
    assert [(c[0], c[1][:1] if c[1][:1] == ("plan-sha",) else c[1]) for c in _seq(fake)
            if c[0] != "git" or c[1][:1] in (("add",), ("commit",))][:6] == [
        ("next-pending-refactor.sh", ()), ("ledger-growth.sh", ("plan-sha",)),
        ("ledger-growth.sh", ("record-existing", ".tdd/issue-12.md")), ("git", ("add", ".tdd/issue-12-added.md")),
        ("git", ("commit", "-m")), ("next-unchecked.sh", ())]
    assert fake.call("git", "commit")[1][2] == "chore: record the steps the ledger grew before its record (#12)"
    assert code == 0


def test_4389_a_ledger_whose_record_exists_is_neither_read_at_its_plan_commit_nor_recorded(resume):
    (resume.wt / ".tdd" / "issue-12-added.md").write_text("- [ ] two ⟦criterion 2⟧\n")
    code, out, err, fake = resume(fake=Fake(planned="# Plan for #12\n"))

    assert (code, "ledger-growth.sh" in fake.names(),
            [c for c in fake.calls if c[0] == "git" and c[1][0] != "branch"]) == (0, False, [])


def test_4389_a_saved_branch_red_list_inserts_the_repair_step_after_the_resuming_comment(resume):
    (resume.wt / ".tdd" / "resume-suite-red").write_text("tests/py/test_a.py\n")
    code, out, err, fake = resume(stray=("x.py",))

    assert _scripts(fake)[-2:] == ["comment.sh", "suite-red-resume.sh"]
    assert fake.call("suite-red-resume.sh")[1] == ("insert", ".tdd/issue-12.md", ".tdd/resume-suite-red")
    assert code == 0


def test_4389_exit_0_settles_the_step_the_pr_and_the_verdict_and_prints_them_last(resume):
    code, out, err, fake = resume()

    settled = "step=two ⟦criterion 2⟧\npr_url=%s\nverify_plan=skip\n" % PR_URL
    assert (code, (resume.wt / ".tdd" / "issue-12-resume-start").read_text(), out.endswith(settled)) == (
        0, settled, True)


def test_4389_every_step_checked_settles_an_empty_step(resume):
    code, out, err, fake = resume(answers={("next-unchecked.sh", None): (3, "")})

    assert (code, (resume.wt / ".tdd" / "issue-12-resume-start").read_text().splitlines()[0]) == (0, "step=")


LAUNCH_TAIL = ("supervise.sh", "verdict-plan", "run-verdict.sh", "--branch-base", BRANCH_BASE, "plan",
               ".tdd/issue-12-spec.md", ".tdd/issue-12.md")


def _after_pr(fake):
    return fake.calls[fake.names().index("gh") + 1:]


def test_4389_an_owed_verify_plan_checks_for_a_stop_launches_verdict_plan_waits_and_comments_on_a_pass(resume):
    (resume.wt / ".tdd" / "verdict-plan.exit").write_text("1\n")
    (resume.wt / ".tdd" / "verdict-plan.pid").write_text("99\n")
    code, out, err, fake = resume(verify_plan="owed")

    tail = _after_pr(fake)
    assert [c[0] for c in tail] == ["stop-requested.sh", "detach-leaf.sh", "wait-leaf.sh", "comment.sh"]
    launch = tail[1]
    assert tuple(os.path.basename(a) if a.endswith(".sh") else a for a in launch[1]) == LAUNCH_TAIL
    assert all(os.path.isabs(a) for a in launch[1] if a.endswith(".sh"))
    assert (launch[3]["VERI_TEST_CMD"], launch[3]["VERI_ISSUE"]) == ("make unit", "12")
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/verify-plan.reason", ".tdd/verify-plan.err")
    assert (tail[2][1], tail[3][1]) == (("verdict-plan",), ("12", "verify-plan"))
    assert not (resume.wt / ".tdd" / "verdict-plan.exit").exists()
    assert not (resume.wt / ".tdd" / "verdict-plan.pid").exists()
    assert (code, out.splitlines()[-1]) == (0, "verify_plan=PASS")


def test_4389_a_skipped_verify_plan_launches_nothing(resume):
    code, out, err, fake = resume(verify_plan="skip")

    assert (code, _after_pr(fake)) == (0, [])


def test_4389_it_never_opens_the_event_log(resume):
    (resume.wt / ".tdd" / "events.jsonl").mkdir()
    code, out, err, fake = resume(verify_plan="owed")

    assert (code, out.splitlines()[-1]) == (0, "verify_plan=PASS")


def test_4389_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line_and_keeps_a_record(resume):
    code, out, err, fake = resume(verify_plan="owed", answers={("wait-leaf.sh", None): (3, "")})

    assert (code, out.splitlines()[-1], "comment.sh" in fake.names()[-1:]) == (3, "waiting on verdict-plan", False)
    assert (resume.wt / ".tdd" / "issue-12-resume-start-wait").exists()


def test_4389_called_again_after_an_exit_3_it_only_waits_again_then_comments_and_settles(resume):
    resume(verify_plan="owed", answers={("wait-leaf.sh", None): (3, "")})
    code, out, err, fake = resume(verify_plan="owed")

    assert [(c[0], c[1]) for c in fake.calls] == [("wait-leaf.sh", ("verdict-plan",)), ("comment.sh", ("12", "verify-plan"))]
    assert (code, out.splitlines()[-3:]) == (0, ["step=two ⟦criterion 2⟧", "pr_url=" + PR_URL, "verify_plan=PASS"])
    assert not (resume.wt / ".tdd" / "issue-12-resume-start-wait").exists()


def test_4389_called_under_another_conductor_it_discards_the_record_and_starts_from_its_first_call(resume):
    resume(verify_plan="owed", answers={("wait-leaf.sh", None): (3, "")})
    (resume.wt / ".tdd" / "conductor.pid").write_text("4242\nThu Nov 19 10:00:00 2026\n")
    code, out, err, fake = resume(verify_plan="owed")

    assert (code, _scripts(fake)[:2]) == (0, ["next-pending-refactor.sh", "ledger-growth.sh"])


@pytest.mark.parametrize("answers, pr, where, last", [
    ({("next-pending-refactor.sh", None): (0, "one\n")}, PR_URL, "2", "next-pending-refactor.sh"),
    ({("suite-red-resume.sh", None): (1, "")}, PR_URL, "4", "suite-red-resume.sh"),
    ({("suite-red-resume.sh", None): (2, "")}, PR_URL, "4", "suite-red-resume.sh"),
    ({}, "", "4", "gh"),
    ({("wait-leaf.sh", None): (1, "")}, PR_URL, "4", "wait-leaf.sh")])
def test_4389_each_judgement_stops_it_with_exit_1_naming_the_sub_step_and_makes_no_later_call(
        resume, answers, pr, where, last):
    (resume.wt / ".tdd" / "resume-suite-red").write_text("tests/py/test_a.py\n")
    code, out, err, fake = resume(fake=Fake(answers, pr=pr), verify_plan="owed")

    assert (code, out.splitlines()[-1].startswith("stopped at %s " % where), fake.names()[-1]) == (1, True, last)


def test_4389_an_unticked_criterion_no_ledger_step_serves_stops_it_at_3_before_the_pick(resume):
    (resume.wt / ".tdd" / "issue-12-spec.md").write_text(SPEC + "- [ ] third\n")
    code, out, err, fake = resume()

    assert (code, out.splitlines()[-1], "next-unchecked.sh" in fake.names()) == (
        1, "stopped at 3 criterion 3 no ledger step serves", False)


def test_4389_a_ticked_criterion_no_ledger_step_serves_does_not_stop_it(resume):
    (resume.wt / ".tdd" / "issue-12-spec.md").write_text(SPEC + "- [x] third\n")
    code, out, err, fake = resume()

    assert code == 0


def test_4389_every_inner_call_prints_one_line_with_its_exit_and_never_the_leafs_report(resume):
    (resume.wt / ".tdd" / "verify-plan.reason").write_text("LEAF-REPORT\n")
    code, out, err, fake = resume(verify_plan="owed", stray=("x.py",))

    printed = [(line.split(" ")[0], line.rsplit(" exit ", 1)[1]) for line in out.splitlines() if " exit " in line]
    assert printed == [
        ("next-pending-refactor.sh", "3"), ("git", "0"), ("ledger-growth.sh", "0"), ("git", "0"),
        ("next-unchecked.sh", "0"), ("ledger-steps.sh", "0"), ("event.sh", "0"), ("comment.sh", "0"), ("git", "0"),
        ("gh", "0"), ("stop-requested.sh", "3"), ("detach-leaf.sh", "0"), ("wait-leaf.sh", "0"), ("comment.sh", "0")]
    assert "LEAF-REPORT" not in out


@pytest.mark.parametrize("answers", [{("next-pending-refactor.sh", None): (0, "one\n")},
                                     {("wait-leaf.sh", None): (1, "")}, {("comment.sh", None): (2, "")}])
def test_4389_a_stop_writes_no_bail_event_and_classifies_no_bail(resume, answers):
    code, out, err, fake = resume(verify_plan="owed", answers=answers)

    assert code != 0
    assert [c[:2] for c in fake.calls
            if c[0] in ("bail.sh", "classify-bail.sh") or c[0] == "event.sh" and "bail" in c[1]] == []


def test_4389_every_inner_call_in_the_ordered_list_is_a_script_resume_md_or_skill_md_step_2c_names():
    resume_start = importlib.import_module("veri.resume_start")
    here = os.path.join(os.path.dirname(resume_start.__file__), "..", "..")
    prose = ""
    for doc in ("RESUME.md", "SKILL.md", "PLAN.md", "REFACTOR-LOOP.md", "PREFLIGHT.md", "RED.md", "GREEN.md"):
        with open(os.path.join(here, doc)) as f:
            prose += f.read()

    assert [name for name in resume_start.CALLS if "$S/" + name not in prose] == []


def test_4389_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order(resume):
    (resume.wt / ".tdd" / "resume-suite-red").write_text("tests/py/test_a.py\n")
    code, out, err, fake = resume(fake=Fake(planned="# Plan for #12\n"), verify_plan="owed", stray=("x.py",))

    made = [name for name in fake.names() if name not in ("git", "gh")]
    assert code == 0
    assert list(dict.fromkeys(made)) == [
        "next-pending-refactor.sh", "ledger-growth.sh", "next-unchecked.sh", "ledger-steps.sh", "event.sh",
        "comment.sh", "suite-red-resume.sh", "stop-requested.sh", "detach-leaf.sh", "wait-leaf.sh"]


@pytest.mark.parametrize("verify_plan", ["", "maybe"])
def test_4389_a_run_start_record_with_no_resume_verdict_is_exit_2_before_any_inner_call(resume, verify_plan):
    code, out, err, fake = resume(verify_plan=verify_plan)

    assert (code, fake.calls, "verify_plan=" in err) == (2, [], True)


def test_4389_a_grown_ledger_with_no_record_and_a_pending_refactor_stops_at_2_with_no_record_and_no_commit(resume):
    code, out, err, fake = resume(fake=Fake({("next-pending-refactor.sh", None): (0, "one ⟦criterion 1⟧\n")},
                                            planned="# Plan for #12\n"))

    assert (code, out.splitlines()[-1].split(" ")[:3], fake.names()) == (
        1, ["stopped", "at", "2"], ["next-pending-refactor.sh"])
    assert not (resume.wt / ".tdd" / "issue-12-added.md").exists()


def test_4389_a_verify_plan_with_no_answer_is_exit_2_posting_no_verify_plan_comment_and_settling_nothing(resume):
    code, out, err, fake = resume(verify_plan="owed", answers={("wait-leaf.sh", None): (2, "")})

    assert (code, out.splitlines()[-1], fake.names()[-1]) == (2, "stopped at 4 wait-leaf.sh verdict-plan exit 2",
                                                              "wait-leaf.sh")
    assert (("12", "verify-plan") in [c[1][:2] for c in fake.calls if c[0] == "comment.sh"],
            (resume.wt / ".tdd" / "issue-12-resume-start").exists()) == (False, False)


def test_4389_a_stop_requested_with_no_answer_before_verify_plan_is_exit_2_and_launches_nothing(resume):
    code, out, err, fake = resume(verify_plan="owed", answers={("stop-requested.sh", None): (2, "")})

    assert (code, fake.names()[-1], "detach-leaf.sh" in fake.names()) == (2, "stop-requested.sh", False)


def test_4389_a_missing_spec_is_exit_2_at_3_before_the_pick(resume):
    code, out, err, fake = resume(missing=("spec",))

    assert (code, out.splitlines()[-1], "next-unchecked.sh" in fake.names()) == (
        2, "stopped at 3 no .tdd/issue-12-spec.md", False)


@pytest.mark.parametrize("failing, code_given, where", [
    (("git", "log"), 128, "1"), (("git", "show"), 128, "1"), (("git", "add"), 128, "1"), (("git", "commit"), 1, "1"),
    (("git", "branch"), 128, "4"), (("gh", None), 1, "4"), (("gh", None), 4, "4")])
def test_4389_a_failing_git_or_gh_call_is_exit_2_never_its_own_code(resume, failing, code_given, where):
    code, out, err, fake = resume(fake=Fake({failing: (code_given, "")}, planned="# Plan for #12\n"))

    assert (code, out.splitlines()[-1].startswith("stopped at %s %s " % (where, failing[0])),
            fake.names()[-1]) == (2, True, failing[0])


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


def test_5336_a_carried_resume_rebase_conflict_launches_develop_rebase_before_verify_plan(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(), verify_plan="owed")

    prompts = [c[1] for c in fake.calls if c[0] == "build-develop-prompt.sh"]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "verdict-plan"]
    assert os.path.basename(fake.call("detach-leaf.sh")[1][0]) == "supervise.sh"
    assert [(p[0], p[1], p[-3], p[-2], p[-1].split()) for p in prompts] == [
        ("rebase", ".tdd/issue-12-spec.md", ONTO, PRE, ["a/one.py", "b/two.md"])]


def test_5336_a_carried_resume_rebase_conflict_launches_develop_rebase_before_stopping_on_a_pending_refactor(resume):
    _carry(resume)
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER.replace("⟦criterion 1⟧", "⟦criterion 1⟧ ⟂ refactor pending"))

    code, out, err, fake = resume(fake=Rebase({("next-pending-refactor.sh", None): (0, "one ⟦criterion 1⟧\n")}))

    assert (fake.launched(), code, out.splitlines()[-1].split()[:3]) == (
        ["develop-rebase", "verdict-rebase"], 1, ["stopped", "at", "2"])


def test_5336_a_carried_resume_rebase_conflict_launches_develop_rebase_before_stopping_on_an_unserved_criterion(
        resume):
    _carry(resume)
    (resume.wt / ".tdd" / "issue-12-spec.md").write_text(SPEC + "- [ ] third\n")

    code, out, err, fake = resume(fake=Rebase())

    assert (fake.launched()[:1], code, out.splitlines()[-1]) == (
        ["develop-rebase"], 1, "stopped at 3 criterion 3 no ledger step serves")


def test_5336_a_resolved_rebase_re_records_the_branch_base_onto_the_default_branch_then_launches_verify_rebase(
        resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase())

    seq = [(c[0], c[1][:2]) for c in fake.calls if c[0] in ("rebase-onto-default.sh", "detach-leaf.sh")]
    assert seq[:3] == [("detach-leaf.sh", (fake.call("detach-leaf.sh")[1][0], "develop-rebase")),
                       ("rebase-onto-default.sh", ("--resolved", ONTO)),
                       ("detach-leaf.sh", (fake.call("detach-leaf.sh")[1][0], "verdict-rebase"))]


def test_5455_a_develop_rebase_report_with_a_note_after_the_verdict_still_resolves_the_rebase(resume):
    _carry(resume)
    note = "REBASE: RESOLVED \u2014 skills/tdd/GRADED conflicted; kept both rows, make unit green\n"
    code, out, err, fake = resume(fake=Rebase({("extract-result.sh", None): (0, note)}))

    assert ("rebase-onto-default.sh", ("--resolved", ONTO)) in [(c[0], c[1][:2]) for c in fake.calls]
    assert fake.bails() == [] and fake.launched()[:2] == ["develop-rebase", "verdict-rebase"]


@pytest.mark.parametrize("verdict", [
    "REBASE: UNRESOLVED — a/one.py still conflicts\n",
    "REBASE: RESOLVEDX\n",
    "REBASE: FAILED — could not get RESOLVED\n",
    "REBASE: RESOLVED kept both rows\n",
    "REBASE: RESOLVED  — x\n"])
def test_5455_a_verdict_word_that_only_contains_resolved_resets_and_bails_rebase_unresolved(resume, verdict):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("extract-result.sh", None): (0, verdict)}))

    assert ("git", ("reset", "--hard", PRE)) in [(c[0], c[1]) for c in fake.calls]
    assert (fake.bails(), fake.launched(), code) == ([("12", "rebase-unresolved", "rebase")], ["develop-rebase"], 1)


def test_5336_verify_rebase_is_launched_blind_through_supervise_before_the_next_unchecked_step_is_picked(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase())

    names = fake.names()
    verify = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-rebase")
    assert os.path.basename(verify[0]) == "supervise.sh"
    assert [os.path.basename(verify[2])] + list(verify[3:]) == [
        "run-verdict.sh", "--branch-base", ONTO, "--step", "two ⟦criterion 2⟧", "rebase", ".tdd/issue-12-spec.md",
        ONTO, PRE]
    assert names.index("detach-leaf.sh") < names.index("next-unchecked.sh")
    assert code == 0


def test_5945_verify_rebase_carries_the_last_done_step_while_the_rebase_prompts_keep_the_current_one(resume):
    _carry(resume)
    fake = Rebase({("ledger-steps.sh", "last-done"): (0, "one ⟦criterion 1⟧\n"),
                   ("ledger-steps.sh", "current-or-last-done"): (0, "two ⟦criterion 2⟧\n")})
    code, out, err, fake = resume(fake=fake)

    verify = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-rebase")
    prompt = fake.call("build-develop-prompt.sh", "rebase")[1]
    assert (verify[verify.index("--step") + 1], "two ⟦criterion 2⟧" in prompt, code) == (
        "one ⟦criterion 1⟧", True, 0)


def test_5945_verify_rebase_carries_no_step_when_no_step_is_done_while_the_rebase_prompts_keep_the_current_one(resume):
    _carry(resume)
    fake = Rebase({("ledger-steps.sh", "last-done"): (3, ""),
                   ("ledger-steps.sh", "current-or-last-done"): (0, "two ⟦criterion 2⟧\n")})
    code, out, err, fake = resume(fake=fake)

    verify = next(c[1] for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-rebase")
    prompt = fake.call("build-develop-prompt.sh", "rebase")[1]
    assert ("--step" in verify, "two ⟦criterion 2⟧" in prompt, code) == (False, True, 0)


def test_5945_the_revise_rebase_prompt_build_after_a_verify_rebase_reject_carries_veri_issue(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1, 0]}))

    env = fake.call("build-develop-prompt.sh", "revise")[3]
    assert str((env or {}).get("VERI_ISSUE")) == "12"
    assert "revise-rebase" in fake.launched()


@pytest.mark.parametrize("answers, waits", [
    ({("extract-result.sh", None): (0, "REBASE: FAILED\n")}, {}),
    ({}, {"develop-rebase": [1]}),
    ({}, {"develop-rebase": [2]}),
    ({("extract-result.sh", None): (0, "SUMMARY: done\n")}, {})])
def test_5336_a_develop_rebase_that_does_not_resolve_resets_and_bails_rebase_unresolved_naming_every_file(
        resume, answers, waits):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(answers, waits))

    assert ("git", ("reset", "--hard", PRE)) in [(c[0], c[1]) for c in fake.calls]
    assert ("rebase-onto-default.sh", "--resolved") not in [(c[0], c[1][:1][0] if c[1] else None) for c in fake.calls]
    assert (fake.bails(), fake.launched(), code) == ([("12", "rebase-unresolved", "rebase")], ["develop-rebase"], 1)
    assert "a/one.py" in _note(resume) and "b/two.md" in _note(resume)
    assert "next-unchecked.sh" not in fake.names()


class Recorded(Rebase):
    """A Rebase whose `rebase-onto-default.sh --resolved <base>` prints the branch base it replaces and records <base>."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) == "rebase-onto-default.sh" and args[:1] == ("--resolved",):
            self.calls.append(("rebase-onto-default.sh", args, cwd, env, kw))
            record = os.path.join(cwd, ".tdd", "issue-12-branch-base")
            with open(record) as f:
                replaced = f.read()
            with open(record, "w") as f:
                f.write(args[1] + "\n")
            return 0, replaced, ""
        return super().__call__(name, *args, cwd=cwd, env=env, **kw)


def test_5598_a_carried_rebase_that_lost_its_wait_record_and_ends_with_no_verdict_restores_the_base_before_the_conflict(
        resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Recorded(waits={"verdict-rebase": [1], "revise-rebase": [3]}))
    assert (code, out.splitlines()[-1]) == (3, "waiting on revise-rebase")
    os.remove(resume.wt / ".tdd" / "issue-12-resume-rebase-wait")

    code, out, err, fake = resume(fake=Recorded(waits={"verdict-rebase": [2]}))

    assert ("git", ("reset", "--hard", PRE)) in [(c[0], c[1]) for c in fake.calls]
    assert (fake.bails(), code) == ([("12", "no-verdict", "rebase")], 2)
    assert (resume.wt / ".tdd" / "issue-12-branch-base").read_text().strip() == BRANCH_BASE


def test_5598_a_restoring_resolved_call_that_exits_2_bails_no_verdict_with_a_note_naming_the_record_base_and_call(
        resume):
    class Refusing(Recorded):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            if os.path.basename(name) == "rebase-onto-default.sh" and args == ("--resolved", BRANCH_BASE):
                self.calls.append(("rebase-onto-default.sh", args, cwd, env, kw))
                return 2, "", ""
            return super().__call__(name, *args, cwd=cwd, env=env, **kw)

    _carry(resume)
    code, out, err, fake = resume(fake=Refusing(waits={"verdict-rebase": [1], "revise-rebase": [1]}))

    assert (fake.bails(), code) == ([("12", "no-verdict", "rebase")], 2)
    note = _note(resume)
    assert ".tdd/issue-12-branch-base" in note and BRANCH_BASE in note and "rebase-onto-default.sh" in note


def test_5336_a_resolved_re_record_that_exits_2_bails_no_verdict_with_no_verify_rebase_and_no_next_step(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("rebase-onto-default.sh", "--resolved"): (2, "")}))

    assert (fake.bails(), fake.launched(), code) == ([("12", "no-verdict", "rebase")], ["develop-rebase"], 2)
    assert "next-unchecked.sh" not in fake.names()


def test_5336_an_exit_3_during_a_rebase_leaf_resumes_that_wait_when_called_again_never_the_verdict_plan_path(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"develop-rebase": [3]}), verify_plan="owed")
    assert (code, out.splitlines()[-1]) == (3, "waiting on develop-rebase")

    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [3]}), verify_plan="owed")
    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-rebase")
    assert [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"] == [("develop-rebase",), ("verdict-rebase",)]
    assert "build-develop-prompt.sh" not in fake.names()

    code, out, err, fake = resume(fake=Rebase(), verify_plan="owed")
    assert [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"] == [("verdict-rebase",), ("verdict-plan",)]
    assert (code, fake.launched()) == (0, ["verdict-plan"])


def test_5336_a_verify_rebase_pass_publishes_re_records_and_marks_the_rebased_tip_once(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase())

    calls = [(c[0], c[1]) for c in fake.calls]
    assert ("push-branch.sh", ("--rebased-from=" + PRE,)) in calls
    assert ("tests-frozen.sh", ("rerecord-rebased", ".tdd/issue-12.md", PRE)) in calls
    assert ("event.sh", ("resume-rebase", "from=" + PRE, "rebased=" + ONTO)) in calls
    assert (code, fake.bails()) == (0, [])

    code, out, err, fake = resume(fake=Rebase())
    assert (code, fake.launched(), "push-branch.sh" in fake.names()) == (0, [], False)


def test_5336_a_verify_rebase_reject_with_budget_left_relaunches_the_rebase_leaf_with_the_reason(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1, 0]}))

    revise = [c[1] for c in fake.calls if c[0] == "build-develop-prompt.sh" and c[1][:1] == ("revise",)]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]
    assert [(r[1], r[-1]) for r in revise] == [("rebase", ".tdd/verify-rebase.reason")]
    assert ("git", "reset") not in [(c[0], c[1][:1][0] if c[1] else None) for c in fake.calls]
    assert (code, fake.bails()) == (0, [])


def test_5336_verify_rebase_rejects_past_the_budget_reset_re_record_the_replaced_base_and_bail_unresolved(
        resume, monkeypatch):
    monkeypatch.setenv("REVISE_BUDGET", "1")
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1]}))

    calls = [(c[0], c[1]) for c in fake.calls]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "revise-rebase", "verdict-rebase"]
    assert calls.index(("git", ("reset", "--hard", PRE))) < calls.index(
        ("rebase-onto-default.sh", ("--resolved", BRANCH_BASE)))
    assert (fake.bails(), code, "push-branch.sh" in fake.names()) == ([("12", "rebase-unresolved", "rebase")], 1,
                                                                        False)
    assert "a/one.py" in _note(resume) and "b/two.md" in _note(resume)


def test_5336_a_verify_rebase_with_no_answer_resets_re_records_and_bails_no_verdict(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [2]}))

    calls = [(c[0], c[1]) for c in fake.calls]
    assert ("git", ("reset", "--hard", PRE)) in calls
    assert ("rebase-onto-default.sh", ("--resolved", BRANCH_BASE)) in calls
    assert (fake.bails(), code) == ([("12", "no-verdict", "rebase")], 2)


def test_5336_a_revise_rebase_that_fails_resets_re_records_the_replaced_base_and_bails_unresolved(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase(waits={"verdict-rebase": [1], "revise-rebase": [1]}))

    calls = [(c[0], c[1]) for c in fake.calls]
    assert fake.launched() == ["develop-rebase", "verdict-rebase", "revise-rebase"]
    assert ("git", ("reset", "--hard", PRE)) in calls
    assert ("rebase-onto-default.sh", ("--resolved", BRANCH_BASE)) in calls
    assert (fake.bails(), code, "push-branch.sh" in fake.names()) == ([("12", "rebase-unresolved", "rebase")], 1,
                                                                        False)


def test_5336_a_verify_rebase_pass_whose_frozen_tests_need_no_re_record_still_settles_the_rebased_tip(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (3, "")}))

    assert (code, fake.bails()) == (0, [])
    assert (resume.wt / ".tdd" / "issue-12-resume-rebased").read_text().strip() == PRE


def test_6484_a_carried_rebase_whose_re_record_exits_1_launches_verdict_test_change_over_the_named_cases(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text(
        "".join("body: tests/t.py\t%s\t0\n" % case for case in ("test_a", "test_b", "test_c")))
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    launches = [c[1][c[1].index("test-change"):] for c in fake.calls
                if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    assert launches == [("test-change", ".tdd/issue-12-spec.md", "tests/t.py::test_a", "tests/t.py::test_c")]


def test_6484_the_test_change_verdict_leaf_resume_start_launches_is_handed_the_runs_issue_number(resume, monkeypatch):
    _carry(resume)
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [3]}))

    handed = [(env or {}).get("VERI_ISSUE") for script, args, _, env, _ in fake.calls
              if script == "detach-leaf.sh" and args[1:2] == ("verdict-test-change",)]
    assert handed == ["12"]


def test_6484_the_test_change_verdict_resume_start_launches_is_given_the_runs_recorded_branch_base(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [3]}))

    bases = [c[1][c[1].index("--branch-base") + 1] for c in fake.calls
             if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    assert bases == [BRANCH_BASE]


def test_6484_a_carried_rebase_whose_re_record_exits_1_naming_no_recorded_case_stops_launching_no_test_change(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    refused = "test_ghost (%s)\n" % step

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    assert (code, out.splitlines()[-1].split()[:3], fake.launched()) == (
        1, ["stopped", "at", "4"], ["develop-rebase", "verdict-rebase"])


@pytest.mark.parametrize("rerecorded", [2, 4])
def test_6484_a_carried_rebase_whose_re_record_exits_other_than_0_1_or_3_stops_launching_no_test_change(
        resume, rerecorded):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    refused = "test_a (%s)\n" % step

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (rerecorded, refused)}))

    assert (fake.launched(), code, out.splitlines()[-1].split()[:3]) == (
        ["develop-rebase", "verdict-rebase"], rerecorded, ["stopped", "at", "4"])


def test_6484_a_carried_rebase_whose_re_record_exits_1_adds_the_pre_rebase_sha_to_rebased_from_before_the_launch(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    earlier = "d" * 40
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text(earlier + "\n")
    held_at_launch = []

    class Spy(Rebase):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "verdict-test-change":
                held_at_launch.append(record.read_text().split())
            return super().__call__(name, *args, **kw)

    resume(fake=Spy({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    assert held_at_launch == [[earlier, PRE]]


def test_6484_on_a_test_change_pass_after_a_carried_rebase_the_named_cases_are_re_recorded_with_the_reason(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text(
        "".join("body: tests/t.py\t%s\t0\n" % case for case in ("test_a", "test_b", "test_c")))
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)
    reason = "PASS: main moved the check, and test_b still makes it"

    class Judged(Rebase):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "verdict-test-change":
                (resume.wt / ".tdd" / "verify-test-change.reason").write_text(reason)
            return super().__call__(name, *args, **kw)

    code, out, err, fake = resume(fake=Judged({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert approvals == [("rerecord-approved", ".tdd/issue-12.md", "--approval", reason,
                          "tests/t.py::test_a", "tests/t.py::test_c")]


def test_6484_on_a_test_change_pass_after_a_carried_rebase_the_comment_follows_the_re_record_with_the_judged_ids(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text(
        "".join("body: tests/t.py\t%s\t0\n" % case for case in ("test_a", "test_b", "test_c")))
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}))

    acted = [(c[0], c[1][:2]) if c[0] == "tests-frozen.sh" else (c[0], c[1])
             for c in fake.calls
             if (c[0], c[1][:1]) == ("tests-frozen.sh", ("rerecord-approved",))
             or (c[0], c[1][1:2]) == ("comment.sh", ("test-change",))]
    assert acted == [("tests-frozen.sh", ("rerecord-approved", ".tdd/issue-12.md")),
                     ("comment.sh", ("12", "test-change", "tests/t.py::test_a", "tests/t.py::test_c"))]


def test_6484_on_a_test_change_pass_after_a_carried_rebase_the_same_call_settles_the_next_step_and_the_pr(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    settled = "step=two ⟦criterion 2⟧\npr_url=%s\nverify_plan=skip\n" % PR_URL
    assert (code, out.endswith(settled)) == (0, True)
    assert (resume.wt / ".tdd" / "issue-12-resume-start").read_text() == settled


def test_6484_once_every_case_of_a_carried_rebase_is_settled_rebased_from_is_removed(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    assert (code, (resume.wt / ".tdd" / "issue-12-rebased-from").exists()) == (0, False)


@pytest.mark.parametrize("verdict", [1, 2])
def test_6484_on_a_test_change_verdict_other_than_0_after_a_carried_rebase_nothing_is_re_recorded(resume, verdict):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: test_a lost its check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [verdict]}))

    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert (fake.launched()[-1], approvals) == ("verdict-test-change", [])


@pytest.mark.parametrize("verdict", [1, 2])
def test_6484_on_a_test_change_verdict_other_than_0_after_a_carried_rebase_no_test_change_comment_is_posted(
        resume, verdict):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: test_a lost its check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [verdict]}))

    comments = [c[1] for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] == ("test-change",)]
    assert (fake.launched()[-1], comments) == ("verdict-test-change", [])


def test_6484_after_a_carried_rebase_a_rerecord_approved_that_exits_2_stops_at_4_with_no_comment_and_nothing_settled(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step),
                                               ("tests-frozen.sh", "rerecord-approved"): (2, "")}))

    comments = [c[1] for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] == ("test-change",)]
    assert (code, out.splitlines()[-1].split()[:3], comments) == (2, ["stopped", "at", "4"], [])
    assert not (resume.wt / ".tdd" / "issue-12-resume-start").exists()


def test_6484_after_a_carried_rebase_a_test_change_verdict_exit_outside_0_to_3_stops_at_4_rerecording_nothing(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [4]}))

    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert (code, out.splitlines()[-1].split()[:3], approvals) == (4, ["stopped", "at", "4"], [])


def test_6484_after_a_carried_rebase_a_verdict_test_change_that_exits_2_bails_no_verdict_and_stops_at_4(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [2]}))

    assert (code, out.splitlines()[-1], fake.bails()) == (
        2, "stopped at 4 bailed no-verdict", [("12", "no-verdict", "test-change")])
    approvals = [c[1] for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert (approvals, "add-ledger-step.sh" in fake.names()) == ([], False)
    assert (resume.wt / ".tdd" / "issue-12.md").read_text() == LEDGER


def test_6484_the_no_verdict_bail_for_test_change_carries_the_verdicts_reason_file_as_its_note(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                              waits={"verdict-test-change": [2]}))

    bails = [c[1] for c in fake.calls if c[0] == "bail.sh"]
    assert bails == [("12", "no-verdict", "test-change", "--note-file", ".tdd/verify-test-change.reason")]


def test_6484_after_a_carried_rebase_a_failing_no_verdict_bail_for_test_change_stops_at_that_bail_call(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    code, out, err, fake = resume(fake=Rebase(
        {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), ("bail.sh", None): (1, "")},
        waits={"verdict-test-change": [2]}))

    assert (code, out.splitlines()[-1], fake.names()[-1]) == (
        1, "stopped at 4 bail.sh 12 no-verdict test-change --note-file .tdd/verify-test-change.reason exit 1",
        "bail.sh")


def test_6484_after_a_carried_rebase_a_verdict_test_change_that_exits_2_under_a_stop_now_stops_without_bailing(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("no verdict line")

    class StoppedDuringVerdict(Rebase):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "wait-leaf.sh" and args[0] == "verdict-test-change":
                self.answers[("stop-requested.sh", None)] = (0, "now\n")
            return answer

    code, out, err, fake = resume(fake=StoppedDuringVerdict(
        {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}, waits={"verdict-test-change": [2]}))

    assert (code, fake.bails()) == (2, [])


@pytest.mark.parametrize("answers, waits", [
    ({}, {"verdict-test-change": [2]}),
    ({("tests-frozen.sh", "rerecord-approved"): (2, "")}, {}),
], ids=["verdict-test-change", "rerecord-approved"])
def test_6484_after_a_carried_rebase_a_case_left_unsettled_by_an_exit_2_keeps_rebased_from(resume, answers, waits):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase(
        {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), **answers}, waits=waits))

    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    assert (code, record.exists() and record.read_text().split()) == (2, [PRE])


def test_6484_called_again_while_the_test_change_verdict_of_a_carried_rebase_runs_it_only_waits_for_it(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    code, out, err, fake = resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    waits = [c[1][:1] for c in fake.calls if c[0] == "wait-leaf.sh"]
    assert (waits, fake.launched(), "push-branch.sh" in fake.names(), code) == (
        [("verdict-test-change",)], [], False, 3)


def test_6484_the_call_that_settles_a_waiting_test_change_verdict_records_the_rebased_tip_and_drops_the_kept_base(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    rebased, kept = (resume.wt / ".tdd" / ("issue-12-resume-%s" % name) for name in ("rebased", "rebase-base"))
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))
    assert (rebased.exists(), kept.exists()) == (False, True)

    code, out, err, fake = resume(fake=Rebase(answers))

    assert (code, rebased.exists() and rebased.read_text().split(), kept.exists()) == (0, [PRE], False)


def test_6484_the_call_that_settles_a_waiting_test_change_verdict_re_records_without_pushing_or_launching_again(
        resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    code, out, err, fake = resume(fake=Rebase(answers))

    approved = [c for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][0] == "rerecord-approved"]
    assert (fake.launched(), "push-branch.sh" in fake.names(), len(approved), code) == ([], False, 1, 0)


@pytest.mark.parametrize("put_back, judged, added", [
    (("test_a",), [("tests/t.py::test_c",)], ["tests/t.py::test_c"]),
    (("test_a", "test_c"), [], []),
], ids=["one-left", "none-left"])
def test_6484_after_a_carried_rebase_a_case_an_unticked_puts_back_step_names_is_left_out_of_the_judgement(
        resume, monkeypatch, put_back, judged, added):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("".join("body: tests/t.py\t%s\t0\n" % c for c in ("test_a", "test_c")))
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: a check was lost")
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER + "".join(
        "- [ ] put it back ⟦puts-back: tests/t.py::%s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n" % c for c in put_back))
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\ntest_c (%s)\n" % (step, step))},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    launches = [c[1][c[1].index("test-change") + 2:] for c in fake.calls
                if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    steps = [arg.split("⟦puts-back: ")[1].split("⟧")[0]
             for c in fake.calls if c[0] == "add-ledger-step.sh" for arg in c[1] if "⟦puts-back: " in arg]
    assert (launches, steps) == (judged, added)
    assert ("tests-frozen.sh", ("rerecord-rebased", ".tdd/issue-12.md", PRE)) in [(c[0], c[1]) for c in fake.calls]
    settled = "step=two ⟦criterion 2⟧\npr_url=%s\nverify_plan=skip\n" % PR_URL
    assert (code, out.endswith(settled)) == (0, True)


def test_6484_after_a_carried_rebase_cases_all_named_by_unticked_puts_back_steps_still_add_the_pre_rebase_sha(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12.md").write_text(
        LEDGER + "- [ ] put it back ⟦puts-back: tests/t.py::test_a⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n")
    earlier = "d" * 40
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text(earlier + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    assert (code, "verdict-test-change" in fake.launched(), record.read_text().split()) == (0, False, [earlier, PRE])


def test_6484_with_no_carried_conflict_a_left_rebased_from_is_re_recorded_and_judged_before_the_step_is_picked(resume):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12-rebased-from").write_text("d" * 40 + "\n" + PRE + "\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}))

    acted = []
    for name, args in [c[:2] for c in fake.calls]:
        if (name, args[:1]) == ("tests-frozen.sh", ("rerecord-rebased",)):
            acted.append((name, args[-1]))
        elif name == "detach-leaf.sh" and args[1] == "verdict-test-change":
            acted.append((args[1], args[args.index("test-change") + 2:]))
        elif name == "next-unchecked.sh":
            acted.append((name,))
    assert acted == [("tests-frozen.sh", PRE), ("verdict-test-change", ("tests/t.py::test_a",)),
                     ("next-unchecked.sh",)]


def test_6484_called_again_while_the_test_change_verdict_of_a_left_rebased_from_runs_it_only_waits_for_it(resume):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12-rebased-from").write_text(PRE + "\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("PASS: main moved the check")
    answers = {("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)}
    resume(fake=Rebase(answers, waits={"verdict-test-change": [3]}))

    code, out, err, fake = resume(fake=Rebase(answers, waits={"verdict-test-change": [0]}))

    calls = [(c[0], c[1][0]) for c in fake.calls if c[0] in ("wait-leaf.sh", "tests-frozen.sh")]
    assert (calls, fake.launched(), code) == (
        [("wait-leaf.sh", "verdict-test-change"), ("tests-frozen.sh", "rerecord-approved")], [], 0)


def test_6565_a_stop_at_the_test_change_verdict_launch_of_resume_start_names_sub_step_4(resume):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12-rebased-from").write_text(PRE + "\n")

    code, out, _, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step),
                                             ("stop-requested.sh", None): (0, "now\n")}))

    assert (code, out.splitlines()[-1], fake.launched()) == (1, "stopped at 4 stop-requested.sh exit 0 now", [])


@pytest.mark.parametrize("rerecorded", [0, 3])
def test_6484_a_left_rebased_from_with_no_case_left_to_judge_is_removed_and_the_step_picked(resume, rerecorded):
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.parent.mkdir(exist_ok=True)
    record.write_text("d" * 40 + "\n" + PRE + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (rerecorded, "")}))

    assert (code, fake.launched(), record.exists(), "next-unchecked.sh" in fake.names()) == (0, [], False, True)


@pytest.mark.parametrize("exit_code, refused", [(2, ""), (5, ""), (1, "test_b (a step with no record)\n")],
                         ids=["no answer", "other code", "no recorded case"])
def test_6484_a_left_rebased_from_whose_rerecord_gives_no_case_to_judge_stops_at_4_and_is_kept(resume, exit_code,
                                                                                              refused):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text("d" * 40 + "\n" + PRE + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (exit_code, refused)}))

    assert (code, out.splitlines()[-1].startswith("stopped at 4 "), fake.launched(), record.read_text()) == (
        exit_code, True, [], "d" * 40 + "\n" + PRE + "\n")


def test_6484_a_re_record_refusal_with_no_case_to_judge_stops_naming_the_rerecord_rebased_call_and_its_exit_code(
        resume):
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.parent.mkdir(exist_ok=True)
    record.write_text(PRE + "\n")

    code, out, err, fake = resume(fake=Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "")}))

    assert out.splitlines()[-1] == "stopped at 4 tests-frozen.sh rerecord-rebased .tdd/issue-12.md %s exit 1" % PRE


@pytest.mark.parametrize("failing", [("git", "rev-parse"), ("ledger-steps.sh", "current-or-last-done"),
                                     ("build-develop-prompt.sh", "rebase")])
def test_5336_a_rebase_input_that_cannot_be_read_stops_exit_2_launching_no_rebase_leaf(resume, failing):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({failing: (2, "")}))

    assert (code, fake.launched(), fake.bails()) == (2, [], [])
    assert out.splitlines()[-1].startswith("stopped at 4 ")


def test_5945_a_last_done_call_that_exits_other_than_0_or_3_stops_exit_2_launching_no_rebase_leaf(resume):
    _carry(resume)
    code, out, err, fake = resume(fake=Rebase({("ledger-steps.sh", "last-done"): (2, "")}))

    assert (code, fake.launched(), fake.bails()) == (2, [], [])
    assert out.splitlines()[-1].startswith("stopped at 4 ")


def test_5944_the_ledger_baseline_is_read_from_this_issues_plan_commit_not_another_issues_newer_one(resume):
    own, other = "a" * 40, "7" * 40

    class TwoIssues(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "ledger-growth.sh" and args[:1] == ("plan-sha",):
                self.calls.append(("ledger-growth.sh", args, kw.get("cwd"), kw.get("env"), kw))
                return 0, (own if args[1:] == ("12",) else other) + "\n", ""
            return super().__call__(name, *args, **kw)

    code, out, err, fake = resume(fake=TwoIssues())

    assert fake.call("git", "show")[1] == ("show", own + ":.tdd/issue-12.md")


@pytest.mark.parametrize("verify_plan", ["owed", "skip"])
def test_6354_a_run_start_record_older_than_the_preflight_file_is_exit_2_before_any_inner_call(resume, verify_plan):
    preflight = resume.wt / ".tdd" / "issue-12-preflight"
    record = resume.wt / ".tdd" / "issue-12-run-start"
    preflight.write_text("worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n" % resume.wt)
    record.write_text("run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=%s\n" % verify_plan)
    os.utime(record, (1000000, 1000000))
    os.utime(preflight, (1001000, 1001000))

    code, out, err, fake = resume()

    assert (code, fake.calls) == (2, [])
    assert ".tdd/issue-12-run-start" in err and "run-start.sh" in err


@pytest.mark.parametrize("record_time", [1001000, 1002000], ids=["equal", "newer"])
def test_6354_a_run_start_record_as_new_as_the_preflight_file_or_newer_is_used_also_after_an_exit_3(resume, record_time):
    preflight = resume.wt / ".tdd" / "issue-12-preflight"
    record = resume.wt / ".tdd" / "issue-12-run-start"
    preflight.write_text("worktree=%s\nfast_cmd=make unit\ndefault_branch=main\nrun=resume\n" % resume.wt)
    record.write_text("run=resume\nspec=.tdd/issue-12-spec.md\nverify_plan=owed\n")
    os.utime(preflight, (1001000, 1001000))
    os.utime(record, (record_time, record_time))

    code, out, err, fake = resume(answers={("wait-leaf.sh", None): (3, "")})

    assert (code, out.splitlines()[-1], "detach-leaf.sh" in fake.names()) == (3, "waiting on verdict-plan", True)

    code, out, err, fake = resume()

    assert [(c[0], c[1][:1]) for c in fake.calls] == [("wait-leaf.sh", ("verdict-plan",)), ("comment.sh", ("12",))]
    assert (code, out.splitlines()[-1]) == (0, "verify_plan=PASS")


def test_6484_after_a_reject_of_a_carried_rebase_the_added_step_is_the_one_picked_and_settled(resume):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("REJECT: tests/t.py::test_a lost its check")

    class Rejected(Rebase):
        """add-ledger-step.sh inserts before its anchor, and next-unchecked.sh picks from the ledger it is fed."""

        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "add-ledger-step.sh":
                path, _, anchor, text = args
                ledger = resume.wt / path
                added = "- [ ] %s ⟦criterion 2⟧\n" % text
                ledger.write_text("".join(added + line if anchor in line else line
                                          for line in ledger.read_text().splitlines(True)))
                (resume.wt / ".tdd" / "issue-12-added.md").write_text(added)
            if os.path.basename(name) == "next-unchecked.sh":
                unchecked = [line[len("- [ ] "):] for line in kw["stdin"].splitlines() if line.startswith("- [ ] ")]
                return 0, unchecked[0] + "\n", ""
            return answer

    code, out, err, fake = resume(fake=Rejected({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                                                waits={"verdict-test-change": [1]}))

    picked = [line for line in out.splitlines() if line.startswith("step=")]
    assert (code, ["⟦puts-back: tests/t.py::test_a⟧" in line for line in picked]) == (0, [True])
    assert picked[0] + "\n" in (resume.wt / ".tdd" / "issue-12-resume-start").read_text()


def test_6484_after_a_carried_rebase_a_reject_naming_some_cases_puts_back_those_and_judges_the_rest(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("".join("body: tests/t.py\t%s\t0\n" % c for c in ("test_a", "test_c")))
    refused = "test_a (%s)\ntest_c (%s)\n" % (step, step)
    reasons = ["REJECT: tests/t.py::test_a lost its check", "PASS: main moved the check"]

    class Judged(Rebase):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "verdict-test-change":
                (resume.wt / ".tdd" / "verify-test-change.reason").write_text(reasons.pop(0))
            return super().__call__(name, *args, **kw)

    fake = Judged({("tests-frozen.sh", "rerecord-rebased"): (1, refused)}, waits={"verdict-test-change": [1, 0]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    resume(fake=fake)

    put_back = [arg.split("⟦puts-back: ")[1].split("⟧")[0]
                for c in fake.calls if c[0] == "add-ledger-step.sh" for arg in c[1] if "⟦puts-back: " in arg]
    judged = [c[1][c[1].index("test-change") + 2:] for c in fake.calls
              if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-test-change"]
    assert (put_back, judged) == (
        ["tests/t.py::test_a"], [("tests/t.py::test_a", "tests/t.py::test_c"), ("tests/t.py::test_c",)])
    approved_after_reject = [c[1][4:] for c in fake.calls
                             if c[0] == "tests-frozen.sh" and c[1][:1] == ("rerecord-approved",)]
    assert approved_after_reject == [("tests/t.py::test_c",)]


def test_6484_after_a_carried_rebase_a_reject_of_a_case_a_ticked_puts_back_step_names_bails_revise_exhausted(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    case = "tests/t.py::test_a"
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER.replace(
        "- [ ] two", "- [x] put it back ⟦puts-back: %s⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n- [ ] two" % case))
    reason = "the merge dropped the assert on the total"
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\nVERDICT: REJECT\n")
    notes = []

    class ReadsTheBailNote(Rebase):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            if os.path.basename(name) == "bail.sh" and "--note-file" in args:
                with open(os.path.join(cwd, args[args.index("--note-file") + 1])) as note:
                    notes.append(note.read())
            return super().__call__(name, *args, cwd=cwd, env=env, **kw)

    fake = ReadsTheBailNote({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                            waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    added = [c[1] for c in fake.calls if c[0] == "add-ledger-step.sh"]
    assert (code, out.splitlines()[-1], fake.bails(), len(added),
            [(case in note, reason in note) for note in notes]) == (
        1, "stopped at 4 bailed revise-exhausted", [("12", "revise-exhausted", "test-change")], 0, [(True, True)])


def test_6565_a_failing_bail_sh_after_a_second_reject_still_stops_resume_start_bailed_revise_exhausted(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "issue-12.md").write_text(LEDGER.replace(
        "- [ ] two",
        "- [x] put it back ⟦puts-back: tests/t.py::test_a⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n- [ ] two"))
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), ("bail.sh", None): (7, "")},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    assert (code, out.splitlines()[-1], fake.bails()) == (
        1, "stopped at 4 bailed revise-exhausted", [("12", "revise-exhausted", "test-change")])


def test_6484_a_resume_reject_that_names_every_judged_case_keeps_the_rebased_from_file(resume, monkeypatch):
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    record = resume.wt / ".tdd" / "issue-12-rebased-from"
    record.write_text(PRE + "\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step)},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, _, _, _ = resume(fake=fake)

    added = [c for c in fake.calls if c[0] == "add-ledger-step.sh"]
    assert (code, len(added), record.exists() and set(record.read_text().split())) == (0, 1, {PRE})


def test_6484_after_a_carried_rebase_a_failing_add_ledger_step_after_a_reject_stops_at_4(resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step),
                   ("add-ledger-step.sh", None): (2, "")}, waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    assert (code, out.splitlines()[-1].startswith("stopped at 4 "), "add-ledger-step.sh" in fake.names()) == (
        2, True, True)


@pytest.mark.parametrize("verb", ["add", "commit"])
def test_6484_after_a_carried_rebase_a_failing_git_add_or_commit_of_the_put_back_step_stops_at_4(
        resume, monkeypatch, verb):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("body: tests/t.py\ttest_a\t0\n")
    (resume.wt / ".tdd" / "verify-test-change.reason").write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")
    fake = Rebase({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\n" % step), ("git", verb): (1, "")},
                  waits={"verdict-test-change": [1]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, out, _, _ = resume(fake=fake)

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 4 git %s " % verb), "next-unchecked.sh" in fake.names()) == (
        2, True, False)


def test_6484_after_a_carried_rebase_a_reject_leaving_unnamed_a_case_with_a_ticked_puts_back_step_does_not_bail(
        resume, monkeypatch):
    _carry(resume)
    step = LEDGER.splitlines()[2][len("- [x] "):]
    record_path = importlib.import_module("frozen_record").record_path
    (resume.wt / record_path(step)).write_text("".join("body: tests/t.py\t%s\t0\n" % c for c in ("test_a", "test_c")))
    (resume.wt / ".tdd" / "issue-12.md").write_text(
        LEDGER + "- [x] put it back ⟦puts-back: tests/t.py::test_c⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n")
    reason = resume.wt / ".tdd" / "verify-test-change.reason"
    reason.write_text("tests/t.py::test_a lost its check\nVERDICT: REJECT\n")

    class PassesTheSecondJudgement(Rebase):
        def __call__(self, name, *args, **kw):
            answer = super().__call__(name, *args, **kw)
            if os.path.basename(name) == "wait-leaf.sh" and args[0] == "verdict-test-change" and answer[0] == 0:
                reason.write_text("VERDICT: PASS\n")
            return answer

    fake = PassesTheSecondJudgement({("tests-frozen.sh", "rerecord-rebased"): (1, "test_a (%s)\ntest_c (%s)\n"
                                                                              % (step, step))},
                                    waits={"verdict-test-change": [1, 0]})
    monkeypatch.setattr(importlib.import_module("preflight_support"), "run_script", fake)

    code, _, _, _ = resume(fake=fake)

    approved = [arg for c in fake.calls if c[0] == "tests-frozen.sh" and c[1][0] == "rerecord-approved"
                for arg in c[1] if arg.startswith("tests/t.py::")]
    assert (code, fake.bails(), approved) == (0, [], ["tests/t.py::test_c"])
