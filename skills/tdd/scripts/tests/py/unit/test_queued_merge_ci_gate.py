"""veri/queued_merge.py's CI gate in-process: wait-ci.sh's answers, the full test command and the CI-on-PR line, every process boundary faked."""
import json
import os

import pytest
from queued_merge_support import (
    ARGV,
    PID,
    PR,
    PUSHED_HEAD,
    first,
    make_fake_processes,
    scenario,
)
from veri import queued_merge


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def test_3978_queued_merge_whose_wait_ci_exits_2_on_a_head_that_never_matched_exits_2_through_the_releasing_gate_and_makes_no_merge_call(fake_processes, run_cli):
    calls = scenario(fake_processes, ci=(3, 3, 2))

    code, _, _ = run_cli(queued_merge, ARGV)

    waits = [c for c in calls if "wait-ci.sh" in c]
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    after_wait = [c for c in calls[first(calls, "wait-ci.sh"):] if c.startswith("merge-lock.sh") and "wait-ci.sh" not in c]
    others = [c for c in after_wait if not c.startswith("merge-lock.sh release")]
    assert (code, [c.replace(" --keep", "").startswith("merge-lock.sh gate --pid") for c in waits], merges, others,
            len(after_wait)) == (2, [True] * 3, [], [], 1)


def test_5351_queued_merge_whose_wait_ci_exits_2_on_a_workflow_lookup_refusal_keeps_the_lock_and_makes_no_merge_call(fake_processes, run_cli):
    refusal = "cannot find the pull_request workflow: 2 workflows are triggered on pull_request (a.yml, b.yml), not one"

    def lookup_refuses(answer):
        return fake_processes(lambda line, **kw: (2, "", refusal) if "wait-ci.sh" in line else answer(line, **kw))

    calls = scenario(lookup_refuses)

    code, _, _ = run_cli(queued_merge, ARGV)

    waits = [c for c in calls if "wait-ci.sh" in c]
    after_wait = [c for c in calls[first(calls, "wait-ci.sh"):] if c.startswith("merge-lock.sh") and "wait-ci.sh" not in c]
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    assert (code, ["--keep" in c.split(" -- ")[0] for c in waits], after_wait, merges) == (2, [True], [], [])


def test_5351_queued_merge_whose_wait_ci_exits_1_on_red_ci_releases_the_lock_once_after_the_gate_and_makes_no_merge_call(fake_processes, run_cli):
    calls = scenario(fake_processes, ci=(1,))

    code, _, _ = run_cli(queued_merge, ARGV)

    after_wait = [c for c in calls[first(calls, "wait-ci.sh") + 1:] if c.startswith("merge-lock.sh")]
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    assert (code, after_wait, merges) == (1, ["merge-lock.sh release --pid %s" % PID], [])


def test_5351_queued_merge_whose_wait_ci_exits_2_on_a_workflow_lookup_refusal_writes_wait_cis_refusal_and_says_the_lock_is_kept(fake_processes, run_cli):
    refusal = "cannot find the pull_request workflow: no workflow is triggered on pull_request"

    def lookup_refuses(answer):
        return fake_processes(lambda line, **kw: (2, "", refusal + "\n") if "wait-ci.sh" in line else answer(line, **kw))

    scenario(lookup_refuses)

    code, _, err = run_cli(queued_merge, ARGV)

    kept = [line for line in err.splitlines()
            if line.startswith("queued-merge: ") and "lock kept, clear it with merge-lock.sh release --force" in line]
    assert (code, refusal in err.splitlines(), len(kept)) == (2, True, 1)


def test_5351_queued_merge_whose_wait_ci_exits_1_on_red_ci_writes_wait_cis_output_through(fake_processes, run_cli):
    def red(answer):
        return fake_processes(lambda line, **kw: (1, "check: tests failure\n", "wait-ci: CI is red on abc\n")
                              if "wait-ci.sh" in line else answer(line, **kw))

    scenario(red)

    code, out, err = run_cli(queued_merge, ARGV)

    assert (code, "check: tests failure" in out.splitlines(), "wait-ci: CI is red on abc" in err.splitlines(),
            "lock kept" in err) == (1, True, True, False)


def test_2886_queued_merge_on_a_pr_with_no_checks_whose_rebase_leaves_head_unchanged_merges_without_running_the_full_test_command(
        fake_processes, run_cli):
    def unmoved(answer):
        def wrapped(line, **kwargs):
            if "rev-parse --verify HEAD" in line:
                return 0, PUSHED_HEAD + "\n", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(unmoved)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_CI_ON_PR": "0"})

    full_runs = [c for c in calls if "detect-test-command" in c or "make test" in c]
    merges = [c for c in calls if "pulls/7/merge" in c]
    assert (code, full_runs, len(merges)) == (0, [], 1)


