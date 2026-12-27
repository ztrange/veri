"""In-process cases for veri/plan_publish.py, the module plan-publish.sh is a shim over (PRD 027.3, #4025)."""
import contextlib
import importlib
import io
import json
import os
import re

import pytest

PLAN_SHA = "c" * 40
PR_URL = "https://github.com/o/r/pull/77"
TITLE = "WIP: feat: a thing (#12)"
LEDGER = ("# Plan for #12\n\n- [ ] one ⟦diff-checked⟧ ⟦criterion 1⟧\n"
          "- [ ] two ⟦diff-checked⟧ ⟦criterion 2⟧\n")


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, first argument or None) -> (code, stdout)."""

    def __init__(self, answers=None, porcelain=" M .tdd/issue-12.md\n", pr=""):
        self.answers, self.calls, self.porcelain, self.pr = dict(answers or {}), [], porcelain, pr

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, first), (code, out) in self.answers.items():
            if base == script and (first is None or args[:1] == (first,)):
                return code, out, ""
        if base == "ledger-steps.sh":
            return 0, ("1\topen\tdiff-checked\t0\t0\t1\tone ⟦diff-checked⟧\n"
                       "2\topen\tdiff-checked\t0\t0\t2\ttwo ⟦diff-checked⟧\n"), ""
        if base == "git" and args == ("status", "--porcelain", "--untracked-files=all"):
            return 0, self.porcelain, ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, PLAN_SHA + "\n", ""
        if base == "git" and args == ("branch", "--show-current"):
            return 0, "tdd/12-a-thing\n", ""
        if base == "stack-branch.sh":
            return 3, "", ""
        if base == "gh" and args[1].startswith("repos/{owner}/{repo}/pulls?head="):
            return 0, self.pr, ""
        if base == "gh" and args[1] == "repos/{owner}/{repo}/pulls":
            return 0, PR_URL + "\n", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return 1, "3\n", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


BRANCH_BASE = "abc1234"  # the run's recorded branch base (#4375)


@pytest.fixture
def publish(monkeypatch, run_cli, tmp_path):
    """publish(answers=None, fake=None, missing=()) runs plan-publish for issue 12 from the main tree, the run's
    worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    plan_publish = importlib.import_module("veri.plan_publish")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    title = tmp_path / "title.txt"

    def go(answers=None, fake=None, missing=(), argv=None):
        files = {"branch_base": (wt / ".tdd" / "issue-12-branch-base", BRANCH_BASE + "\n"),
                 "main_branch_base": (tmp_path / ".tdd" / "issue-12-branch-base", BRANCH_BASE + "\n"),
                 "preflight": (wt / ".tdd" / "issue-12-preflight",
                               "worktree=%s\nfast_cmd=make unit\nfull_cmd=make test\ndefault_branch=main\nrun=fresh\n" % wt),
                 "ledger": (wt / ".tdd" / "issue-12.md", LEDGER), "title": (title, TITLE + "\n")}
        for key, (path, text) in files.items():
            if key not in missing and not path.exists():
                path.write_text(text)
        fake = fake or Fake(answers)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(plan_publish, list(argv if argv is not None else ("12", str(title))),
                                 cwd=str(tmp_path))
        return code, out, err, fake

    go.wt, go.title = wt, title
    return go


def test_4025_no_argument_prints_the_usage_and_exits_2_with_no_inner_call(publish):
    code, out, err, fake = publish(argv=())

    assert (code, "plan-publish.sh <n> <title-file>" in err, fake.calls) == (2, True, [])
    here = os.path.dirname(importlib.import_module("veri.plan_publish").__file__)
    assert os.path.exists(os.path.join(here, "..", "plan-publish.sh"))


@pytest.mark.parametrize("missing, named", [("preflight", ".tdd/issue-12-preflight"), ("ledger", ".tdd/issue-12.md"),
                                            ("title", "title.txt")])
def test_4025_a_missing_input_is_exit_2_before_any_inner_call_named_on_stderr(publish, missing, named):
    code, out, err, fake = publish(missing=(missing,))

    assert (code, fake.calls) == (2, [])
    assert named in err


def _seq(fake):
    return [(c[0], c[1][:2]) for c in fake.calls]


def _pr_call(fake):
    return next(c[1] for c in fake.calls if c[0] == "gh" and c[1][1] == "repos/{owner}/{repo}/pulls")


WAITING = {("wait-leaf.sh", None): (3, "")}


def test_4025_it_checks_scope_commits_the_ledger_alone_pushes_opens_the_draft_pr_and_posts_both_comments_in_order(
        publish):
    code, out, err, fake = publish(answers=WAITING)

    front = _seq(fake)[:15]
    assert front == [
        ("scope-check.sh", (".tdd/issue-12.md", ".")), ("ledger-steps.sh", ()), ("git", ("status", "--porcelain")),
        ("git", ("add", ".tdd/issue-12.md")), ("git", ("commit", "-m")), ("git", ("rev-parse", "HEAD")),
        ("push-branch.sh", ()), ("git", ("branch", "--show-current")),
        ("gh", ("api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing")), ("stack-branch.sh", ()),
        ("event.sh", ("stage-start", "stage=draft-pr")), ("gh", ("api", "repos/{owner}/{repo}/pulls")),
        ("event.sh", ("stage-end", "stage=draft-pr")), ("comment.sh", ("12", "plan")),
        ("gh", ("api", "repos/{owner}/{repo}/issues/12/comments"))]
    assert fake.call("git", "commit")[1] == ("commit", "-m", "plan: scope #12 into 2 steps (#12)")
    assert fake.call("ledger-steps.sh")[4]["stdin"] == LEDGER
    assert {c[2] for c in fake.calls} == {str(publish.wt)}


