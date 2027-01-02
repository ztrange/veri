"""In-process cases for veri/diff_step.py: a branch-repair step's fast tier and the regrade steps owed prose appends (#4918, #5083)."""
import importlib

import pytest

from diff_step_support import (
    STEP,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


REPAIR = "fix what verify-branch rejected: the file is too big ⟦diff-checked⟧ ⟦branch-repair⟧"


OWING_UNIT = "skills/tdd/PLAN.md"


def test_4918_a_branch_repair_owing_only_its_own_prose_appends_a_skill_edit_regrade_step(diff):
    """The unit the repair's diff left owing a grade is regraded by one ⟦skill-edit⟧ ⟦added⟧ step after the repair step,
    committed as a plan: commit, in place of a verdict-diff; the repair step is then ticked."""
    diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, OWING_UNIT + "\n"),
                                                      ("git", "diff"): (0, "skills/tdd/PLAN.md\n")})

    steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
    regrades = [line for line in steps if "⟦skill-edit⟧" in line]
    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 0, err
    assert "run-verdict.sh" not in fake.names()
    assert regrades == [steps[steps.index("- [ ] " + REPAIR) + 1]]
    assert ("⟦added⟧" in regrades[0], "`%s`" % OWING_UNIT in regrades[0]) == (True, True)
    assert [a[a.index("-m") + 1].startswith("plan:") for a in commits] == [True]
    assert fake.names()[-1] == "step-tick.sh"


def test_4918_prose_owed_regrades_only_a_branch_repair_for_units_its_diff_changed_and_a_clean_exit_1(diff):
    """Contrast: the one scenario meeting every condition appends a ⟦skill-edit⟧ step and launches no verdict-diff;
    each of the three that misses one (an unchanged unit's file, a step that is no ⟦branch-repair⟧, a prose-owed.sh
    exit 2 listing the unit) appends none and launches verdict-diff."""
    owed, changed, unchanged = (1, OWING_UNIT + "\n"), (0, "skills/tdd/PLAN.md\n"), (0, "skills/tdd/OTHER.md\n")
    scenarios = {"met": (REPAIR, owed, changed), "unchanged": (REPAIR, owed, unchanged),
                 "no repair": (STEP, owed, changed), "exit 2": (REPAIR, (2, OWING_UNIT + "\n"), changed)}
    seen = {}
    for name, (step, prose, files) in scenarios.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=step, answers={("prose-owed.sh", None): prose, ("git", "diff"): files})
        text = (diff.wt / ".tdd" / "issue-12.md").read_text()
        seen[name] = (code, "⟦skill-edit⟧" in text, "verdict-diff" in fake.launched())

    assert seen == {"met": (0, True, False), "unchanged": (0, False, True), "no repair": (0, False, True),
                    "exit 2": (0, False, True)}


def test_4918_prose_owed_exit_1_listing_no_unit_appends_no_regrade_step_and_a_listed_one_is_staged_before_its_commit(diff):
    """Contrast: exit 1 listing a unit stages the ledger (git add) before the plan: commit; exit 1 listing nothing
    appends no ⟦skill-edit⟧ step, makes no plan: commit and still launches verdict-diff."""
    seen = {}
    for name, listing in {"listed": OWING_UNIT + "\n", "empty": ""}.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, listing),
                                                          ("git", "diff"): (0, "skills/tdd/PLAN.md\n")})
        git = [c[1][0] for c in fake.calls if c[0] == "git" and c[1][:1] in (("add",), ("commit",))]
        text = (diff.wt / ".tdd" / "issue-12.md").read_text()
        seen[name] = (code, "⟦skill-edit⟧" in text, git, "verdict-diff" in fake.launched())

    assert seen == {"listed": (0, True, ["add", "commit"], False), "empty": (0, False, [], True)}


