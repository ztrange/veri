"""veri/queued_merge.py's rebase in-process: a worktree behind its branch, a stopped rebase and the lock it keeps, every process boundary faked."""
import json
import os

import pytest
from queued_merge_support import (
    ARGV,
    ORIGIN_SHA,
    PID,
    PR,
    first,
    make_fake_processes,
    scenario,
)
from veri import merge_lock, queued_merge

from conftest import queued_merge_read


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_6362_queued_merge_run_again_for_the_pr_whose_earlier_run_left_the_lock_takes_it_over_and_fetches_rebases_pushes_waits_and_merges(
        fake_processes, run_cli, tmp_path, monkeypatch):
    holder = tmp_path / ".tdd" / "merge.lock" / "holder"
    (tmp_path / ".git").mkdir()
    monkeypatch.chdir(tmp_path)
    me, ended = os.getpid(), "4242424"
    monkeypatch.setattr(merge_lock, "_alive", lambda pid: pid == me)

    def locking(answer):
        taking = []

        def wrapped(line, **kwargs):
            if line.startswith("merge-lock.sh take"):
                taking.append(line)
                code = merge_lock.main(line.split()[1:])
                taking.pop()
                return code, "", ""
            if taking and line.startswith("ps "):
                return 0, "t\n", ""
            if taking and "--git-common-dir" in line:
                return 0, "%s/.git\n" % tmp_path, ""
            if taking and line.endswith("worktree list --porcelain"):
                return 0, "worktree %s\n" % tmp_path, ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    scenario(locking, fail=("rebase origin/main",))
    run_cli(queued_merge, ARGV)
    holder.write_text(" ".join([ended, *holder.read_text().split()[1:]]) + "\n")
    calls = scenario(locking)

    code, _, _ = run_cli(queued_merge, ARGV)

    steps = [first(calls, needle) for needle in (
        "fetch origin", "rebase origin/main", "--force-with-lease", "wait-ci.sh", "pulls/7/merge")]
    taken_for = [c.split()[c.split().index("--pr") + 1] for c in calls if c.startswith("merge-lock.sh take")]
    assert (code, taken_for, None not in steps and steps == sorted(steps)) == (0, [PR], True)


def test_3030_queued_merge_on_a_dirty_worktree_strictly_behind_origin_branch_exits_2_naming_it_and_never_rebases_or_pushes(fake_processes, run_cli):
    calls = scenario(fake_processes, behind=True, dirty=True)

    code, _, err = run_cli(queued_merge, ARGV)

    pushes = [c for c in calls if " push " in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "has commits the worktree lacks" in err, pushes, first(calls, "rebase"), len(released)) == (2, True, [], None, 1)


def test_3030_queued_merge_on_a_clean_worktree_strictly_behind_origin_branch_fast_forwards_then_rebases_and_pushes_under_the_lease_pinned_to_that_tip(fake_processes, run_cli):
    calls = scenario(fake_processes, behind=True)

    code, _, _ = run_cli(queued_merge, ARGV)

    pushes = [c.rsplit(" ", 1)[0] for c in calls if " push " in c and "--delete" not in c and "v0." not in c]
    assert (code, first(calls, "rebase origin/main") is not None, pushes) == (
        0, True, ["merge-lock.sh gate --keep --pid %s -- git -C /wt push --force-with-lease=feature:%s origin"
                  % (PID, ORIGIN_SHA)])


def test_3030_queued_merge_on_a_clean_worktree_strictly_behind_origin_branch_whose_fast_forward_fails_exits_2_and_pushes_nothing(fake_processes, run_cli):
    calls = scenario(fake_processes, behind=True, fail=("merge --ff-only",))

    code, _, err = run_cli(queued_merge, ARGV)

    pushes = [c for c in calls if " push " in c]
    forwards = [c for c in calls if "merge --ff-only" in c]
    assert (code, "has commits the worktree lacks" in err, forwards, pushes, first(calls, "rebase")) == (
        2, True, ["git -C /wt merge --ff-only " + ORIGIN_SHA], [], None)