def test_4025_the_draft_pr_call_is_step_2_3s_with_the_title_files_text_and_the_marked_closes_body(publish):
    code, out, err, fake = publish(answers=WAITING)

    assert _pr_call(fake) == (
        "api", "repos/{owner}/{repo}/pulls", "-F", "draft=true", "-f", "base=main", "-f", "head=tdd/12-a-thing",
        "-f", "title=" + TITLE, "-f", "body=<!-- veri:run-body -->\nCloses #12 — work in progress: 2 steps planned. "
        "The ledger .tdd/issue-12.md is the source of truth.\n<!-- /veri:run-body -->", "-q", ".html_url")


def test_4025_a_stack_branch_is_the_draft_prs_base(publish):
    code, out, err, fake = publish(answers={**WAITING, ("stack-branch.sh", None): (0, "stack\n")})

    assert _pr_call(fake)[5] == "base=stack"


def test_4025_an_existing_pr_for_the_branch_opens_no_second_one(publish):
    code, out, err, fake = publish(fake=Fake(pr=PR_URL + "\n"))

    assert not [c for c in fake.calls if c[0] == "gh" and c[1][1] == "repos/{owner}/{repo}/pulls"]
    assert "stack-branch.sh" not in fake.names()
    settled = [line for line in out.splitlines() if line.startswith("pr_")]
    assert (code, settled) == (0, ["pr_url=" + PR_URL, "pr_number=77"])


def test_4025_the_start_comment_names_the_branch_the_worktree_the_step_count_and_blind_verification(publish):
    code, out, err, fake = publish(answers=WAITING)

    body = next(c[1] for c in fake.calls if c[0] == "gh" and c[1][1].endswith("/comments"))[-1]
    assert body.startswith("body=")
    assert all(part in body for part in ("tdd/12-a-thing", ".tdd/wt/12", "2 steps", "blind-verified"))
    assert str(publish.wt) not in body


@pytest.mark.parametrize("failing, where", [("scope-check.sh", "2.2"), ("push-branch.sh", "2.3"),
                                            ("stack-branch.sh", "2.3"), ("comment.sh", "2.4")])
@pytest.mark.parametrize("inner", [1, 2])
def test_4025_the_first_failing_call_stops_it_with_no_later_call(publish, failing, where, inner):
    code, out, err, fake = publish(answers={(failing, None): (inner, "")})

    assert (code, fake.names()[-1]) == (inner, failing)
    assert out.splitlines()[-1].startswith("stopped at %s %s" % (where, failing))
    if failing == "scope-check.sh":
        assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]


class _Failing(Fake):
    """Fake whose gh call to <suffix> fails with exit 1."""
    suffix = None

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "gh" and args[1].endswith(self.suffix):
            self.calls.append(("gh", args, kw.get("cwd"), kw.get("env"), kw))
            return 1, "", "HTTP 422\n"
        return super().__call__(name, *args, **kw)


def test_4025_a_failed_draft_pr_call_ends_its_stage_then_stops_at_2_3(publish):
    fake = _Failing()
    fake.suffix = "/pulls"
    code, out, err, fake = publish(fake=fake)

    assert fake.calls[-1][1][:3] == ("stage-end", "stage=draft-pr", "status=1")
    assert (code, out.splitlines()[-1].startswith("stopped at 2.3 gh api repos/{owner}/{repo}/pulls")) == (1, True)


def test_4025_a_failed_start_comment_stops_it_at_2b(publish):
    fake = _Failing()
    fake.suffix = "/comments"
    code, out, err, fake = publish(fake=fake)

    assert (code, out.splitlines()[-1].startswith("stopped at 2b gh api")) == (1, True)


@pytest.mark.parametrize("porcelain", [" M .tdd/issue-12.md\n?? stray.py\n", " M src/a.py\n"])
def test_4025_a_tree_listing_anything_but_the_ledger_before_the_plan_commit_stops_it_with_exit_1(publish, porcelain):
    code, out, err, fake = publish(fake=Fake(porcelain=porcelain))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2.2 tree-check")
    assert fake.calls[-1][:2] == ("git", ("status", "--porcelain", "--untracked-files=all"))


LAUNCH_TAIL = ("supervise.sh", "verdict-plan", "run-verdict.sh", "--branch-base", BRANCH_BASE, "plan",
               ".tdd/issue-12-spec.md", ".tdd/issue-12.md")


def _after_comments(fake):
    names = fake.names()
    return fake.calls[names.index("comment.sh") + 2:]


def test_4025_it_refreshes_the_spec_checks_for_a_stop_launches_verdict_plan_waits_and_comments_on_a_pass(publish):
    (publish.wt / ".tdd" / "verdict-plan.exit").write_text("1\n")
    (publish.wt / ".tdd" / "verdict-plan.pid").write_text("99\n")
    code, out, err, fake = publish()

    tail = _after_comments(fake)
    assert code == 0
    assert [(c[0], c[1]) for c in tail[:2]] == [("refresh-spec.sh", ("12", ".tdd/issue-12-spec.md")),
                                                ("stop-requested.sh", ())]
    launch = tail[2]
    assert launch[0] == "detach-leaf.sh"
    assert tuple(os.path.basename(a) if a.endswith(".sh") else a for a in launch[1]) == LAUNCH_TAIL
    assert all(os.path.isabs(a) for a in launch[1] if a.endswith(".sh"))
    assert (launch[3]["VERI_TEST_CMD"], launch[3]["VERI_ISSUE"]) == ("make unit", "12")
    assert "VERI_STEP" not in launch[3]
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/verify-plan.reason", ".tdd/verify-plan.err")
    assert [(c[0], c[1]) for c in tail[3:]] == [("wait-leaf.sh", ("verdict-plan",)), ("comment.sh", ("12", "verify-plan"))]
    assert not (publish.wt / ".tdd" / "verdict-plan.exit").exists()
    assert not (publish.wt / ".tdd" / "verdict-plan.pid").exists()


@pytest.mark.parametrize("refresh", [2, 3])
def test_4025_refresh_spec_exits_2_and_3_go_on(publish, refresh):
    code, out, err, fake = publish(answers={("refresh-spec.sh", None): (refresh, "")})

    assert (code, "detach-leaf.sh" in fake.names()) == (0, True)


