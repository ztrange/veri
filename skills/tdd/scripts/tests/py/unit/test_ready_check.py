"""In-process cases for veri/ready_check.py, the module ready-check.sh is a shim over: only the gh, git and
detect-test-command.sh process boundaries are faked."""
import importlib
import json

import pytest
from ready_check_support import (
    NOT_FOUND,
    ONE_TEST_FILE,
    WITH_WORKFLOWS,
    check,
    holding,
    outside_this_repository,  # noqa: F401
)


@pytest.fixture
def ready_check():
    return importlib.import_module("veri.ready_check")


def test_issue_4087_ready_check_prints_an_ok_one_test_file_row_when_detect_test_command_finds_that_tier(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{ONE_TEST_FILE: (0, 'pytest "$1"\n', "")})

    assert "ok    one test file" in lines, lines
    assert (code, lines[-1]) == (0, "ready")


def test_issue_4081_ready_check_prints_a_row_per_state_label_failing_with_the_create_fix_and_exits_1_when_gh_label_list_lacks_one(ready_check, run_cli, fake_processes, tmp_path):
    listed = '[{"name": "ready-for-agent"}, {"name": "pr-ready"}, {"name": "bailed"}, {"name": "parked"}]'
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{"gh label list": (0, listed, ""), "gh api repos/{owner}/{repo}/labels/stopped": NOT_FOUND})

    for label in ("pr-ready", "bailed", "parked"):
        assert f"ok    label {label}" in lines, (label, lines)
    assert "fail  label stopped: create the `stopped` label in the repository" in lines, lines
    assert code == 1


def test_issue_4081_a_state_label_past_the_first_30_labels_reads_ok(ready_check, run_cli, fake_processes, tmp_path):
    names = ["ready-for-agent"] + ["area-%d" % i for i in range(40)] + ["pr-ready", "bailed", "parked", "stopped"]

    def gh_label_list(line, **kwargs):
        argv = line.split()
        limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else 30
        return 0, json.dumps([{"name": n} for n in names[:limit]]), ""

    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{"gh label list": gh_label_list})

    assert [line for line in lines if line.startswith("fail  label")] == [], lines


def test_issue_4662_gh_auth_row_reads_ok_when_graphql_is_refused_and_gh_api_user_answers(ready_check, run_cli, fake_processes, tmp_path):
    refused = (1, "", "GitHub GraphQL is not available from Claude Code sessions; use the REST API")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{
        "gh auth status": refused, "gh label list": refused, "gh api graphql": refused, "gh api user": (0, "{}", "")})

    assert "ok    gh auth" in lines, lines


def test_issue_4662_gh_auth_row_fails_naming_gh_auth_login_when_graphql_is_refused_and_gh_api_user_fails(ready_check, run_cli, fake_processes, tmp_path):
    refused = (1, "", "GitHub GraphQL is not available from Claude Code sessions; use the REST API")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{
        "gh auth status": refused, "gh label list": refused, "gh api graphql": refused, "gh api user": (1, "", "HTTP 401")})

    assert "fail  gh auth: run `gh auth login`" in lines, lines


def test_issue_4662_each_listed_label_row_reads_ok_when_graphql_is_refused_and_each_labels_rest_read_answers(ready_check, run_cli, fake_processes, tmp_path):
    refused = (1, "", "GitHub GraphQL is not available from Claude Code sessions; use the REST API")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{
        "gh auth status": refused, "gh label list": refused, "gh api graphql": refused,
        "gh api repos/{owner}/{repo}/labels/": (0, "{}", "")})

    for label in ("ready-for-agent", "pr-ready", "bailed", "parked", "stopped"):
        assert f"ok    label {label}" in lines, (label, lines)


def test_issue_4662_a_listed_label_row_fails_with_the_create_fix_when_graphql_is_refused_and_its_rest_read_is_404_while_the_other_label_rows_hold(ready_check, run_cli, fake_processes, tmp_path):
    refused = (1, "", "GitHub GraphQL is not available from Claude Code sessions; use the REST API")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{
        "gh auth status": refused, "gh label list": refused, "gh api graphql": refused,
        "gh api repos/{owner}/{repo}/labels/pr-ready": NOT_FOUND})

    assert "fail  label pr-ready: create the `pr-ready` label in the repository" in lines, lines
    for label in ("ready-for-agent", "bailed", "parked", "stopped"):
        assert f"ok    label {label}" in lines, (label, lines)


