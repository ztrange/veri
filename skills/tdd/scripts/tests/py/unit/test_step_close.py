"""In-process cases for veri/step_close.py, the module step-close.sh is a shim over (PRD 027.8, #4029)."""
import hashlib
import importlib
import json
import os

import pytest
from step_close_support import GREEN_SHA, LEDGER, REFACTOR_HALF, STEP, VERDICT_LOG, Fake, _named, make_close


@pytest.fixture
def close(monkeypatch, run_cli, tmp_path):
    return make_close(monkeypatch, run_cli, tmp_path)


def test_4029_no_argument_prints_the_usage_and_exits_2_with_no_inner_call(close):
    code, out, err, fake = close(argv=())

    assert (code, "step-close.sh <n>" in err, fake.calls) == (2, True, [])
    here = os.path.dirname(importlib.import_module("veri.step_close").__file__)
    assert os.path.exists(os.path.join(here, "..", "step-close.sh"))


@pytest.mark.parametrize("missing, named", [("preflight", ".tdd/issue-12-preflight"), ("ledger", ".tdd/issue-12.md")])
def test_4029_a_missing_input_is_exit_2_before_any_inner_call_named_on_stderr(close, missing, named):
    code, out, err, fake = close(missing=(missing,))

    assert (code, fake.calls) == (2, [])
    assert named in err


@pytest.mark.parametrize("given", [{"missing": ("refactor-half",)}, {"half": REFACTOR_HALF % "zero ⟦criterion 1⟧"}])
def test_a_missing_refactor_half_record_or_one_naming_another_step_is_exit_1_on_the_seam_line_before_any_call_4342(
        close, given):
    """SC4, replacing #4029's exit 2: a stale or missing record is a designed hand-off (S1)."""
    code, out, err, fake = close(**given)

    assert (code, fake.calls) == (1, [])
    assert out.splitlines()[-1] == "seam=step-close code=1 reason=record next=seam-settle.sh 12 refactor-half"


def test_4029_no_refactor_pending_step_is_exit_2_before_any_inner_call(close):
    code, out, err, fake = close(ledger="# Plan\n\n- [x] %s\n- [ ] two ⟦criterion 2⟧\n" % STEP)

    assert (code, fake.calls) == (2, [])


def test_4029_an_uncovered_spec_line_stops_it_with_exit_1_before_any_inner_call(close):
    code, out, err, fake = close(half=REFACTOR_HALF % STEP + "uncovered_spec=empty input returns 0\n")

    assert (code, fake.calls) == (1, [])
    assert out.splitlines()[-1] == "stopped at 6 uncovered_spec=empty input returns 0"