def test_2886_queued_merge_on_a_pr_with_checks_whose_rebase_moved_its_tip_merges_on_the_ci_verdict_without_running_the_full_test_command(
        fake_processes, run_cli):
    calls = scenario(fake_processes, ci=(0,))

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_CI_ON_PR": "1"})

    full_runs = [c for c in calls if "detect-test-command" in c or "make test" in c]
    merges = [c for c in calls if "pulls/7/merge" in c]
    assert (code, full_runs, len(merges)) == (0, [], 1)


def test_2886_queued_merge_on_a_pr_with_no_checks_whose_rebase_moved_its_tip_never_merges_when_the_full_test_command_is_red_and_names_the_run(
        fake_processes, run_cli):
    def red_full_run(answer):
        def wrapped(line, **kwargs):
            if "detect-test-command" in line:
                return 0, "make test\n", ""
            if "make test" in line:
                return 1, "", "FAILED test_combined"
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(red_full_run)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_CI_ON_PR": "0"})

    merges = [c for c in calls if "pulls/7/merge" in c or "pr merge" in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, merges, len(released), "make test" in err) == (1, [], 1, True)


def test_2886_queued_merge_on_a_pr_with_no_checks_whose_rebase_moved_its_tip_merges_the_pushed_head_when_the_full_test_command_is_green(
        fake_processes, run_cli):
    def green_full_run(answer):
        def wrapped(line, **kwargs):
            if "detect-test-command" in line:
                return 0, "make test\n", ""
            if "make test" in line:
                return 0, "", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(green_full_run)

    code, _, _ = run_cli(queued_merge, ARGV, env={"VERI_CI_ON_PR": "0"})

    full_runs = [c for c in calls if "make test" in c]
    merges = [c for c in calls if "pulls/7/merge" in c and "sha=%s" % PUSHED_HEAD in c]
    assert (code, len(full_runs), len(merges)) == (0, 1, 1)


def test_2886_queued_merge_on_a_pr_with_no_checks_whose_rebase_moved_its_tip_never_merges_when_the_full_test_command_is_empty_and_names_the_cause(
        fake_processes, run_cli):
    def empty_detection(answer):
        def wrapped(line, **kwargs):
            if "detect-test-command" in line:
                return 0, "  \n", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(empty_detection)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_CI_ON_PR": "0"})

    merges = [c for c in calls if "pulls/7/merge" in c or "pr merge" in c]
    shells = [c for c in calls if c.startswith("sh -c")]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, merges, shells, len(released), "printed nothing" in err) == (2, [], [], 1, True)


def test_2886_queued_merge_on_a_pr_with_no_checks_whose_rebase_moved_its_tip_never_merges_when_detecting_the_full_test_command_fails_and_names_the_exit_code(
        fake_processes, run_cli):
    def failed_detection(answer):
        def wrapped(line, **kwargs):
            if "detect-test-command" in line:
                return 4, "make test\n", "boom"
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(failed_detection)

    code, _, err = run_cli(queued_merge, ARGV, env={"VERI_CI_ON_PR": "0"})

    merges = [c for c in calls if "pulls/7/merge" in c or "pr merge" in c]
    shells = [c for c in calls if c.startswith("sh -c")]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, merges, shells, len(released), "exited 4" in err) == (2, [], [], 1, True)


