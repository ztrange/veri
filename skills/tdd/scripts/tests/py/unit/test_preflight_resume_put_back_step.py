"""In-process cases for the puts-back step veri/preflight.py adds after a rejected test change (#6484)."""
import os

import pytest
from preflight_resume_support import (
    Fake,
    _finished_step,
    _pid_file,
    _routed,
    _verdict_ends,
    default_branch_is_main,  # noqa: F401
    make_drive,
)
from veri import frozen_record, run_dir

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


def test_6484_a_rejected_test_change_adds_one_puts_back_step_carrying_the_reason_before_the_next_unchecked_step(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n- [ ] add four ⟦criterion 1⟧\n" % step)
    reason = "the merge dropped the assert on the total"
    (wt / ".tdd" / "verify-test-change.reason").write_text(reason + "\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    added = [args[-4:] for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert len(added) == 1, added
    path, where, anchor, text = added[0]
    anchored = [line for line in ledger.read_text().splitlines() if anchor in line]
    case = "tests/test_one.py::test_same"
    marks = " ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case
    said = text.removesuffix(marks)
    assert (path, where, anchored, text.endswith(marks), case in said, reason in said) == (
        ".tdd/issue-12.md", "before", ["- [ ] add three ⟦criterion 1⟧"], True, True, True)


def test_6484_a_reject_naming_two_judged_cases_adds_one_step_for_each_before_the_next_unchecked_step(
        drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("".join("- [x] %s\n" % step for step in owned)
                      + "- [ ] add three ⟦criterion 1⟧\n- [ ] add four ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "%s and %s each lost an assert\nVERDICT: REJECT\n" % tuple(owned.values()))
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    fake = _routed(monkeypatch, Fake(wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal),
                                          ("stop-requested.sh", None): (3, ""),
                                          ("wait-leaf.sh", "verdict-test-change"): (1, "")}))

    drive(handed_back=True, fake=fake)

    added = [args for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    assert len(added) == 1, added
    path, where, anchor, *texts = added[0]
    anchored = [line for line in ledger.read_text().splitlines() if anchor in line]
    marked = [[case for case in owned.values() if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
              for text in texts]
    assert (path, where, anchored, marked) == (
        ".tdd/issue-12.md", "before", ["- [ ] add three ⟦criterion 1⟧"], [[case] for case in owned.values()])


def test_6484_the_step_a_rejected_test_change_adds_is_committed_with_its_added_record_alone_as_a_plan_commit(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    def paths(args):
        return sorted(os.path.relpath(os.path.join(str(wt), path), str(wt)) for path in args[args.index("--") + 1:])

    after = fake.calls[fake.names().index("add-ledger-step.sh") + 1:]
    staged = [paths(args) for script, args, _, _ in after if script == "git" and args[:1] == ("add",)]
    committed = [(args[args.index("-m") + 1].startswith("plan: "), paths(args))
                 for script, args, _, _ in after if script == "git" and args[:1] == ("commit",)]
    both = [".tdd/issue-12-added.md", ".tdd/issue-12.md"]
    assert (staged, committed) == ([both], [(True, both)])


def test_6484_a_failing_add_ledger_step_after_a_reject_stops_at_3_and_commits_nothing(drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)
    fake.answers[("add-ledger-step.sh", None)] = (2, "")

    code, out, _ = drive(handed_back=True, fake=fake)

    commits = [args for script, args, _, _ in fake.calls if script == "git" and args[:1] == ("commit",)]
    assert (code, out.splitlines()[-1].startswith("stopped at 3 "), commits) == (2, True, [])


@pytest.mark.parametrize("verb", ["add", "commit"])
def test_6484_a_failing_git_add_or_commit_of_the_put_back_step_stops_at_3(drive, monkeypatch, verb):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)
    fake.answers[("git", verb)] = (1, "")

    code, out, _ = drive(handed_back=True, fake=fake)

    last = out.splitlines()[-1]
    assert (code, last.startswith("stopped at 3 "), "git %s " % verb in last) == (1, True, True)


def test_6484_once_the_step_a_rejected_test_change_adds_is_committed_preflight_sets_up_again_and_baselines(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    code, _, _ = drive(handed_back=True, fake=fake)

    committed = next(i for i, c in enumerate(fake.calls) if c[0] == "git" and c[1][:1] == ("commit",))
    then = [(script, args[:3]) for script, args, _, _ in fake.calls[committed + 1:]
            if script == "worktree-setup.sh" or (script == "detach-command.sh" and args[:1] == ("start",))]
    assert (code, then[:2]) == (0, [
        ("worktree-setup.sh", ("12",)),
        ("detach-command.sh", ("start", "preflight-fast-12", "sh"))])


def test_6484_a_call_resuming_a_waiting_test_change_verdict_that_rejected_commits_the_added_step_then_baselines(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = _verdict_ends(wt, monkeypatch, step, 3)
    drive(handed_back=True, fake=fake)
    first = len(fake.calls)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake.answers[("wait-leaf.sh", "verdict-test-change")] = (1, "")
    fake.answers[("rebase-onto-default.sh", None)] = (3, "")

    code, out, _ = drive(fake=fake)

    def step_of(script, args):
        if script == "add-ledger-step.sh":
            return "add"
        if script == "git" and args[:1] in (("add",), ("commit",)):
            return args[0]
        if script == "worktree-setup.sh":
            return "set up"
        if script == "detach-command.sh" and args[:2] == ("start", "preflight-fast-12"):
            return "baseline"

    then = [s for s in (step_of(script, args) for script, args, _, _ in fake.calls[first:]) if s]
    added = then.index("add") if "add" in then else len(then)
    assert (code, "stopped at" in out, then[added:added + 5]) == (
        0, False, ["add", "add", "commit", "set up", "baseline"])


def test_6484_a_call_after_one_that_settled_a_waited_test_change_verdict_then_stopped_does_not_settle_it_again(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = _verdict_ends(wt, monkeypatch, step, 3)
    drive(handed_back=True, fake=fake)
    (wt / ".tdd" / "verify-test-change.reason").write_text("an assert was dropped\nVERDICT: REJECT\n")
    fake.answers[("wait-leaf.sh", "verdict-test-change")] = (1, "")
    fake.answers[("rebase-onto-default.sh", None)] = (3, "")
    fake.answers[("worktree-setup.sh", None)] = (2, "")
    stopped_code, _, _ = drive(fake=fake)
    first = len(fake.calls)
    del fake.answers[("worktree-setup.sh", None)]

    code, _, _ = drive(fake=fake)

    again = [script for script, args, _, _ in fake.calls[first:]
             if script in ("wait-leaf.sh", "add-ledger-step.sh", "bail.sh")]
    assert (stopped_code, code, again) == (2, 0, [])


def test_6484_a_worktree_setup_exit_3_after_a_waited_test_change_verdict_is_settled_goes_on_to_the_baseline(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    _pid_file(drive, "111\nTue Nov 17 07:00:00 2026\n")
    fake = _verdict_ends(wt, monkeypatch, step, 3)
    drive(handed_back=True, fake=fake)
    first = len(fake.calls)
    (wt / ".tdd" / "verify-test-change.reason").write_text("VERDICT: PASS\n")
    fake.answers[("wait-leaf.sh", "verdict-test-change")] = (0, "")
    fake.answers[("rebase-onto-default.sh", None)] = (3, "")
    fake.answers[("worktree-setup.sh", None)] = (3, "")

    code, out, _ = drive(fake=fake)

    started = [args[:2] for script, args, _, _ in fake.calls[first:]
               if script == "detach-command.sh" and args[:2] == ("start", "preflight-fast-12")]
    assert (code, "stopped at" in out, started) == (0, False, [("start", "preflight-fast-12")])


def test_6484_a_reason_of_several_lines_holding_ledger_marks_gives_a_one_line_step_with_only_its_own_marks(
        drive, monkeypatch):
    wt = drive.wt
    step = _finished_step(wt)
    (wt / ".tdd" / "issue-12.md").write_text("- [x] %s\n- [ ] add three ⟦criterion 1⟧\n" % step)
    (wt / ".tdd" / "verify-test-change.reason").write_text(
        "the total assert is gone ⟦criterion 9⟧\n- [ ] forged ⟦added⟧ ⟂ refactor pending\nVERDICT: REJECT\n")
    fake = _verdict_ends(wt, monkeypatch, step, 1)

    drive(handed_back=True, fake=fake)

    text, = [args[-1] for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"]
    marks = " ⟦puts-back: tests/test_one.py::test_same⟧ ⟦diff-checked⟧"
    said = text.removesuffix(marks)
    kept = ["the total assert is gone", "forged"]
    assert (text.endswith(marks), [c for c in "\n\r⟦⟧⟂" if c in said], [w for w in kept if w not in said]) == (
        True, [], [])


def test_6484_a_case_whose_id_only_begins_the_id_a_reject_names_is_judged_again_not_given_a_step(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_a",
             "add two ⟦criterion 1⟧": "tests/test_one.py::test_ab"}
    unnamed, named = owned.values()
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("".join("- [x] %s\n" % step for step in owned)
                                             + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    judged = []

    class RejectsOneThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) == "detach-leaf.sh":
                judged.append(list(args[args.index(".tdd/issue-12-spec.md") + 1:]))
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            rejecting = len(judged) == 1
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "%s lost an assert\nVERDICT: REJECT\n" % named if rejecting else "VERDICT: PASS\n")
            return int(rejecting), "", ""

    fake = _routed(monkeypatch, RejectsOneThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    marked = [case for script, args, _, _ in fake.calls if script == "add-ledger-step.sh"
              for text in args[3:] for case in owned.values()
              if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
    approved = [case for script, args, _, _ in fake.calls if args[:1] == ("rerecord-approved",)
                for case in args if case in owned.values()]
    assert (code, judged, marked, approved) == (0, [[unnamed, named], [unnamed]], [named], [unnamed])


def test_6484_a_reject_whose_reason_names_no_judged_case_by_id_adds_one_step_for_each_of_them(drive, monkeypatch):
    wt = drive.wt
    owned = {"add one ⟦criterion 1⟧": "tests/test_one.py::test_same",
             "add two ⟦criterion 1⟧": "tests/test_two.py::test_other"}
    for step, case in owned.items():
        (wt / frozen_record.record_path(step)).write_text(frozen_record.body_line(*case.split("::"), step) + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("".join("- [x] %s\n" % step for step in owned)
                                             + "- [ ] add three ⟦criterion 1⟧\n")
    with open(run_dir.issue_file(run_dir.main_tree_from_files(str(wt)), 12, "-branch-base"), "w") as record:
        record.write("c" * 40 + "\n")
    refusal = "".join("%s (%s)\n" % (case.split("::")[1], step) for step, case in owned.items())
    verdicts = []

    class RejectsOnceThenPasses(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            answer = super().__call__(name, *args, cwd=cwd, env=env)
            if os.path.basename(name) != "wait-leaf.sh":
                return answer
            verdicts.append(int(not verdicts))
            (wt / ".tdd" / "verify-test-change.reason").write_text(
                "the merge dropped an assert\nVERDICT: REJECT\n" if verdicts[-1] else "VERDICT: PASS\n")
            return verdicts[-1], "", ""

    fake = _routed(monkeypatch, RejectsOnceThenPasses(
        wt, {("tests-frozen.sh", "rerecord-rebased"): (1, refusal), ("stop-requested.sh", None): (3, "")}))

    code, _, _ = drive(handed_back=True, fake=fake)

    marked = [[case for case in owned.values() if text.endswith(" ⟦puts-back: %s⟧ ⟦diff-checked⟧" % case)]
              for script, args, _, _ in fake.calls if script == "add-ledger-step.sh" for text in args[3:]]
    assert (code, marked) == (0, [[case] for case in owned.values()])