def test_3022_queued_merge_whose_rebase_stops_with_would_be_overwritten_on_a_really_dirty_tree_fails_with_gits_code_keeps_the_lock_and_neither_refreshes_the_index_nor_continues(fake_processes, run_cli):
    def dirty_world(answer):
        def world(line, **kwargs):
            if "status --porcelain" in line:
                return 0, " M skills/tdd/scripts/veri/queued_merge.py\n", ""
            if "rebase origin/main" in line:
                return 1, "", PHANTOM
            return answer(line, **kwargs)
        return fake_processes(world)

    calls = scenario(dirty_world)

    code, _, _ = run_cli(queued_merge, ARGV)

    ran = [c for c in calls if "update-index" in c or "rebase --continue" in c or " push " in c or "merge-lock.sh release" in c]
    assert (code, ran) == (1, [])


def test_3022_queued_merge_whose_rebase_stops_on_a_real_conflict_fails_with_gits_code_keeps_the_lock_pushes_nothing_and_neither_refreshes_the_index_nor_continues(fake_processes, run_cli):
    def conflict_world(answer):
        def world(line, **kwargs):
            if "status --porcelain" in line:
                return 0, "UU skills/tdd/scripts/veri/queued_merge.py\n", ""
            if "rebase origin/main" in line:
                return 1, "", "CONFLICT (content): Merge conflict in skills/tdd/scripts/veri/queued_merge.py\n"
            return answer(line, **kwargs)
        return fake_processes(world)

    calls = scenario(conflict_world)

    code, _, _ = run_cli(queued_merge, ARGV)

    ran = [c for c in calls if "update-index" in c or "rebase --continue" in c or " push " in c or "merge-lock.sh release" in c]
    assert (code, ran) == (1, [])


PHANTOM = "error: Your local changes to the following files would be overwritten by merge:\n"


def test_3022_queued_merge_whose_rebase_first_stops_on_a_phantom_would_be_overwritten_with_a_clean_status_refreshes_the_index_continues_the_rebase_and_pushes(fake_processes, run_cli):
    def phantom_world(answer):
        stopped = []

        def world(line, **kwargs):
            if "status --porcelain" in line:
                return 0, "", ""
            if "rebase origin/main" in line and not stopped:
                stopped.append(answer(line, **kwargs))
                return 1, "", PHANTOM
            return answer(line, **kwargs)
        return fake_processes(world)

    calls = scenario(phantom_world)

    code, _, _ = run_cli(queued_merge, ARGV)

    ran = [needle for c in calls if "--delete" not in c
           for needle in ("update-index --really-refresh", "rebase --continue", "--force-with-lease") if needle in c]
    assert (code, ran) == (0, ["update-index --really-refresh", "rebase --continue", "--force-with-lease"])


def test_3022_queued_merge_whose_rebase_stops_on_two_phantoms_appends_one_retry_event_per_refresh_and_continue_to_events_jsonl(fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/3022-phantom"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"

    def phantom_world(answer):
        stops = []

        def world(line, **kwargs):
            line = line.replace(BRANCH, "feature")
            if "status --porcelain" in line:
                return 0, "", ""
            if ("rebase origin/main" in line or "rebase --continue" in line) and len(stops) < 2:
                stops.append(line)
                return 1, "", PHANTOM
            return answer(line, **kwargs)
        return fake_processes(world)

    scenario(phantom_world)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "-"])

    rows = [json.loads(r) for r in events.read_text().splitlines()] if events.exists() else []
    retries = [r["event"] for r in rows if r.get("event") != "merged"]
    assert (code, retries) == (0, ["rebase-refresh-retry"] * 2)


def test_3022_queued_merge_whose_phantom_would_be_overwritten_stop_recurs_past_the_retry_bound_fails_with_gits_code_keeps_the_lock_and_pushes_nothing(fake_processes, run_cli):

    def phantom_world(answer):
        stops = []

        def world(line, **kwargs):
            if "status --porcelain" in line:
                return 0, "", ""
            if ("rebase origin/main" in line or "rebase --continue" in line) and len(stops) < 50:
                stops.append(line)
                return 1, "", PHANTOM
            return answer(line, **kwargs)
        return fake_processes(world)

    calls = scenario(phantom_world)

    code, _, _ = run_cli(queued_merge, ARGV)

    ran = [c for c in calls if " push " in c or "--force-with-lease" in c or "merge-lock.sh release" in c]
    assert (code, ran) == (1, [])