def test_4025_refresh_spec_exit_1_stops_it_before_any_launch(publish):
    code, out, err, fake = publish(answers={("refresh-spec.sh", None): (1, "")})

    assert (code, fake.names()[-1], out.splitlines()[-1]) == (
        1, "refresh-spec.sh", "stopped at 2c refresh-spec.sh 12 .tdd/issue-12-spec.md exit 1")


@pytest.mark.parametrize("code, mode, launches", [(3, "", True), (0, "at-ledger\n", True), (0, "at-leaf\n", False),
                                                  (0, "now\n", False), (2, "", False)])
def test_4025_the_stop_check_before_the_launch(publish, code, mode, launches):
    got, out, err, fake = publish(answers={("stop-requested.sh", None): (code, mode)})

    assert ("detach-leaf.sh" in fake.names()) == launches
    if not launches:
        assert (got, fake.names()[-1]) == (2 if code == 2 else 1, "stop-requested.sh")
        assert out.splitlines()[-1].startswith("stopped at 2c stop-requested.sh")


@pytest.mark.parametrize("verdict", [1, 2])
def test_4025_a_reject_or_no_verdict_stops_it_before_the_verify_plan_comment(publish, verdict):
    code, out, err, fake = publish(answers={("wait-leaf.sh", None): (verdict, "")})

    assert (code, fake.names()[-1]) == (verdict, "wait-leaf.sh")
    assert out.splitlines()[-1] == "stopped at 2c wait-leaf.sh verdict-plan exit %d" % verdict
    assert not (publish.wt / ".tdd" / "issue-12-plan-publish").exists()


def test_4025_a_failed_launch_stops_it_with_its_code(publish):
    code, out, err, fake = publish(answers={("detach-leaf.sh", None): (2, "")})

    assert (code, fake.names()[-1]) == (2, "detach-leaf.sh")


def test_4025_exit_0_settles_the_plan_sha_steps_pr_and_verdict_and_prints_them_last(publish):
    code, out, err, fake = publish()

    expected = ["plan_sha=" + PLAN_SHA, "steps=2", "pr_url=" + PR_URL, "pr_number=77", "verify_plan=PASS"]
    assert code == 0
    assert (publish.wt / ".tdd" / "issue-12-plan-publish").read_text().splitlines() == expected
    assert out.splitlines()[-len(expected):] == expected


def test_4025_the_settled_file_is_run_state_the_ignore_rule_keeps_out_of_every_commit():
    import fnmatch
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE

    for name in (".tdd/issue-12-plan-publish", ".tdd/issue-12-plan-publish-wait"):
        assert fnmatch.fnmatch(name, rule[0]) and not fnmatch.fnmatch(name, rule[1].lstrip("!"))


def test_4025_it_launches_no_leaf_but_through_supervise(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (1, "3\n")})

    assert not {"run-leaf.sh", "run-verdict.sh", "claude", "supervise.sh"} & set(fake.names())
    assert [(c[1][1], os.path.basename(c[1][0])) for c in fake.calls if c[0] == "detach-leaf.sh"] == [
        ("develop-legacy", "supervise.sh"), ("verdict-plan", "supervise.sh")]


def test_4025_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line(publish):
    code, out, err, fake = publish(answers=WAITING)

    assert (code, out.splitlines()[-1]) == (3, "waiting on verdict-plan")
    assert not (publish.wt / ".tdd" / "issue-12-plan-publish").exists()


def _pid(publish, text):
    (publish.wt / ".tdd" / "conductor.pid").write_text(text)


def test_4025_called_again_after_an_exit_3_it_only_waits_again_then_comments_and_settles(publish):
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    first, _, _, before = publish(answers=WAITING)
    code, out, err, fake = publish(fake=Fake(pr=PR_URL + "\n"))

    assert (first, code) == (3, 0)
    assert [(c[0], c[1]) for c in fake.calls] == [("wait-leaf.sh", ("verdict-plan",)),
                                                   ("comment.sh", ("12", "verify-plan"))]
    assert (publish.wt / ".tdd" / "issue-12-plan-publish").read_text().splitlines()[:4] == [
        "plan_sha=" + PLAN_SHA, "steps=2", "pr_url=" + PR_URL, "pr_number=77"]
    assert not (publish.wt / ".tdd" / "issue-12-plan-publish-wait").exists()


def test_4025_the_wait_record_names_the_conductor_by_the_pid_and_start_time_its_pid_file_held(publish):
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    publish(answers=WAITING)

    record = json.loads((publish.wt / ".tdd" / "issue-12-plan-publish-wait").read_text())
    assert record["conductor"] == {"pid": "111", "started": "Tue Nov 17 07:00:00 2026"}


@pytest.mark.parametrize("second", ["222\nTue Nov 17 07:00:00 2026\n", "111\nTue Nov 17 08:00:00 2026\n", None],
                         ids=["another pid", "another start time", "no pid file"])
def test_4025_called_under_another_conductor_it_discards_the_record_and_starts_from_its_first_call(publish, second):
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    publish(answers=WAITING)
    if second is None:
        (publish.wt / ".tdd" / "conductor.pid").unlink()
    else:
        _pid(publish, second)
    code, out, err, fake = publish(answers=WAITING)

    assert fake.calls[0][:2] == ("scope-check.sh", (".tdd/issue-12.md", "."))


# Inner calls steps 2, 2b and 2c do not name, each by name with its reason.
NAMED_ELSEWHERE = {
    "stop-requested.sh": "FC8: the stop check *Launching a leaf* states before every leaf, which 2c defers to",
    "ledger-steps.sh": "PT2: <k> in step 2.2's subject is the step lines ledger-steps.sh prints",
}


def test_4025_every_inner_call_in_the_ordered_list_is_a_script_skill_md_steps_2_2b_and_2c_name(publish):
    from pathlib import Path
    plan_publish = importlib.import_module("veri.plan_publish")
    plan = (Path(plan_publish.__file__).resolve().parents[2] / "PLAN.md").read_text()
    steps = plan[plan.index("## 2. Scope & plan"):]
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (1, "3\n")})

    made = {os.path.basename(a) for c in fake.calls for a in (c[0], *c[1]) if a.endswith(".sh")}
    assert (code, {name for name in made if "$S/" + name not in steps and name not in NAMED_ELSEWHERE}) == (0, set())