def test_4471_queued_merge_reads_the_ci_on_pr_line_from_the_merge_worktrees_claude_md_not_the_launch_directorys(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (worktree / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: 0\n")
    launch = tmp_path / "launch"
    launch.mkdir()
    (launch / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: 1\n")

    def green_full_run(answer):  # the scenario's worktree is /wt; this one is on disk
        def wrapped(line, **kwargs):
            line = line.replace(str(worktree), "/wt")
            if "detect-test-command" in line:
                return 0, "make test\n", ""
            if "make test" in line:
                return 0, "", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(green_full_run)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], cwd=str(launch))

    full_runs = [c for c in calls if "make test" in c]
    assert (code, len(full_runs)) == (0, 1), err


def test_4471_queued_merge_runs_the_wait_ci_gate_in_the_merge_worktree_so_wait_ci_reads_its_claude_md_not_the_launch_directorys(
        fake_processes, run_cli, tmp_path):
    seen = []

    def recording(answer):
        def wrapped(line, **kwargs):
            if "wait-ci.sh" in line:
                seen.append(kwargs.get("cwd"))
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    scenario(recording)

    code, _, err = run_cli(queued_merge, ARGV, cwd=str(tmp_path))

    assert (code, seen) == (0, ["/wt"]), err


def test_4471_queued_merge_runs_the_rebased_trees_full_suite_in_the_merge_worktree_so_it_tests_that_tree_not_the_launch_directorys(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (worktree / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: 0\n")
    launch = tmp_path / "launch"
    launch.mkdir()
    seen = []

    def recording(answer):  # the scenario's worktree is /wt; this one is on disk
        def wrapped(line, **kwargs):
            line = line.replace(str(worktree), "/wt")
            if "detect-test-command" in line:
                return 0, "make test\n", ""
            if "make test" in line:
                seen.append(kwargs.get("cwd"))
                return 0, "", ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    scenario(recording)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], cwd=str(launch))

    assert (code, seen) == (0, [str(worktree)]), err


def test_4471_queued_merge_with_a_ci_on_pr_line_that_is_neither_0_nor_1_and_the_variable_unset_exits_2_with_one_stderr_line_naming_the_line(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (worktree / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: maybe\n")
    scenario(lambda answer: fake_processes(lambda line, **kwargs: answer(line.replace(str(worktree), "/wt"), **kwargs)))

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], cwd=str(tmp_path))

    assert (code, "veri: ci on pr:" in err and "maybe" in err, len(err.strip().splitlines())) == (2, True, 1), err


def test_5411_queued_merge_with_ver_ci_ceiling_1800_on_a_ci_that_takes_1080_s_answers_green_and_merges_the_pushed_head(
        fake_processes, run_cli, monkeypatch, tmp_path):
    import contextlib
    import importlib
    import io
    import re
    wait_ci = importlib.import_module("veri.wait_ci")
    monkeypatch.setenv("VERI_CI_CEILING", "1800")
    monkeypatch.setenv("VERI_POLL", "0")
    full_head = "abc1234" + "0" * 33
    (tmp_path / ".tdd").mkdir()  # where wait-ci.sh keeps the deadline its first call records
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text("name: CI\non: [pull_request]\njobs: {}\n")
    commits = "gh api repos/o/r/commits/" + full_head
    runs = "[]"  # fewer than 5 runs: wait-ci.sh's fallback bound, the 540 s cut #5411 reported
    clock, waiting, merges = [], [], []

    def during_wait(line):
        line = line.replace("per_page=100&", "").replace("&per_page=100", "")
        if line == "gh api repos/o/r/pulls/7":
            return 0, json.dumps({"number": 7, "state": "open", "draft": False, "head": {"sha": full_head}}), ""
        if line == "date +%s":
            clock.append(60 * len(clock))
            return 0, "%d\n" % clock[-1], ""
        if line.startswith("sleep "):
            return 0, "", ""
        if line.startswith("gh run list "):
            return 0, runs, ""
        if line == commits + "/status":
            return 0, json.dumps({"state": "pending", "sha": full_head, "total_count": 0, "statuses": []}), ""
        if line == commits + "/check-runs?page=1":
            status = ("completed", "success") if clock and clock[-1] - clock[0] >= 1080 else ("in_progress", None)
            listed = [{"name": name, "head_sha": full_head, "status": status[0], "conclusion": status[1]}
                      for name in ("test", "e2e", "integration")]
            return 0, json.dumps({"total_count": 3, "check_runs": listed}), ""
        if line == commits + "/check-runs?page=2":
            return 0, json.dumps({"total_count": 3, "check_runs": []}), ""
        return 1, "", "unexpected: %s\n" % line

    def install(answer):
        def wrapped(line, **kwargs):
            if waiting:
                return during_wait(line)
            if "wait-ci.sh" in line:
                waiting.append(line)
                start = os.getcwd()
                os.chdir(tmp_path)
                out, err = io.StringIO(), io.StringIO()
                try:
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        code = wait_ci.main(line.split("wait-ci.sh ", 1)[1].split(" "))
                finally:
                    os.chdir(start)
                    waiting.clear()
                return code, out.getvalue(), err.getvalue()
            code, out, err = answer(line, **kwargs)
            if "rev-parse --verify HEAD" in line and out.strip() == PUSHED_HEAD:
                return code, full_head + "\n", err
            if "pulls/7/merge" in line:
                merges.append(line)
            return code, out, err
        return fake_processes(wrapped)

    calls = scenario(install)

    code, _, _ = run_cli(queued_merge, ARGV)

    waits = [c for c in calls if "wait-ci.sh" in c]
    merged = [re.search(r"sha=(\S+)", m).group(1) for m in merges]
    assert (code, len(waits), clock[-1] - clock[0] >= 1080, merged) == (
        0, 2, True, ["abc1234000000000000000000000000000000000"])