def test_3022_queued_merge_whose_rebase_stops_non_zero_on_a_clean_status_with_other_output_fails_with_gits_code_keeps_the_lock_and_neither_refreshes_the_index_nor_records_a_retry(fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/3022-other-stop"
    worktree = tmp_path / "wt"
    worktree.mkdir()
    events = worktree / ".tdd" / "events.jsonl"

    def other_stop_world(answer):
        def world(line, **kwargs):
            line = line.replace(BRANCH, "feature")
            if "status --porcelain" in line:
                return 0, "", ""
            if "rebase origin/main" in line:
                return 1, "", "error: could not apply 1234567... some commit\n"
            return answer(line, **kwargs)
        return fake_processes(world)

    calls = scenario(other_stop_world)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "-"])

    ran = [c for c in calls if "update-index" in c or "rebase --continue" in c or " push " in c or "merge-lock.sh release" in c]
    assert (code, ran, events.exists()) == (1, [], False)


def test_3980_queued_merge_whose_exception_escapes_while_a_rebase_is_stopped_keeps_the_lock_and_exits_2_with_one_refusal_line(
        fake_processes, run_cli, monkeypatch, tmp_path):
    stopped_rebase = tmp_path / "rebase-merge"
    stopped_rebase.mkdir()

    def phantom_world(answer):
        def world(line, **kwargs):
            if "status --porcelain" in line:
                return 0, "", ""
            if "rebase origin/main" in line:
                answer(line, **kwargs)
                return 1, "", PHANTOM
            if "rev-parse --git-path rebase-merge" in line:
                return 0, "%s\n" % stopped_rebase, ""
            return answer(line, **kwargs)
        return fake_processes(world)

    def broken_mark(*_args, **_kwargs):
        raise OSError("events.jsonl is not writable")

    calls = scenario(phantom_world)
    monkeypatch.setattr(queued_merge_read("event"), "mark_at", broken_mark)

    code, _, err = run_cli(queued_merge, ARGV)

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    refusals = [line for line in err.splitlines() if line.startswith("queued-merge.sh: ")]
    assert (code, released, len(refusals), refusals[0].startswith("queued-merge.sh: OSError: "),
            "lock kept, clear it with merge-lock.sh release --force" in err) == (2, [], 1, True, True)


def test_6360_queued_merge_settles_a_rebase_conflicting_only_in_graded_files_through_rebase_onto_default_and_merges(
        fake_processes, run_cli):
    state, settled_in = {"stopped": False}, []

    def graded_conflict(answer):
        def wrapped(line, **kwargs):
            answered = answer(line, **kwargs)
            if line.endswith("rebase origin/main"):
                state["stopped"] = True
                return 1, "", "CONFLICT (content): Merge conflict in skills/tdd/GRADED\n"
            if "rebase --abort" in line:
                state["stopped"] = False
            if "--diff-filter=U" in line:
                return 0, "skills/tdd/GRADED\n" if state["stopped"] else "", ""
            if "rebase-onto-default.sh" in line:
                settled_in.append(kwargs.get("cwd"))
            return answered
        return fake_processes(wrapped)

    calls = scenario(graded_conflict)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_GH_DRIVER": "graphql"})

    settle = os.path.join(queued_merge_read("SCRIPTS"), "rebase-onto-default.sh")
    steps = [first(calls, needle) for needle in (
        "rebase --abort", "rebase-onto-default.sh", "--force-with-lease=feature:%s" % ORIGIN_SHA, "wait-ci.sh",
        "pr merge")]
    assert (code, [c for c in calls if "rebase-onto-default.sh" in c], settled_in,
            None not in steps and steps == sorted(steps), [c for c in calls if "release --force" in c]) == (
        0, ["merge-lock.sh gate --keep --pid %s -- %s --graded-only" % (PID, settle)], ["/wt"], True, []), err


def test_6360_queued_merge_whose_rebase_conflicts_in_a_graded_file_and_another_stops_with_gits_code_keeping_the_lock(
        fake_processes, run_cli):
    def mixed_conflict(answer):
        def wrapped(line, **kwargs):
            if line.endswith("rebase origin/main"):
                return 1, "", "CONFLICT (content): Merge conflict in skills/tdd/GRADED\n"
            if "--diff-filter=U" in line:
                return 0, "skills/tdd/GRADED\nskills/tdd/scripts/veri/ledger.py\n", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(mixed_conflict)

    code, _, err = run_cli(queued_merge, ARGV)

    ran = [c for c in calls if any(needle in c for needle in (
        "rebase --abort", "rebase-onto-default.sh", " push ", "pr merge", "pulls/7/merge", "merge-lock.sh release"))]
    assert (code, ran) == (1, []), err


