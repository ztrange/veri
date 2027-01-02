"""veri/queued_merge.py's check of the PR body's Closes line in-process, every process boundary faked."""
import base64
import json

import pytest
from queued_merge_support import (
    PID,
    PR,
    PUSHED_HEAD,
    make_fake_processes,
    scenario,
)
from veri import queued_merge

from process_fakes import gh_query


@pytest.fixture
def fake_processes(fake_processes, monkeypatch):
    return make_fake_processes(fake_processes, monkeypatch)


def rest_body(answer, line, read, **kwargs):
    """The REST read of the PR (`gh api repos/o/r/pulls/7`) answering `read` as the body read once the branch is rebased, the world's answer before."""
    code, out, err = answer(line, **kwargs)
    rebased = answer("git rev-parse --verify HEAD", **kwargs)[1].strip() == PUSHED_HEAD
    if code or not rebased:
        return code, out, err
    if read[0] or not read[1].lstrip().startswith("{"):
        return read
    return code, json.dumps({**json.loads(out), **json.loads(read[1])}), err


def test_3422_queued_merge_of_a_pr_whose_body_carries_closes_for_the_runs_issue_merges_it_on_the_pushed_head_and_exits_0(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    (worktree / ".tdd").mkdir(parents=True)
    (worktree / ".tdd" / "issue-3255.md").write_text("# issue\n")
    body = json.dumps({"body": "Closes #3255 — the capability\n"})

    def with_body(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 0, body, ""
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, body, ""), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_body)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "graphql"})

    merges = [c for c in calls if "pr merge" in c]
    assert (code, merges) == (0, ["merge-lock.sh gate --keep --pid %s -- gh pr merge %s --rebase --match-head-commit %s" % (PID, PR, PUSHED_HEAD)])


def test_3980_queued_merge_whose_pr_body_read_answers_text_that_is_not_json_releases_the_lock_once_and_exits_2_with_one_refusal_line(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()

    def garbled(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 0, "<html>502 Bad Gateway</html>", ""
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, "<html>502 Bad Gateway</html>", ""), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(garbled)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"])

    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    assert (code, len(released), merges, err.splitlines()[-1:] == err.splitlines(),
            err.startswith("queued-merge.sh: JSONDecodeError: "), "(at " in err) == (2, 1, [], True, True, True)


def test_3422_queued_merge_of_a_pr_whose_body_lacks_closes_for_the_runs_issue_exits_2_naming_the_line_makes_no_merge_call_and_frees_the_lock(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    body = json.dumps({"body": "## Review fixes\n- tidy\n"})

    def with_body(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 0, body, ""
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, body, ""), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_body)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "auto"})

    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "Closes #3255" in err, merges, len(released)) == (2, True, [], 1)


def test_4664_queued_merge_with_graphql_refused_reads_the_pr_body_over_rest_and_refuses_one_lacking_closes_for_the_runs_issue_exit_2_no_merge_lock_released(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    body = json.dumps({"body": "## Review fixes\n- tidy\n"})

    def rest_only(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 1, "", "HTTP 403: Resource not accessible (graphql)"
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, body, ""), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(rest_only)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "rest"})

    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "Closes #3255" in err, merges, len(released)) == (2, True, [], 1)


def test_4664_queued_merge_with_graphql_refused_whose_rest_pr_read_exits_non_zero_exits_2_naming_the_pr_makes_no_merge_call_and_frees_the_lock(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()

    def rest_fails(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 1, "", "HTTP 403: Resource not accessible (graphql)"
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (1, "", "HTTP 502"), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(rest_fails)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "rest"})

    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "could not read the PR body of %s; not merged" % PR in err, merges, len(released)) == (2, True, [], 1)


def test_4664_queued_merge_with_graphql_refused_whose_rest_pr_read_carries_no_body_key_exits_2_naming_the_pr_makes_no_merge_call_and_frees_the_lock(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()

    def rest_no_body(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 1, "", "HTTP 403: Resource not accessible (graphql)"
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, json.dumps({"number": 7}), ""), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(rest_no_body)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "rest"})

    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    released = [c for c in calls if c.startswith("merge-lock.sh release")]
    assert (code, "could not read the PR body of %s; not merged" % PR in err, merges, len(released)) == (2, True, [], 1)