def test_4025_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order(publish):
    code, out, err, fake = publish()

    made = []
    for name, args, *_ in fake.calls:
        if name not in ("git", "gh"):
            made.append(name)
        if name == "detach-leaf.sh":
            made += [os.path.basename(a) for a in args if a.endswith(".sh")]
    assert code == 0
    assert list(dict.fromkeys(made)) == [
        "scope-check.sh", "ledger-steps.sh", "push-branch.sh", "stack-branch.sh", "event.sh", "comment.sh",
        "refresh-spec.sh", "stop-requested.sh", "detach-leaf.sh",
        "supervise.sh", "run-verdict.sh", "wait-leaf.sh"]


def test_4025_every_inner_call_prints_its_name_and_exit_then_its_stdout_and_its_stderr(publish):
    class Marked(Fake):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            return code, out, "ERR<%d>\n" % len(self.calls)

    code, out, err, fake = publish(fake=Marked())

    scripts = os.path.normpath(os.path.join(os.path.dirname(importlib.import_module("veri.fused").__file__), ".."))
    lines = [re.sub(r" secs=\d+ ", " secs=N ", line) for line in out.splitlines()]
    wanted = [
        "scope-check.sh .tdd/issue-12.md . exit 0",
        "ledger-steps.sh exit 0",
        "git status --porcelain --untracked-files=all exit 0",
        "git add .tdd/issue-12.md exit 0",
        "git commit -m plan: scope #12 into 2 steps (#12) exit 0",
        "git rev-parse HEAD exit 0",
        "push-branch.sh exit 0",
        "git branch --show-current exit 0",
        "gh api repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing -q .[0].html_url // empty exit 0",
        "stack-branch.sh exit 3",
        "event.sh stage-start stage=draft-pr exit 0",
        "gh api repos/{owner}/{repo}/pulls -F draft=true -f base=main -f head=tdd/12-a-thing"
        " -f title=WIP: feat: a thing (#12) -f body=<!-- veri:run-body -->\\nCloses #12 — work in progress:"
        " 2 steps planned. The ledger .tdd/issue-12.md is the source of truth.\\n<!-- /veri:run-body -->"
        " -q .html_url exit 0",
        "event.sh stage-end stage=draft-pr status=0 secs=N exit 0",
        "comment.sh 12 plan exit 0",
        "gh api repos/{owner}/{repo}/issues/12/comments -f body=veri started on branch `tdd/12-a-thing`,"
        " worktree `.tdd/wt/12`: 2 steps planned. Each phase will be blind-verified. exit 0",
        "refresh-spec.sh 12 .tdd/issue-12-spec.md exit 0",
        "stop-requested.sh exit 3",
        "detach-leaf.sh %s/supervise.sh verdict-plan %s/run-verdict.sh --branch-base abc1234 plan"
        " .tdd/issue-12-spec.md .tdd/issue-12.md > .tdd/verify-plan.reason 2> .tdd/verify-plan.err exit 0"
        % (scripts, scripts),
        "wait-leaf.sh verdict-plan exit 0",
        "comment.sh 12 verify-plan exit 0",
    ]
    assert [line for line in wanted if line not in lines] == []
    heads = [lines.index(line) for line in wanted]
    assert code == 0
    assert heads == sorted(heads)
    assert len(wanted) == len(fake.calls)
    assert all("ERR<%d>" % i in err for i in range(1, len(fake.calls) + 1))
    assert lines[heads[0] + 1:heads[1]] == []


def test_4025_a_stop_handles_no_refusal_resets_nothing_and_spends_no_budget(publish):
    code, out, err, fake = publish(answers={("wait-leaf.sh", None): (1, "")})

    assert code == 1
    assert not {"classify-bail.sh", "preflight-refused.sh", "add-ledger-step.sh", "ledger-growth.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("bail",)]
    assert not [c for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] in (("bail",), ("park",))]
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("reset",), ("checkout",))]
    assert [c[1] for c in fake.calls if c[0] == "detach-leaf.sh"][0][1] == "verdict-plan"
    assert len([c for c in fake.calls if c[0] == "detach-leaf.sh"]) == 1
    assert not any(k.startswith(("REVISE_BUDGET", "VERI_STUCK", "VERI_REFACTOR", "VERI_STEP_GROWTH"))
                   for c in fake.calls if c[3] for k in set(c[3]) - set(os.environ))


def test_4025_a_push_that_fails_after_the_plan_commit_ends_stage_plan_no_second_time(publish):
    (publish.wt / ".tdd" / "stage-plan.t").write_text("1\n")
    code, out, err, fake = publish(answers={("push-branch.sh", None): (1, "")})

    ends = [c for c in fake.calls if c[0] == "event.sh" and c[1][:2] == ("stage-end", "stage=plan")]
    assert (code, len(ends)) == (1, 1)
    assert out.splitlines()[-1].startswith("stopped at 2.3 ")


def test_4025_the_plan_commit_ends_stage_plan_when_the_conductor_started_it(publish):
    (publish.wt / ".tdd" / "stage-plan.t").write_text("1\n")
    code, out, err, fake = publish(answers=WAITING)

    end = fake.call("event.sh", "stage-end")
    assert end[1][:3] == ("stage-end", "stage=plan", "status=0")
    assert fake.calls.index(end) == fake.names().index("push-branch.sh") - 1
    assert end[3]["VERI_ISSUE"] == "12"


def _link_worktree(publish, tmp_path):
    gitdir = tmp_path / ".git" / "worktrees" / "12"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    (publish.wt / ".git").write_text("gitdir: %s\n" % gitdir)