def test_6360_queued_merge_whose_rebase_conflicts_only_in_a_file_other_than_graded_stops_with_gits_code_keeping_the_lock(
        fake_processes, run_cli):
    def other_conflict(answer):
        def wrapped(line, **kwargs):
            if line.endswith("rebase origin/main"):
                return 1, "", "CONFLICT (content): Merge conflict in skills/tdd/scripts/veri/ledger.py\n"
            if "--diff-filter=U" in line:
                return 0, "skills/tdd/scripts/veri/ledger.py\n", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(other_conflict)

    code, _, err = run_cli(queued_merge, ARGV)

    ran = [c for c in calls if any(needle in c for needle in (
        "rebase --abort", "rebase-onto-default.sh", " push ", "pr merge", "pulls/7/merge", "merge-lock.sh release"))]
    assert (code, ran) == (1, []), err


def test_6360_queued_merge_whose_graded_only_settle_fails_exits_with_its_code_keeping_the_lock(fake_processes, run_cli):
    def unsettled_conflict(answer):
        def wrapped(line, **kwargs):
            if line.endswith("rebase origin/main"):
                return 1, "", "CONFLICT (content): Merge conflict in skills/tdd/GRADED\n"
            if "--diff-filter=U" in line:
                return 0, "skills/tdd/GRADED\n", ""
            if "rebase-onto-default.sh" in line:
                return 2, "", "rebase-onto-default.sh: could not settle\n"
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(unsettled_conflict)

    code, _, err = run_cli(queued_merge, ARGV)

    settle = os.path.join(queued_merge_read("SCRIPTS"), "rebase-onto-default.sh")
    settled = [c for c in calls if "rebase-onto-default.sh" in c]
    ran = [c for c in calls if any(needle in c for needle in (
        " push ", "pr merge", "pulls/7/merge", "merge-lock.sh release"))]
    assert (code, settled, ran) == (
        2, ["merge-lock.sh gate --keep --pid %s -- %s --graded-only" % (PID, settle)], []), err


def test_6362_queued_merge_stopped_on_a_rebase_conflict_says_the_lock_is_kept_and_a_rerun_for_the_same_pr_takes_it_over(
        fake_processes, run_cli):
    def conflict(answer):
        def wrapped(line, **kwargs):
            if line.endswith("rebase origin/main"):
                return 1, "", "CONFLICT (content): Merge conflict in skills/tdd/scripts/veri/ledger.py\n"
            if "--diff-filter=U" in line:
                return 0, "skills/tdd/scripts/veri/ledger.py\n", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(conflict)

    code, _, err = run_cli(queued_merge, ARGV)

    said = [line for line in err.splitlines() if line.startswith("queued-merge: ") and all(part in line for part in (
        "lock kept", "queued-merge.sh again for the same PR", "once the cause is dealt with", "takes the lock over",
        "no merge-lock.sh release --force"))]
    ran = [c for c in calls if any(needle in c for needle in (
        " push ", "pr merge", "pulls/7/merge", "merge-lock.sh release"))]
    assert (code, ran, len(said)) == (1, [], 1), err


def test_6362_queued_merge_whose_leased_push_is_refused_says_the_lock_is_kept_and_a_rerun_for_the_same_pr_takes_it_over(
        fake_processes, run_cli):
    calls = scenario(fake_processes, fail=("--force-with-lease",))

    code, _, err = run_cli(queued_merge, ARGV)

    said = [line for line in err.splitlines() if line.startswith("queued-merge: ") and all(part in line for part in (
        "lock kept", "queued-merge.sh again for the same PR", "once the cause is dealt with", "takes the lock over",
        "no merge-lock.sh release --force"))]
    ran = [c for c in calls if any(needle in c for needle in (
        "wait-ci.sh", "pr merge", "pulls/7/merge", "merge-lock.sh release"))]
    assert (code, ran, len(said)) == (1, [], 1), err