def test_3422_queued_merge_of_a_pr_whose_only_closing_line_is_for_a_longer_issue_number_sharing_the_runs_number_as_a_prefix_exits_2_and_makes_no_merge_call(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()
    body = json.dumps({"body": "Closes #32550 — another capability\n"})

    def with_body(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-3255.md\n", ""
            if "pr view" in line:
                return 0, body, ""
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, body, ""), **kwargs)
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_body)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "auto"})

    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    assert (code, merges) == (2, [])


def test_3422_queued_merge_on_a_worktree_holding_other_issues_ledgers_and_their_metrics_and_refactor_owed_files_checks_only_the_runs_own_issue_and_merges_a_pr_carrying_its_closes_line(
        fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/3255-the-done-comment"
    worktree = tmp_path / "wt"
    (worktree / ".tdd").mkdir(parents=True)
    for name in ("issue-3255.md", "issue-3100.md", "issue-3100-metrics.md", "issue-3100-refactor-owed.md"):
        (worktree / ".tdd" / name).write_text("# issue\n")
    body = json.dumps({"body": "Closes #3255 — the capability\n"})

    def with_body(answer):
        def wrapped(line, **kwargs):
            if "pr view" in line:
                return 0, body, ""
            if line.endswith("gh api repos/o/r/pulls/7"):
                return rest_body(answer, line, (0, body, ""), **kwargs)
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_body)

    code, _, _ = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"], env={"VERI_GH_DRIVER": "graphql"})

    merges = [c for c in calls if "pr merge" in c]
    assert (code, len(merges)) == (0, 1)


def test_3452_queued_merge_whose_pr_body_read_fails_exits_2_naming_the_pr_frees_the_lock_and_makes_no_merge_call_while_a_successful_read_of_a_closes_body_merges(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    worktree.mkdir()

    def run(read):
        def with_body(answer):
            def wrapped(line, **kwargs):
                if "diff --name-only origin/main...HEAD" in line:
                    return 0, ".tdd/issue-3255.md\n", ""
                if "pr view" in line:
                    return read
                if line.endswith("gh api repos/o/r/pulls/7"):
                    return rest_body(answer, line, read, **kwargs)
                return answer(line, **kwargs)
            return fake_processes(wrapped)

        calls = scenario(with_body)
        code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "graphql"})
        merges = [c for c in calls if "pr merge" in c]
        released = [c for c in calls if c.startswith("merge-lock.sh release")]
        return code, PR in err, len(merges), len(released)

    failed = run((1, "", "HTTP 502"))
    read = run((0, json.dumps({"body": "Closes #3255 — the capability\n"}), ""))

    assert (failed, read[:3]) == ((2, True, 0, 1), (0, False, 1))


def test_3452_queued_merge_on_a_branch_not_named_tdd_n_whose_worktree_holds_a_metrics_file_beside_the_ledger_checks_the_ledgers_issue_and_merges_as_with_the_ledger_alone(
        fake_processes, run_cli, tmp_path):
    def run(name, extra):
        worktree = tmp_path / name
        (worktree / ".tdd").mkdir(parents=True)
        for file in ("issue-3255.md",) + extra:
            (worktree / ".tdd" / file).write_text("# issue\n")

        changed = "".join(".tdd/%s\n" % file for file in ("issue-3255.md",) + extra)

        def with_body(answer):
            def wrapped(line, **kwargs):
                if "diff --name-only origin/main...HEAD" in line:
                    return 0, changed, ""
                if "pr view" in line:
                    return 0, json.dumps({"body": "Closes #3255 — the capability\n"}), ""
                if line.endswith("gh api repos/o/r/pulls/7"):
                    return rest_body(answer, line, (0, json.dumps({"body": "Closes #3255 — the capability\n"}), ""), **kwargs)
                return answer(line, **kwargs)
            return fake_processes(wrapped)

        calls = scenario(with_body)
        code, _, _ = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "graphql"})
        return code, len([c for c in calls if "pr merge" in c])

    alone = run("alone", ())
    beside = run("beside", ("issue-3255-metrics.md",))

    assert (beside, alone) == ((0, 1), (0, 1))