def test_it_takes_the_step_green_sha_and_verdict_from_their_sources_and_rewrites_a_stale_record_4342(close):
    """SC1, replacing #4029's exit 2 on an earlier verdict: the ledger, git and .tdd/verify-refactor.log win."""
    later = "FLAGS: none\nVERDICT: PASS after a revise\n"
    (close.wt / ".tdd" / "verify-refactor.log").write_text(later)
    stale = REFACTOR_HALF.replace(GREEN_SHA, "e" * 40) % "one thing works ⟦added⟧ ⟦criterion 3⟧"
    code, out, err, fake = close(half=stale)

    record = (close.wt / ".tdd" / "issue-12-refactor-half").read_text()
    assert (code, fake.call("graded-changed.sh")[1]) == (0, (GREEN_SHA,))
    assert record == REFACTOR_HALF.replace(hashlib.sha256(VERDICT_LOG.encode()).hexdigest(),
                                           hashlib.sha256(later.encode()).hexdigest()) % STEP
    events = [json.loads(line) for line in (close.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert [e["key"] for e in events if e["event"] == "record-refreshed"] == ["step", "verdict_log", "green_sha"]


def test_4029_a_refactor_half_file_from_a_skipped_verify_names_no_verdict_log(close):
    half = REFACTOR_HALF.replace(
        "verdict_log=" + hashlib.sha256(VERDICT_LOG.encode()).hexdigest(), "verdict_log=none") % STEP
    code, out, err, fake = close(half=half, missing=("verdict",))

    assert (code, fake.call("git", "commit")[1][2], "push-branch.sh" in fake.names()) == (
        0, "chore: refactor verified for one thing works (#12)", True)
    assert (close.wt / ".tdd" / "issue-12-refactor-half").read_text() == half


def test_4029_it_checks_graded_units_and_rerecords_checks_the_tree_clears_commits_and_pushes_in_order(close):
    code, out, err, fake = close()

    assert [c for c in _named(fake) if c[0] != "stop-requested.sh"][:9] == [
        ("git", ("log",)), ("graded-changed.sh", (GREEN_SHA,)), ("tests-frozen.sh", ("rerecord-refactored",)), ("git", ("status",)),
        ("clear-refactor-pending.sh", (".tdd/issue-12.md",)), ("git", ("add",)), ("git", ("commit",)),
        ("push-branch.sh", ()), ("event.sh", ("stage-end",))]
    assert fake.call("tests-frozen.sh")[1] == ("rerecord-refactored", ".tdd/issue-12.md", GREEN_SHA)
    assert fake.call("clear-refactor-pending.sh")[1] == (".tdd/issue-12.md", STEP)
    assert fake.call("git", "add")[1] == ("add", "-A")
    assert fake.call("git", "commit")[1] == ("commit", "-m", "chore: refactor verified for one thing works (#12)")
    assert all(c[2] == str(close.wt) for c in fake.calls)


class History(Fake):
    """A Fake whose `git log -1 --format=%H [-S <text>] -- <ledger>` answers from a ledger history, newest last, as
    git does: the newest commit that changed the ledger, or with -S the newest that changed <text>'s count in it."""

    def __init__(self, commits, **kw):
        super().__init__(**kw)
        self.commits = commits

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "git" and args[:2] == ("log", "-1"):
            self.calls.append(("git", args, kw.get("cwd"), kw.get("env"), kw))
            text = args[args.index("-S") + 1] if "-S" in args else None
            for (sha, after), (_, before) in zip(reversed(self.commits), reversed([(None, "")] + self.commits[:-1]), strict=False):
                if (before.count(text) != after.count(text)) if text else before != after:
                    return 0, sha + "\n", ""
            return 0, "", ""
        return super().__call__(name, *args, **kw)


def test_4510_a_later_commit_adding_only_a_re_pin_step_leaves_the_step_green_commit_as_the_checked_sha(close):
    plan = "e" * 40
    repinned = LEDGER % STEP + "- [ ] ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧ re-pin\n"
    fake = History([("a" * 40, "# Plan for #12\n\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n" % STEP),
                    (GREEN_SHA, LEDGER % STEP), (plan, repinned)])
    code, out, err, fake = close(fake=fake, ledger=repinned)

    assert fake.call("graded-changed.sh")[1] == (GREEN_SHA,)
    assert fake.call("tests-frozen.sh")[1] == ("rerecord-refactored", ".tdd/issue-12.md", GREEN_SHA)


def test_4510_a_later_green_tick_of_a_step_whose_text_ends_in_this_one_leaves_the_step_green_commit_as_the_checked_sha(
        close):
    """-S matches the whole step text after its checkbox, so "no one thing works" ticked later is not its green."""
    other = "no " + STEP
    green = LEDGER % STEP + "- [ ] %s\n" % other
    later = LEDGER % STEP + "- [x] %s ⟂ refactor pending\n" % other
    fake = History([("a" * 40, "# Plan for #12\n\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n- [ ] %s\n" % (STEP, other)),
                    (GREEN_SHA, green), ("e" * 40, later)])
    code, out, err, fake = close(fake=fake, ledger=later)

    assert fake.call("graded-changed.sh")[1] == (GREEN_SHA,), err


def test_4510_no_commit_that_changed_the_refactor_pending_line_stops_it_at_6_with_exit_2_before_any_check(close):
    fake = History([("a" * 40, "# Plan for #12\n\n- [ ] %s\n- [ ] two ⟦criterion 2⟧\n" % STEP)])
    code, out, err, fake = close(fake=fake)

    assert (code, out.splitlines()[-1]) == (2, "stopped at 6 no green commit for %s in .tdd/issue-12.md" % STEP), err
    assert "graded-changed.sh" not in fake.names()


def test_4029_the_stage_ends_with_status_0_after_the_push_and_before_the_stop_ask(close, monkeypatch):
    monkeypatch.setattr("time.time", lambda: 160.0)
    code, out, err, fake = close()

    stage = fake.call("event.sh", "stage-end")
    assert stage[1] == ("stage-end", "stage=refactor-loop", "status=0", "secs=60")
    assert stage[3]["VERI_ISSUE"] == "12"
    ordered = [c[0] for c in fake.calls
               if c[0] in ("push-branch.sh", "stop-requested.sh") or c[1][:1] == ("stage-end",)]
    assert ordered == ["push-branch.sh", "event.sh", "stop-requested.sh"]


def test_4029_an_unreadable_stage_start_time_stops_it_with_exit_2_after_the_push(close):
    code, out, err, fake = close(missing=("stage",))

    assert (code, out.splitlines()[-1], fake.calls[-1][0]) == (2, "stopped at 6 no .tdd/stage-rl.t", "push-branch.sh")


@pytest.mark.parametrize("script, first, inner", [
    ("graded-changed.sh", None, 1), ("graded-changed.sh", None, 2), ("tests-frozen.sh", None, 1), ("tests-frozen.sh", None, 2),
    ("tests-frozen.sh", None, 3), ("clear-refactor-pending.sh", None, 2), ("git", "commit", 1),
    ("push-branch.sh", None, 1), ("push-branch.sh", None, 2)])
def test_4029_a_check_clear_commit_or_push_that_is_not_clean_stops_it_with_its_code_and_runs_nothing_later(
        close, script, first, inner):
    code, out, err, fake = close(answers={(script, first): (inner, "")})

    assert code == (inner if inner not in (0, 3) else 1)
    last = fake.calls[-1]
    assert (last[0], last[1][:1] if first else ()) == (script, (first,) if first else ())
    assert out.splitlines()[-1].startswith("stopped at 6 " + script)
    assert out.splitlines()[-1].endswith(" exit %d" % inner)


@pytest.mark.parametrize("porcelain, clean", [
    (" M .tdd/issue-12.md\n?? .tdd/issue-12-added.md\n?? .tdd/issue-12-refactor-owed.md\n", True),
    (" M src/a.py\n", False), ("?? .tdd/issue-12.md.orig\n", False), (" D tests/test_a.py\n", False)])
def test_4029_immediately_before_the_clear_a_path_beyond_the_ledger_files_stops_it_with_exit_1_committing_nothing(
        close, porcelain, clean):
    code, out, err, fake = close(fake=Fake(porcelain=porcelain))

    if clean:
        assert code == 0
        return
    assert (code, out.splitlines()[-1]) == (1, "stopped at 6 tree-check")
    assert fake.calls[-1][:2] == ("git", ("status", "--porcelain", "--untracked-files=all"))
    assert "clear-refactor-pending.sh" not in fake.names()


def test_4029_no_unchecked_step_left_settles_next_draft_pr_without_asking_the_budget(close):
    code, out, err, fake = close(answers={("next-unchecked.sh", None): (3, "")})

    assert (code, out.splitlines()[-1]) == (0, "next=draft-pr")
    assert "run-affordable.sh" not in fake.names()
    assert (close.wt / ".tdd" / "issue-12-step-close").read_text() == "next=draft-pr\n"


@pytest.mark.parametrize("inner", [0, 3])
def test_4029_an_affordable_run_settles_next_cycle_counting_the_open_steps_only(close, inner):
    code, out, err, fake = close(answers={("run-affordable.sh", None): (inner, "")})

    assert (code, out.splitlines()[-1]) == (0, "next=cycle")
    assert fake.call("run-affordable.sh")[1] == ("1",)
    assert fake.names()[-3:] == ["next-unchecked.sh", "ledger-steps.sh", "run-affordable.sh"]
    assert fake.call("next-unchecked.sh")[4]["stdin"] == (close.wt / ".tdd" / "issue-12.md").read_text()


@pytest.mark.parametrize("script, inner", [("run-affordable.sh", 1), ("run-affordable.sh", 2),
                                           ("next-unchecked.sh", 2)])
def test_4029_an_unaffordable_or_unanswered_next_step_stops_it_settling_nothing(close, script, inner):
    code, out, err, fake = close(answers={(script, None): (inner, "")})

    assert code == inner and out.splitlines()[-1].startswith("stopped at 6 " + script)
    assert not (close.wt / ".tdd" / "issue-12-step-close").exists()
    assert "comment.sh" in fake.names() and not [c for c in fake.calls if c[0] == "comment.sh" and c[1][1] != "step-done"]


READ = ("git", "ledger-steps.sh", "gh")  # stdout read as a value


def test_4029_every_inner_call_prints_its_name_and_exit_then_its_stdout_and_its_stderr(close):
    class Marked(Fake):
        def __call__(self, name, *args, **kw):
            code, out, err = super().__call__(name, *args, **kw)
            if os.path.basename(name) in READ:
                return code, out, err
            return code, "OUT<%d>\n" % len(self.calls) + out, "ERR<%d>\n" % len(self.calls)

    code, out, err, fake = close(fake=Marked())

    lines = out.splitlines()
    assert code == 0
    for i, c in enumerate(fake.calls, 1):
        if c[0] in READ:
            assert any(line.startswith(c[0]) and line.endswith(" exit 0") for line in lines)
            continue
        named = lines[lines.index("OUT<%d>" % i) - 1]
        assert named.startswith(c[0]) and named.endswith(" exit %d" % (3 if c[0] == "stop-requested.sh" else 0))
        assert "ERR<%d>" % i in err or c[4].get("err")


# Inner calls the Refactor loop section does not name, each by name with its reason: none.
NAMED_ELSEWHERE = {}


def test_4029_every_inner_call_in_the_ordered_list_is_a_script_the_refactor_loop_section_names():
    from pathlib import Path
    step_close = importlib.import_module("veri.step_close")
    skill = (Path(step_close.__file__).resolve().parents[2] / "REFACTOR-LOOP.md").read_text()
    section = skill[skill.index("## Refactor loop — one leaf"):]

    assert [name for name in step_close.CALLS if "$S/" + name not in section and name not in NAMED_ELSEWHERE] == []


@pytest.mark.parametrize("site", ["settle"])
def test_4029_an_exception_after_the_push_is_a_stop_at_6_with_exit_2_naming_it(close, monkeypatch, site):
    module = importlib.import_module("veri.fused" if site == "settle" else "veri.step_close")

    def broken(*args, **kw):
        raise OSError("disk full")

    monkeypatch.setattr(module, site, broken)
    code, out, err, fake = close()

    assert code == 2 and "push-branch.sh" in fake.names()
    assert out.splitlines()[-1].startswith("stopped at 6 ") and "disk full" in out.splitlines()[-1]


def test_4029_a_clean_run_makes_the_calls_of_the_ordered_list_in_its_order(close):
    code, out, err, fake = close()

    made = [c[0] for c in fake.calls if c[0] not in ("git", "gh", "stop-requested.sh")]
    first_made = list(dict.fromkeys(made))
    assert code == 0
    assert first_made == ["graded-changed.sh", "tests-frozen.sh", "clear-refactor-pending.sh", "push-branch.sh",
                          "event.sh", "comment.sh", "criterion-finished.sh",
                          "ledger-steps.sh", "tick-issue-criterion.sh", "next-unchecked.sh", "run-affordable.sh"]


def test_4029_it_writes_no_bail_classifies_nothing_resets_nothing_and_grows_no_plan(close):
    for answers in ({("push-branch.sh", None): (2, "")}, {}):
        code, out, err, fake = close(answers=answers)
        assert not {"classify-bail.sh", "preflight-refused.sh", "add-ledger-step.sh", "detach-leaf.sh",
                    "supervise.sh", "adjudicate.sh"} & set(fake.names())
        assert not [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] in (("bail",), ("step-added",))]
        assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("reset",), ("clean",), ("checkout",))]
        assert not [c for c in fake.calls if c[0] == "comment.sh" and c[1][1:2] in (("bail",), ("park",))]