def test_4918_each_listed_unit_gets_a_recorded_regrade_step_in_the_repair_commit_and_a_failed_clock_commits_nothing(
        diff, monkeypatch):
    """Two listed units append two ⟦skill-edit⟧ steps in order after the repair step and before the next step, each
    in the added-steps record and as a step-added event, the record staged with the ledger in the one plan: commit;
    with the uptime clock failing, exit 2, no plan: commit and no regrade step."""
    event = importlib.import_module("veri.event")
    units = ["skills/tdd/PLAN.md", "skills/tdd/REFACTOR-KIND.md"]
    prose = {("prose-owed.sh", None): (1, "\n".join(units) + "\n"), ("git", "diff"): (0, "skills/tdd/PLAN.md\n"
                                                                                      "skills/tdd/REFACTOR-KIND.md\n")}
    seen = {}
    for name, clock in {"alive": b"540", "failed": 1}.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        monkeypatch.setattr(event, "awake_reading", lambda clock=clock: clock)
        diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=REPAIR, answers=prose)
        steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
        added = diff.wt / ".tdd" / "issue-12-added.md"
        events = diff.wt / ".tdd" / "events.jsonl"
        staged = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("add",)]
        commits = [sorted(str(a).rsplit("/", 1)[-1] for a in c[1][c[1].index("--") + 1:])
                   for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
        seen[name] = (code, steps[steps.index("- [ ] " + REPAIR) + 1:], added.read_text() if added.exists() else "",
                      events.read_text().count("step-added") if events.exists() else 0, staged, commits)

    code, after, record, recorded, staged, commits = seen["alive"]
    assert (code, len(after), commits) == (0, 3, [["issue-12-added.md", "issue-12.md"]])
    assert [("⟦skill-edit⟧" in s, "⟦added⟧" in s, "`%s`" % u in s) for s, u in zip(after[:2], units, strict=True)] == [(True,) * 3] * 2
    assert after[2].startswith("- [ ] two")
    assert record.splitlines() == after[:2]
    assert recorded == 2
    assert any(a[-1].endswith("issue-12-added.md") for a in staged)
    code, after, record, recorded, staged, commits = seen["failed"]
    assert (code, len(after), record, commits) == (2, 1, "", [])


def test_4918_a_fast_tier_failing_besides_prose_owed_appends_no_regrade_step_and_launches_verdict_diff(diff):
    """Contrast on the fast tier, run through timed-test-run.sh with the preflight's fast command: a bounded report of
    no failed and no errored case regrades, at exit 1 or at the exit 2 make gives any failed recipe; one failed case,
    an errored case, no case run, an exit other than 0, 1 or 2, no counts or an exit 2 with no counts appends no
    ⟦skill-edit⟧ step and launches verdict-diff."""
    line = "timed-test-run.sh: tier fast, exit %d, 3s, %s\nfull output: .tdd/test-runs/x.log\n"
    reports = {"clean": (1, line % (1, "9 passed, 0 failed, 0 error")),
               "clean via make": (2, line % (2, "9 passed, 0 failed, 0 error")),
               "failed": (1, line % (1, "8 passed, 1 failed, 0 error")),
               "error": (1, line % (1, "9 passed, 0 failed, 1 error")),
               "none ran": (1, line % (1, "0 passed, 0 failed, 0 error")),
               "other exit": (3, line % (3, "9 passed, 0 failed, 0 error")),
               "no counts": (1, "timed-test-run.sh: tier fast, exit 1, 3s, counts not found\n"),
               "broken": (2, "")}
    seen = {}
    for name, report in reports.items():
        for path in diff.wt.joinpath(".tdd").glob("*"):
            if path.is_file():
                path.unlink()
        diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
        code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, OWING_UNIT + "\n"),
                                                          ("git", "diff"): (0, "skills/tdd/PLAN.md\n"),
                                                          ("timed-test-run.sh", "fast"): report})
        runs = [c[1] for c in fake.calls if c[0] == "timed-test-run.sh"]
        text = (diff.wt / ".tdd" / "issue-12.md").read_text()
        seen[name] = (code, "⟦skill-edit⟧" in text, "verdict-diff" in fake.launched(), runs)

    fast = [("fast", "", "make", "unit")]
    assert seen == {"clean": (0, True, False, fast), "clean via make": (0, True, False, fast),
                    "failed": (0, False, True, fast), "error": (0, False, True, fast),
                    "none ran": (0, False, True, fast), "other exit": (0, False, True, fast),
                    "no counts": (0, False, True, fast), "broken": (0, False, True, fast)}


def test_5083_fast_tier_clean_hands_a_chained_fast_line_to_timed_test_run_as_sh_c(diff):
    chained = "npm run lint && npm run typecheck && npm test"
    (diff.wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (diff.wt, chained))
    diff(step=REPAIR, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=REPAIR, answers={("prose-owed.sh", None): (1, OWING_UNIT + "\n"),
                                                      ("git", "diff"): (0, "skills/tdd/PLAN.md\n"),
                                                      ("timed-test-run.sh", "fast"): (0, "")})

    assert code == 0, err
    assert [c[1] for c in fake.calls if c[0] == "timed-test-run.sh"] == [("fast", "", "sh", "-c", chained)]