def test_3490_queued_merge_on_a_branch_not_named_tdd_n_whose_diff_holds_only_a_metrics_file_numbered_unlike_any_ledger_demands_no_closes_for_it_and_merges(
        fake_processes, run_cli, tmp_path):
    worktree = tmp_path / "wt"
    (worktree / ".tdd").mkdir(parents=True)
    (worktree / ".tdd" / "issue-400-metrics.md").write_text("# metrics\n")

    def with_body(answer):
        def wrapped(line, **kwargs):
            if "diff --name-only origin/main...HEAD" in line:
                return 0, ".tdd/issue-400-metrics.md\n", ""
            if "pr view" in line:
                return 0, json.dumps({"body": "the capability\n"}), ""
            return answer(line, **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_body)
    code, _, err = run_cli(queued_merge, [PR, str(worktree), "feature", "the capability"], env={"VERI_GH_DRIVER": "graphql"})

    merges = [c for c in calls if "pr merge" in c]
    assert (code, len(merges), "Closes #400" in err) == (0, 1, False)


def test_4741_queued_merge_of_a_run_whose_worktree_holds_a_mutation_record_entry_whose_old_text_is_gone_merges(
        fake_processes, run_cli, tmp_path):
    BRANCH = "tdd/3255-the-done-comment"
    worktree = tmp_path / "wt"
    (worktree / ".tdd").mkdir(parents=True)
    (worktree / "lib").mkdir()
    (worktree / ".tdd" / "issue-3255.md").write_text("# issue\n")
    (worktree / "lib" / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    old, new = (base64.b64encode(text.encode()).decode() for text in ("    return a - b\n", "    return 0\n"))
    (worktree / ".tdd" / "issue-3255-mutations.md").write_text(
        "file 11\nlib/calc.py\nold-b64 %d\n%s\nnew-b64 %d\n%s\n\n" % (len(old), old, len(new), new))
    body = json.dumps({"body": "Closes #3255 — the capability\n"})

    def with_body(answer):
        def wrapped(line, **kwargs):
            if "pr view" in line:
                return 0, body, ""
            return answer(line.replace(BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_body)

    code, _, err = run_cli(queued_merge, [PR, str(worktree), BRANCH, "the capability"], env={"VERI_GH_DRIVER": "graphql"})

    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c]
    assert (code, "mutation record" in err, len(merges)) == (0, False, 1), err


BY_ISSUE_BRANCH = "tdd/7-a-thing"


HEAD_PULLS = "gh api repos/{owner}/{repo}/pulls?head={owner}:%s -q" % BY_ISSUE_BRANCH


@pytest.mark.parametrize("listed, expected", [
    ([{"html_url": PR}, {"html_url": "https://github.com/o/r/pull/8"}], (0, [PR])),
    ([], (2, [])),
])
def test_5145_queued_merge_by_issue_merges_the_first_pull_request_its_head_lists_and_exits_2_merging_nothing_when_none(
        fake_processes, run_cli, listed, expected):
    def with_head_pulls(answer):
        def wrapped(line, **kwargs):
            if line.startswith(HEAD_PULLS.split(" -q")[0]):
                return gh_query(line.split(" -q ", 1)[1], json.dumps(listed))
            return answer(line.replace(BY_ISSUE_BRANCH, "feature"), **kwargs)
        return fake_processes(wrapped)

    calls = scenario(with_head_pulls)
    code, _, err = run_cli(queued_merge, ["issue#7", "/wt", BY_ISSUE_BRANCH, "-"])
    merges = [c for c in calls if "pr merge" in c or "pulls/7/merge" in c or "pulls/8/merge" in c]
    assert (code, len(merges), calls[0].startswith(HEAD_PULLS.split(" -q")[0])) == (expected[0], len(expected[1]), True), err
    assert not [c for c in merges if "pull/8" in c or "pulls/8" in c]