def test_4879_with_pull_requests_down_it_opens_no_draft_pr_reads_no_pr_list_and_settles_the_issue_as_its_pr(
        publish, tmp_path):
    _link_worktree(publish, tmp_path)
    (tmp_path / ".tdd" / "github-outage").write_text(
        "Incident with Pull Requests\tPull Requests\t2026-11-16 05:59\t42\n")

    code, out, err, fake = publish()

    assert [c[1][1] for c in fake.calls if c[0] == "gh" and c[1][1].startswith("repos/{owner}/{repo}/pulls")] == []
    assert "stack-branch.sh" not in fake.names()
    assert ("comment.sh", ("12", "plan")) in _seq(fake)
    assert ("gh", ("api", "repos/{owner}/{repo}/issues/12/comments")) in _seq(fake)
    assert "detach-leaf.sh" in fake.names()
    assert code == 0
    assert "pr_url=issue#12" in (publish.wt / ".tdd" / "issue-12-plan-publish").read_text().splitlines()


def test_4879_the_fixture_records_the_branch_base_in_the_main_tree_so_a_linked_worktree_run_reaches_verdict_plan(
        publish, tmp_path):
    _link_worktree(publish, tmp_path)

    code, out, err, fake = publish()

    assert "stopped at 2c" not in out
    launch = fake.call("detach-leaf.sh")
    assert tuple(os.path.basename(a) if a.endswith(".sh") else a for a in launch[1])[-len(LAUNCH_TAIL):] == LAUNCH_TAIL
    assert code == 0


def test_4879_an_outage_naming_pull_requests_among_other_components_settles_the_issue_as_its_pr(publish, tmp_path):
    _link_worktree(publish, tmp_path)
    (tmp_path / ".tdd" / "github-outage").write_text(
        "Incident with Issues and Pull Requests\tIssues, Pull Requests\t2026-11-16 05:59\t42\n")

    code, out, err, fake = publish()

    settled = (publish.wt / ".tdd" / "issue-12-plan-publish").read_text().splitlines()
    assert [line for line in settled if line.startswith("pr_url=")] == ["pr_url=issue#12"]


def test_4879_an_outage_not_naming_pull_requests_still_reads_the_pr_list_and_opens_the_draft_pr(publish, tmp_path):
    _link_worktree(publish, tmp_path)
    (tmp_path / ".tdd" / "github-outage").write_text("Incident with Issues\tIssues\t2026-11-16 05:59\t42\n")

    code, out, err, fake = publish()

    assert [c[1][1] for c in fake.calls if c[0] == "gh" and c[1][1].startswith("repos/{owner}/{repo}/pulls")] == [
        "repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing", "repos/{owner}/{repo}/pulls"]
    assert next(c[1] for c in fake.calls if c[0] == "gh" and "pulls?head=" in c[1][1]) == (
        "api", "repos/{owner}/{repo}/pulls?head={owner}:tdd/12-a-thing", "-q", ".[0].html_url // empty")
    settled = (publish.wt / ".tdd" / "issue-12-plan-publish").read_text().splitlines()
    assert (code, [line for line in settled if line.startswith("pr_url=")]) == (0, ["pr_url=" + PR_URL])