def test_issue_4662_a_listed_label_row_fails_rather_than_crashing_when_graphql_is_refused_and_its_rest_read_is_a_502_while_the_other_label_rows_hold(ready_check, run_cli, fake_processes, tmp_path):
    refused = (1, "", "GitHub GraphQL is not available from Claude Code sessions; use the REST API")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{
        "gh auth status": refused, "gh label list": refused, "gh api graphql": refused,
        "gh api repos/{owner}/{repo}/labels/parked": (1, "", "gh: Bad Gateway (HTTP 502)\n")})

    assert any(line.startswith("fail  label parked") for line in lines), lines
    for label in ("ready-for-agent", "pr-ready", "bailed", "stopped"):
        assert f"ok    label {label}" in lines, (label, lines)
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


def one_test_file_row(lines):
    return next((line for line in lines if "one test file" in line), None)


def test_issue_4087_ready_check_fails_the_one_test_file_row_naming_the_claude_md_line_and_exits_1_when_that_tier_resolves_to_nothing(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{ONE_TEST_FILE: (3, "", "")})

    row = one_test_file_row(lines)
    assert row is not None and row.startswith("fail  one test file:"), lines
    assert "veri: one test file: <command>" in row and "CLAUDE.md" in row and '"$1"' in row, row
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


def test_issue_4087_ready_check_fails_the_one_test_file_row_naming_exit_2_when_detect_test_command_gives_no_answer(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{ONE_TEST_FILE: (2, "", "")})

    row = one_test_file_row(lines)
    assert row is not None and row.startswith("fail  one test file:"), lines
    assert 'exit 2 from detect-test-command.sh --tier "one test file"' in row, row
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")




def test_issue_4471_ready_check_with_a_claude_md_ci_on_pr_0_line_and_the_variable_unset_prints_an_ok_pull_request_row_in_a_tree_with_no_pull_request_workflow(ready_check, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: 0\n")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{"git ls-tree": (0, "", "")})

    assert "ok    pull_request" in lines, lines


def test_issue_4471_ready_check_with_a_claude_md_ci_on_pr_line_that_is_neither_0_nor_1_and_the_variable_unset_exits_2_with_one_stderr_line_naming_the_line(ready_check, run_cli, fake_processes, tmp_path):
    (tmp_path / "CLAUDE.md").write_text("# notes\n\nveri: ci on pr: maybe\n")
    fake_processes.answers(holding())
    code, out, err = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    assert (code, "veri: ci on pr:" in err and "maybe" in err, len(err.splitlines())) == (2, True, 1), (out, err)


def test_issue_4471_ready_check_with_no_pull_request_workflow_no_variable_and_no_claude_md_line_fails_the_pull_request_row_naming_the_line(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{"git ls-tree": (0, "", "")})

    row = [line for line in lines if line.startswith("fail  pull_request:")]
    assert len(row) == 1 and "VERI_CI_ON_PR" in row[0] and "`veri: ci on pr: 0|1`" in row[0], lines


def trigger_rows(ready_check, run_cli, fake_processes, tmp_path, workflow):
    _, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{**WITH_WORKFLOWS, "git show": (0, workflow, "")})
    return tuple([line for line in lines if line.endswith("  " + name) or ("  " + name + ":") in line] for name in ("pull_request", "push"))


def test_issue_4570_the_pull_request_and_push_rows_accept_a_quoted_on_key(ready_check, run_cli, fake_processes, tmp_path):
    answers = {}
    for quote in ("\"", "'"):
        answers[quote] = trigger_rows(ready_check, run_cli, fake_processes, tmp_path, "%son%s:\n  pull_request:\n  push:\n" % (quote, quote))

    assert answers == {quote: (["ok    pull_request"], ["ok    push"]) for quote in ("\"", "'")}


def test_issue_5362_a_trailing_comment_naming_pull_request_on_a_push_line_does_not_make_the_workflow_trigger_on_pull_request(ready_check, run_cli, fake_processes, tmp_path):
    pull_request, push = trigger_rows(ready_check, run_cli, fake_processes, tmp_path, "on:\n  push: # pull_request later\njobs:\n  a: {}\n")

    assert [line.startswith("fail  pull_request:") for line in pull_request] == [True], pull_request
    assert push == ["ok    push"], push


def test_issue_5362_a_trailing_comment_naming_pull_request_on_the_on_line_itself_does_not_make_the_workflow_trigger_on_pull_request(ready_check, run_cli, fake_processes, tmp_path):
    pull_request, push = trigger_rows(ready_check, run_cli, fake_processes, tmp_path, "on: [push] # pull_request later\njobs:\n  a: {}\n")

    assert [line.startswith("fail  pull_request:") for line in pull_request] == [True], pull_request
    assert push == ["ok    push"], push