class _ScopeChecked(Fake):
    """Fake that answers scope-check.sh with the real veri/scope_check.py, run on its arguments under its cwd."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        if os.path.basename(name) != "scope-check.sh":
            return super().__call__(name, *args, cwd=cwd, env=env, **kw)
        self.calls.append(("scope-check.sh", args, cwd, env, kw))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = importlib.import_module("veri.scope_check").main([os.path.join(cwd, a) for a in args])
        return code, out.getvalue(), err.getvalue()


def test_6125_a_plan_whose_full_suite_and_human_owed_lines_carry_their_criterion_tag_is_committed_and_pushed(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] the whole suite is green ⟦full-suite⟧ ⟦criterion 1⟧\n"
        "- [ ] a person checks it ⟦human-owed⟧ ⟦criterion 2⟧\n")

    code, out, err, fake = publish(fake=_ScopeChecked())

    assert (code, ("git", ("commit", "-m")) in _seq(fake), "push-branch.sh" in fake.names()) == (0, True, True)


def test_6125_a_ticked_full_suite_line_with_no_criterion_tag_does_not_refuse_the_plan(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] the whole suite is green ⟦full-suite⟧\n- [ ] one ⟦criterion 1⟧\n")

    code, out, err, fake = publish(fake=_ScopeChecked())

    assert (code, ("git", ("commit", "-m")) in _seq(fake), "push-branch.sh" in fake.names()) == (0, True, True)


def test_6125_an_unticked_full_suite_line_with_no_criterion_tag_stops_it_at_2_2_before_any_commit_or_push(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] the whole suite is green ⟦full-suite⟧\n- [ ] one ⟦criterion 1⟧\n")

    code, out, err, fake = publish(fake=_ScopeChecked())

    assert (code, ("git", ("commit", "-m")) in _seq(fake), "push-branch.sh" in fake.names()) == (1, False, False)
    assert out.splitlines()[-1].startswith("stopped at 2.2 scope-check.sh")
    assert "the whole suite is green ⟦full-suite⟧" in err
    assert "⟦criterion k⟧" in err


def test_6125_an_unticked_human_owed_line_with_no_criterion_tag_stops_it_at_2_2_before_any_commit_or_push(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] a person checks it ⟦human-owed⟧\n- [ ] one ⟦criterion 1⟧\n")

    code, out, err, fake = publish(fake=_ScopeChecked())

    assert (code, ("git", ("commit", "-m")) in _seq(fake), "push-branch.sh" in fake.names()) == (1, False, False)
    assert out.splitlines()[-1].startswith("stopped at 2.2 scope-check.sh")
    assert "a person checks it ⟦human-owed⟧" in err
    assert "⟦criterion k⟧" in err


def test_6125_an_unticked_leading_human_owed_line_with_no_criterion_tag_stops_it_at_2_2_before_any_commit_or_push(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] ⟦human-owed⟧ a person checks it\n- [ ] one ⟦criterion 1⟧\n")

    code, out, err, fake = publish(fake=_ScopeChecked())

    assert (code, ("git", ("commit", "-m")) in _seq(fake), "push-branch.sh" in fake.names()) == (1, False, False)
    assert out.splitlines()[-1].startswith("stopped at 2.2 scope-check.sh")
    assert "⟦human-owed⟧ a person checks it" in err
    assert "⟦criterion k⟧" in err


def test_6331_a_refused_gh_call_raises_a_stop_carrying_ghs_stderr(monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    plan_publish = importlib.import_module("veri.plan_publish")
    refusal = "gh: You have exceeded a secondary rate limit (HTTP 403)\n"
    monkeypatch.setattr(fused, "run_script", lambda name, *args, **kw: (1, "", refusal))

    with pytest.raises(fused.Stop) as stopped:
        plan_publish.gh("6", "api", "repos/{owner}/{repo}/issues/12", wt=str(tmp_path))

    assert stopped.value.stderr == refusal


@pytest.mark.parametrize("steps", [
    ("one ⟦criterion 1⟧", "two ⟦diff-checked⟧ ⟦criterion 2⟧"),
    ("one ⟦phases: seam,surround⟧ ⟦criterion 1⟧", "two ⟦phases: move⟧ ⟦criterion 2⟧"),
], ids=["a Red/Green step beside a diff-checked one", "phases steps only"])
def test_6326_a_plan_with_a_step_that_calls_for_the_look_launches_develop_legacy_before_verdict_plan(publish, steps):
    ledger = "# Plan for #12\n\n" + "".join("- [ ] %s\n" % step for step in steps)
    (publish.wt / ".tdd" / "issue-12.md").write_text(ledger)
    records = importlib.import_module("veri.ledger").ledger_steps(ledger)
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "".join("\t".join(record) + "\n" for record in records))})

    def short(args):
        return tuple(os.path.basename(a) if a.endswith(".sh") else a for a in args)

    launches = [i for i, c in enumerate(fake.calls) if c[0] == "detach-leaf.sh"]
    assert [fake.calls[i][1][1] for i in launches] == ["develop-legacy", "verdict-plan"]
    at = launches[0]
    launch = fake.calls[at]
    assert short(launch[1]) == ("supervise.sh", "develop-legacy", "run-leaf.sh", ".tdd/develop-legacy.prompt",
                                "--permission-mode", "bypassPermissions")
    assert launch[4]["out"] == ".tdd/develop-legacy.out"
    assert fake.calls[at - 1][0] == "stop-requested.sh"
    built = fake.call("build-develop-prompt.sh")
    assert built[1] == ("legacy", ".tdd/issue-12-spec.md", "make test", ".tdd/issue-12.md")
    assert built[4]["out"] == ".tdd/develop-legacy.prompt"
    assert fake.calls.index(built) < at
    assert fake.calls.index(fake.call("git", "commit")) < fake.calls.index(built)
    assert ("wait-leaf.sh", ("develop-legacy",)) in [(c[0], c[1]) for c in fake.calls[at:launches[1]]]
    assert code == 0


@pytest.mark.parametrize("steps", [
    ("`skills/tdd/PLAN.md` states the look ⟦skill-edit⟧ ⟦criterion 1⟧",
     "`skills/tdd/SKILL.md` states it too ⟦skill-edit⟧ ⟦criterion 2⟧"),
    ("the guard fails, probe `a.py` `x` → `y` on `test_a` ⟦go-red⟧ ⟦criterion 1⟧",
     "the other guard fails, probe `b.py` `x` → `y` on `test_b` ⟦go-red⟧ ⟦criterion 2⟧"),
], ids=["skill-edit steps only", "go-red steps only"])
def test_6326_a_plan_of_only_skill_edit_or_only_go_red_steps_launches_no_develop_legacy_leaf(publish, steps):
    ledger = "# Plan for #12\n\n" + "".join("- [ ] %s\n" % step for step in steps)
    (publish.wt / ".tdd" / "issue-12.md").write_text(ledger)
    records = importlib.import_module("veri.ledger").ledger_steps(ledger)
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "".join("\t".join(record) + "\n" for record in records))})

    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["verdict-plan"]
    assert code == 0


def test_6326_the_develop_legacy_launch_carries_the_issue_number_in_its_environment(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")})

    launch = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "develop-legacy")
    assert (launch[3] or {}).get("VERI_ISSUE") == "12"


def test_6326_the_develop_legacy_prompt_is_built_in_the_runs_worktree(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")})

    assert fake.call("build-develop-prompt.sh", "legacy")[2] == str(publish.wt)


def test_6326_the_develop_legacy_leaf_is_launched_in_the_runs_worktree(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")})

    launch = next(c for c in fake.calls if c[0] == "detach-leaf.sh" and c[1][1] == "develop-legacy")
    assert launch[2] == str(publish.wt)


def test_6326_a_failed_legacy_prompt_build_stops_it_at_2c_with_no_develop_legacy_leaf(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("build-develop-prompt.sh", "legacy"): (2, "")})

    assert (code, out.splitlines()[-1].startswith("stopped at 2c build-develop-prompt.sh legacy ")) == (2, True)
    assert [c for c in fake.calls if c[0] == "detach-leaf.sh"] == []


_DIFF_CHECKED_STEP = "the older cases allow it ⟦diff-checked⟧ ⟦criterion 1⟧"
_SKILL_EDIT_STEP = "`skills/tdd/PLAN.md` states the look ⟦skill-edit⟧ ⟦criterion 2⟧"
_GO_RED_STEP = "the guard fails, probe `a.py` `x` → `y` on `test_a` ⟦go-red⟧ ⟦criterion 3⟧"


@pytest.mark.parametrize("steps", [
    (_DIFF_CHECKED_STEP,), (_SKILL_EDIT_STEP,), (_GO_RED_STEP,),
    (_DIFF_CHECKED_STEP, _SKILL_EDIT_STEP, _GO_RED_STEP),
], ids=["diff-checked alone", "skill-edit alone", "go-red alone", "the three mixed"])
def test_6326_a_plan_of_steps_needing_no_look_launches_no_develop_legacy_and_runs_no_legacy_functions(publish, steps):
    ledger = "# Plan for #12\n\n" + "".join("- [ ] %s\n" % step for step in steps)
    (publish.wt / ".tdd" / "issue-12.md").write_text(ledger)
    records = importlib.import_module("veri.ledger").ledger_steps(ledger)
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "".join("\t".join(record) + "\n" for record in records))})

    run = [os.path.basename(a) for c in fake.calls for a in (c[0], *c[1])]
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["verdict-plan"]
    assert "legacy-functions.sh" not in run
    assert code == 0


def test_6326_after_develop_legacy_ends_0_it_runs_legacy_functions_detached_and_its_exit_3_goes_on_to_verdict_plan(
        publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (1, "3\n")})

    detached = [c for c in fake.calls if c[0] == "detach-command.sh"]
    assert [c[1][0] for c in detached] == ["start", "wait"]
    start, wait = detached
    assert (os.path.basename(start[1][2]), start[1][3:]) == ("legacy-functions.sh", ("12",))
    assert wait[1][1] == start[1][1]
    assert (start[2], wait[2]) == (str(publish.wt), str(publish.wt))
    calls = [(c[0], c[1][:2]) for c in fake.calls]
    verdict_plan = next(i for i, c in enumerate(fake.calls) if c[0] == "detach-leaf.sh" and c[1][1] == "verdict-plan")
    assert calls.index(("wait-leaf.sh", ("develop-legacy",))) < fake.calls.index(start)
    assert fake.calls.index(wait) < verdict_plan
    assert code == 0


def test_6326_legacy_functions_recording_functions_stops_it_at_2c_naming_that_script_before_verdict_plan(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (0, "")})

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 2c "), "legacy-functions.sh" in last, last.endswith(" exit 0")) == (
        1, True, True, True), last
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


def test_6326_legacy_functions_getting_no_answer_stops_it_at_2c_with_exit_2_before_verdict_plan(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (1, "2\n")})

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 2c "), "legacy-functions.sh" in last, last.endswith(" exit 2")) == (
        2, True, True, True), last
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


@pytest.mark.parametrize("waited, gave", [
    ((1, "1\n"), 1),
    ((2, ""), 2),
], ids=["the script exits 1 as a crash does", "the command died leaving no exit code"])
def test_6326_legacy_functions_ending_in_no_answer_of_its_own_stops_it_at_2c_with_exit_2_before_verdict_plan(
        publish, waited, gave):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): waited})

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 2c "), "legacy-functions.sh" in last,
            last.endswith(" exit %d" % gave)) == (2, True, True, True), last
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


@pytest.mark.parametrize("exited", [127, 137])
def test_6326_any_exit_of_legacy_functions_but_0_or_3_stops_it_at_2c_with_exit_2_and_no_verdict_plan(publish, exited):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (1, "%d\n" % exited)})

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 2c "), "legacy-functions.sh" in last,
            last.endswith(" exit %d" % exited)) == (2, True, True, True), last
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


def test_6326_any_other_answer_of_the_legacy_functions_wait_stops_it_at_2c_naming_the_wait(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (127, "")})

    assert (code, out.splitlines()[-1]) == (127, "stopped at 2c detach-command.sh wait legacy-functions exit 127")
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


def test_6326_a_legacy_functions_wait_exiting_2_with_3_printed_stops_it_at_2c_naming_the_wait(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (2, "3\n")})

    assert (code, out.splitlines()[-1]) == (2, "stopped at 2c detach-command.sh wait legacy-functions exit 2")
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


def test_6326_a_failed_start_of_legacy_functions_stops_it_at_2c_with_no_wait_and_no_verdict_plan(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "start"): (2, "")})

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 2c detach-command.sh start legacy-functions "),
            last.endswith(" exit 2")) == (2, True, True), last
    assert [c[1][0] for c in fake.calls if c[0] == "detach-command.sh"] == ["start"]
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


@pytest.mark.parametrize("ended", [1, 2])
def test_6326_a_develop_legacy_leaf_ending_1_or_2_stops_it_at_2c_with_that_code_before_legacy_functions(publish, ended):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("wait-leaf.sh", "develop-legacy"): (ended, "")})

    assert (code, out.splitlines()[-1]) == (ended, "stopped at 2c wait-leaf.sh develop-legacy exit %d" % ended)
    assert "legacy-functions.sh" not in [os.path.basename(a) for c in fake.calls for a in (c[0], *c[1])]
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


def test_6326_a_develop_legacy_wait_that_runs_out_exits_3_on_a_waiting_on_line_before_legacy_functions(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("wait-leaf.sh", "develop-legacy"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on develop-legacy")
    assert "legacy-functions.sh" not in [os.path.basename(a) for c in fake.calls for a in (c[0], *c[1])]


def test_6326_a_legacy_functions_wait_that_runs_out_exits_3_on_a_waiting_on_line_before_verdict_plan(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n"),
        ("detach-command.sh", "wait"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on legacy-functions")
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["develop-legacy"]


def test_6326_called_again_after_waiting_on_develop_legacy_it_only_waits_on_that_leaf_then_runs_legacy_functions(
        publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    steps = {("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}
    first, _, _, _ = publish(answers={**steps, ("wait-leaf.sh", "develop-legacy"): (3, "")})
    code, out, err, fake = publish(fake=Fake(steps, pr=PR_URL + "\n"))

    calls = [(c[0], c[1]) for c in fake.calls]
    started = next(i for i, c in enumerate(calls) if c[0] == "detach-command.sh" and c[1][0] == "start")
    assert (first, calls[:started]) == (3, [("wait-leaf.sh", ("develop-legacy",))])
    assert os.path.basename(calls[started][1][2]) == "legacy-functions.sh"
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["verdict-plan"]
    assert [c for c in calls if c[0] in ("push-branch.sh", "gh") or c[1][:1] in (("add",), ("commit",))] == []
    assert [c[1] for c in fake.calls if c[0] == "comment.sh"] == [("12", "verify-plan")]
    assert code == 0


def test_6326_called_again_after_waiting_on_legacy_functions_it_only_waits_on_that_script_then_goes_on_by_its_exit(
        publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    steps = {("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}
    first, _, _, _ = publish(answers={**steps, ("detach-command.sh", "wait"): (3, "")})
    code, out, err, fake = publish(fake=Fake(steps, pr=PR_URL + "\n"))

    assert first == 3
    assert [c[1][:2] for c in fake.calls if c[0] == "detach-command.sh"] == [("wait", "legacy-functions")]
    assert [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"] == ["verdict-plan"]
    assert code == 0


@pytest.mark.parametrize("waited, answer", [
    ("develop-legacy", ("wait-leaf.sh", "develop-legacy")),
    ("legacy-functions", ("detach-command.sh", "wait")),
])
def test_6326_called_again_after_a_legacy_wait_it_settles_the_plan_sha_steps_and_pr_of_the_first_call(
        publish, waited, answer):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    steps = {("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}
    first, said, _, _ = publish(answers={**steps, answer: (3, "")})
    code, out, err, fake = publish(fake=Fake(steps))

    expected = ["plan_sha=" + PLAN_SHA, "steps=1", "pr_url=" + PR_URL, "pr_number=77", "verify_plan=PASS"]
    assert (first, said.splitlines()[-1], code) == (3, "waiting on " + waited, 0)
    assert out.splitlines()[-len(expected):] == expected
    assert (publish.wt / ".tdd" / "issue-12-plan-publish").read_text().splitlines() == expected


@pytest.mark.parametrize("again", ["111\nTue Nov 17 07:00:00 2026\n", "222\nTue Nov 17 08:00:00 2026\n"],
                         ids=["the same conductor", "a resumed one"])
def test_6326_with_the_legacy_record_present_it_commits_the_rewritten_ledger_and_goes_on_without_a_second_look(
        publish, again):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    steps = {("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}
    first, _, _, _ = publish(answers={**steps, ("detach-command.sh", "wait"): (0, "")})
    (publish.wt / ".tdd" / "issue-12-legacy").write_text("src/a.py | f\n")
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] pin f ⟦phases: seam,surround⟧ ⟦criterion 1⟧\n- [ ] one ⟦criterion 1⟧\n")
    _pid(publish, again)
    code, out, err, fake = publish(fake=Fake(steps, pr=PR_URL + "\n"))

    launched = [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"]
    looked = [os.path.basename(a) for c in fake.calls for a in (c[0], *c[1])].count("legacy-functions.sh")
    committed = ("git", ("commit", "-m")) in _seq(fake)
    assert (first, code, committed, launched, looked) == (1, 0, True, ["verdict-plan"], 0)


def test_6326_with_an_empty_legacy_record_present_it_goes_on_to_verdict_plan_without_a_second_look(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    (publish.wt / ".tdd" / "issue-12-legacy").write_text("")
    code, out, err, fake = publish(answers={
        ("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")})

    launched = [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"]
    looked = [os.path.basename(a) for c in fake.calls for a in (c[0], *c[1])].count("legacy-functions.sh")
    assert (code, launched, looked) == (0, ["verdict-plan"], 0)


def test_6326_called_again_on_a_ledger_already_committed_it_commits_nothing_and_goes_on_with_head_as_the_plan_sha(
        publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] pin f ⟦phases: seam,surround⟧ ⟦criterion 1⟧\n- [ ] one ⟦criterion 1⟧\n")
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    steps = {("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}
    first, _, _, _ = publish(answers={**steps, ("detach-command.sh", "wait"): (0, "")})
    (publish.wt / ".tdd" / "issue-12-legacy").write_text("src/a.py | f\n")
    code, out, err, fake = publish(fake=Fake({**steps, ("git", "commit"): (1, "nothing to commit\n")},
                                             porcelain="", pr=PR_URL + "\n"))

    committed = [c for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    sha = [line for line in out.splitlines() if line.startswith("plan_sha=")]
    launched = [c[1][1] for c in fake.calls if c[0] == "detach-leaf.sh"]
    assert (first, code, committed, sha, launched) == (1, 0, [], ["plan_sha=" + PLAN_SHA], ["verdict-plan"])


def test_6326_called_again_after_a_legacy_look_it_ends_stage_plan_no_second_time(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    (publish.wt / ".tdd" / "stage-plan.t").write_text("1\n")
    _pid(publish, "111\nTue Nov 17 07:00:00 2026\n")
    steps = {("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}
    first, _, _, before = publish(answers={**steps, ("detach-command.sh", "wait"): (0, "")})
    (publish.wt / ".tdd" / "issue-12-legacy").write_text("src/a.py | f\n")
    (publish.wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] pin f ⟦phases: seam,surround⟧ ⟦criterion 1⟧\n- [ ] one ⟦criterion 1⟧\n")
    code, out, err, fake = publish(fake=Fake(steps, pr=PR_URL + "\n"))

    ends = [c for c in before.calls + fake.calls if c[0] == "event.sh" and c[1][:2] == ("stage-end", "stage=plan")]
    assert (first, code, len(ends)) == (1, 0, 1)


def test_6326_an_earlier_runs_develop_legacy_exit_and_pid_are_removed_before_that_leaf_is_launched(publish):
    (publish.wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one ⟦criterion 1⟧\n")
    files = [publish.wt / ".tdd" / name for name in ("develop-legacy.exit", "develop-legacy.pid")]
    files[0].write_text("1\n")
    files[1].write_text("99\n")
    left = []

    class Seeing(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-leaf.sh" and args[1] == "develop-legacy":
                left.append([path.name for path in files if path.exists()])
            return super().__call__(name, *args, **kw)

    publish(fake=Seeing({("ledger-steps.sh", None): (0, "1\topen\t-\t0\t0\t1\tone ⟦criterion 1⟧\n")}))

    assert left == [[]]
