"""In-process cases for veri/ready_check.py: the token scopes, label, actions read and run state ignore rows."""
import importlib
import json
import os
import shlex

import pytest
from ready_check_support import (
    ACTIONS_RUNS,
    NOT_FOUND,
    ONE_TEST_FILE,
    WITH_WORKFLOWS,
    check,
    holding,
    outside_this_repository,  # noqa: F401
    tree_state,
)


@pytest.fixture
def ready_check():
    return importlib.import_module("veri.ready_check")


SSH_ORIGIN = (0, "git@github.com:o/r.git\n", "")


HTTPS_ORIGIN = (0, "https://github.com/o/r.git\n", "")


def user_headers(scopes=None):
    """`gh api -i user`'s answer: a status line and headers, X-Oauth-Scopes listing <scopes> unless None, then the body."""
    scope_line = "" if scopes is None else "X-Oauth-Scopes: %s\r\n" % scopes
    return 0, "HTTP/2.0 200 OK\r\nContent-Type: application/json\r\n%s\r\n{\"login\": \"o\"}" % scope_line, ""


def token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **overrides):
    _, lines = check(ready_check, run_cli, fake_processes, tmp_path, **overrides)
    return next(line for line in lines if "token scopes" in line)


def test_issue_4089_token_scopes_row_is_ok_when_the_header_lists_repo_and_origin_is_not_https(ready_check, run_cli, fake_processes, tmp_path):
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": user_headers("gist, repo"), "git remote get-url --push origin": SSH_ORIGIN})

    assert line == "ok    token scopes"


def test_issue_4089_token_scopes_row_over_an_https_origin_fails_without_workflow_its_fix_refreshing_that_scope(ready_check, run_cli, fake_processes, tmp_path):
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": user_headers("repo"), "git remote get-url --push origin": HTTPS_ORIGIN})

    assert line == "fail  token scopes: gh auth refresh -s workflow"


def test_issue_4089_token_scopes_row_over_an_https_origin_lacking_both_scopes_names_each_in_its_fix(ready_check, run_cli, fake_processes, tmp_path):
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": user_headers("gist"), "git remote get-url --push origin": HTTPS_ORIGIN})

    assert line == "fail  token scopes: gh auth refresh -s repo,workflow"


def test_issue_4089_token_scopes_row_reads_https_from_origins_push_url_not_its_fetch_url(ready_check, run_cli, fake_processes, tmp_path):
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": user_headers("repo"), "git remote get-url --push origin": HTTPS_ORIGIN,
                                                                                 "git remote get-url origin": SSH_ORIGIN})

    assert line == "fail  token scopes: gh auth refresh -s workflow"


def test_issue_4089_token_scopes_row_with_no_x_oauth_scopes_header_reads_not_verifiable(ready_check, run_cli, fake_processes, tmp_path):
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": user_headers(None), "git remote get-url --push origin": SSH_ORIGIN})

    assert line == "not verifiable  token scopes"


def test_issue_4089_token_scopes_row_fails_saying_no_answer_was_obtained_when_gh_api_user_itself_fails(ready_check, run_cli, fake_processes, tmp_path):
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": (1, "", "error connecting to api.github.com\n"), "git remote get-url": SSH_ORIGIN})

    assert line == "fail  token scopes: no answer was obtained (gh api -i user exited 1)"


def test_issue_4089_token_scopes_row_says_what_github_answered_when_gh_api_user_gets_a_non_2xx_status(ready_check, run_cli, fake_processes, tmp_path):
    unauthorized = "HTTP/2.0 401 Unauthorized\r\nContent-Type: application/json\r\n\r\n{\"message\": \"Bad credentials\"}"
    line = token_scopes_line(ready_check, run_cli, fake_processes, tmp_path, **{"gh api -i user": (1, unauthorized, "gh: Bad credentials (HTTP 401)\n"), "git remote get-url": SSH_ORIGIN})

    assert line.startswith("fail  token scopes:") and "HTTP/2.0 401 Unauthorized" in line and "no answer" not in line, line


def label_line(ready_check, run_cli, fake_processes, tmp_path, name, answer):
    path = "gh api repos/{owner}/{repo}/labels/" + name.replace(" ", "%20").replace("/", "%2F")
    _, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{path: answer})
    return next(line for line in lines if line.startswith(("ok    label %s" % name, "fail  label %s:" % name)))


def test_issue_4089_the_label_row_for_veri_priority_label_is_ok_when_it_answers_and_fails_on_404_with_gh_label_create(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_PRIORITY_LABEL", "urgent")

    assert label_line(ready_check, run_cli, fake_processes, tmp_path, "urgent", (0, '{"name": "urgent"}', "")) == "ok    label urgent"
    assert label_line(ready_check, run_cli, fake_processes, tmp_path, "urgent", NOT_FOUND) == "fail  label urgent: gh label create urgent"


def test_issue_4089_the_label_bug_row_is_ok_when_it_answers_and_fails_on_404_with_gh_label_create_bug(ready_check, run_cli, fake_processes, tmp_path):
    assert label_line(ready_check, run_cli, fake_processes, tmp_path, "bug", (0, '{"name": "bug"}', "")) == "ok    label bug"
    assert label_line(ready_check, run_cli, fake_processes, tmp_path, "bug", NOT_FOUND) == "fail  label bug: gh label create bug"


def test_issue_4089_a_label_row_whose_call_fails_other_than_404_says_no_answer_was_obtained_not_gh_label_create(ready_check, run_cli, fake_processes, tmp_path):
    line = label_line(ready_check, run_cli, fake_processes, tmp_path, "bug", (1, "", "gh: Bad Gateway (HTTP 502)\n"))

    assert line.startswith("fail  label bug: no answer was obtained") and "gh label create" not in line, line


def test_issue_4089_a_label_row_encodes_the_name_in_the_api_path_and_quotes_it_in_the_fix(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_PRIORITY_LABEL", "needs triage/a")

    assert label_line(ready_check, run_cli, fake_processes, tmp_path, "needs triage/a", (0, "{}", "")) == "ok    label needs triage/a"
    assert label_line(ready_check, run_cli, fake_processes, tmp_path, "needs triage/a", NOT_FOUND) == "fail  label needs triage/a: gh label create 'needs triage/a'"


def actions_read_line(ready_check, run_cli, fake_processes, tmp_path, **overrides):
    _, lines = check(ready_check, run_cli, fake_processes, tmp_path, **overrides)
    return next(line for line in lines if "actions read" in line)


def test_issue_4089_the_actions_read_row_is_ok_when_the_runs_call_exits_0_and_fails_otherwise(ready_check, run_cli, fake_processes, tmp_path):
    held = actions_read_line(ready_check, run_cli, fake_processes, tmp_path, **{**WITH_WORKFLOWS, ACTIONS_RUNS: (0, '{"workflow_runs": []}', "")})
    refused = actions_read_line(ready_check, run_cli, fake_processes, tmp_path, **{**WITH_WORKFLOWS, ACTIONS_RUNS: (1, "", "gh: Resource not accessible by integration (HTTP 403)\n")})

    assert held == "ok    actions read"
    assert refused.startswith("fail  actions read:") and "actions: read" in refused, refused


def test_issue_4089_the_actions_read_row_reads_skipped_with_no_workflows_at_the_default_branch_tip(ready_check, run_cli, fake_processes, tmp_path):
    line = actions_read_line(ready_check, run_cli, fake_processes, tmp_path, **{"git symbolic-ref": (0, "origin/main\n", ""), "git ls-tree": (0, "", "")})

    assert line == "skipped  actions read"


RUN_STATE_RULE = (".tdd/*\n!.tdd/issue-*.md\n.tdd/issue-*-*.md\n!.tdd/issue-*-added.md\n"
                  "!.tdd/issue-*-refactor-owed.md\n!.tdd/issue-*-metrics.md\n")


def unwritable(monkeypatch, denied):
    """os.access answering W_OK for a path in <denied> as a non-root user meets a read-only file (chmod is no proof,
    since uid 0 ignores it)."""
    real_access = os.access

    def access(path, mode, *rest, **kwargs):
        if mode & os.W_OK and os.path.realpath(path) in denied:
            return False
        return real_access(path, mode, *rest, **kwargs)
    monkeypatch.setattr(os, "access", access)


def run_state_line(ready_check, run_cli, fake_processes, tmp_path, common):
    _, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{"git rev-parse --git-common-dir": (0, str(common) + "\n", "")})
    return next(line for line in lines if "run-state ignore" in line)


def test_issue_4089_the_run_state_ignore_row_is_ok_when_each_file_carries_the_rule_or_is_writable_and_fails_naming_the_one_that_is_neither(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    common = tmp_path / "common.git"
    (common / "info").mkdir(parents=True)
    exclude = common / "info" / "exclude"
    exclude.write_text("# git ls-files --others --exclude-from=.git/info/exclude\n")
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text(RUN_STATE_RULE)
    denied = {os.path.realpath(gitignore)}
    unwritable(monkeypatch, denied)

    assert run_state_line(ready_check, run_cli, fake_processes, tmp_path, common) == "ok    run-state ignore"
    denied.add(os.path.realpath(exclude))
    line = run_state_line(ready_check, run_cli, fake_processes, tmp_path, common)
    assert line == f"fail  run-state ignore: chmod u+w {shlex.quote(str(exclude))}", line


def test_issue_4089_the_run_state_ignore_row_fails_naming_a_file_that_carries_the_rule_only_in_part(ready_check, run_cli, fake_processes, tmp_path):
    common = tmp_path / "common.git"
    (common / "info").mkdir(parents=True)
    (common / "info" / "exclude").write_text(RUN_STATE_RULE)
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("!.tdd/issue-*-metrics.md\n")

    line = run_state_line(ready_check, run_cli, fake_processes, tmp_path, common)

    assert line.startswith("fail  run-state ignore:") and str(gitignore) in line and "in part" in line, line


def test_4338_the_run_state_ignore_fix_for_a_partial_rule_names_the_rules_lines_without_counting_them(ready_check, run_cli, fake_processes, tmp_path):
    (tmp_path / "common.git" / "info").mkdir(parents=True)
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("!.tdd/issue-*-metrics.md\n")

    line = run_state_line(ready_check, run_cli, fake_processes, tmp_path, tmp_path / "common.git")

    assert line.startswith(f"fail  run-state ignore: {gitignore} carries veri's run-state rule only in part, or out of "
                           "order: complete those lines, in that order, or remove them; run `grep -nF"), line


def test_issue_4089_the_run_state_ignore_row_writes_nothing_to_stderr_for_a_partial_rule(ready_check, run_cli, fake_processes, tmp_path):
    (tmp_path / "common.git" / "info").mkdir(parents=True)
    (tmp_path / ".gitignore").write_text("!.tdd/issue-*-metrics.md\n")
    fake_processes.answers(holding(**{"git rev-parse --git-common-dir": (0, str(tmp_path / "common.git") + "\n", "")}))
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    home = tmp_path / "scratch-home"
    home.mkdir(exist_ok=True)

    _, out, err = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    assert any(line.startswith("fail  run-state ignore:") and "run `grep -nF" in line for line in out.splitlines()), out
    assert "run-state" not in err and "ensure-run-state-ignored" not in err, err


def test_issue_4089_ready_check_prints_the_new_rows_and_counts_a_not_verifiable_or_skipped_row_as_no_fail(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.setenv("VERI_CI_ON_PR", "1")
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **{
        "git ls-tree": (0, "", ""), "gh api -i user": user_headers(None), ONE_TEST_FILE: (0, 'pytest "$1"\n', "")})

    for row in ("not verifiable  token scopes", "ok    label priority", "ok    label bug", "skipped  actions read", "ok    run-state ignore"):
        assert row in lines, (row, lines)
    assert [line for line in lines if line.startswith("fail")] == [
        "fail  push: add a workflow under .github/workflows/ that triggers on push to the default branch"], lines
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


WRITING_FLAGS = ("-f", "-F", "--field", "--raw-field", "--input")


def test_issue_4089_the_new_rows_failing_make_only_rest_reads_through_gh_and_git_write_no_file_and_name_one_command_or_settings_key_each(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    repo = tmp_path / "my repo"
    common = repo / ".git"
    (common / "info").mkdir(parents=True)
    (common / "info" / "exclude").write_text("")
    (repo / ".gitignore").write_text("")
    (repo / ".claude").mkdir()
    (repo / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    home = tmp_path / "scratch-home"
    home.mkdir()
    monkeypatch.chdir(repo)
    unwritable(monkeypatch, {os.path.realpath(repo / ".gitignore"), os.path.realpath(common / "info" / "exclude")})
    fake = fake_processes.answers(holding(**{
        "gh api -i user": user_headers("gist"), "git remote get-url --push origin": HTTPS_ORIGIN,
        "gh api repos/{owner}/{repo}/labels/": NOT_FOUND, **WITH_WORKFLOWS,
        ACTIONS_RUNS: (1, "", "gh: Resource not accessible by integration (HTTP 403)\n"),
        "git rev-parse --git-common-dir": (0, str(common) + "\n", "")}))
    before = tree_state(tmp_path)

    def failing_rows():
        _, out, _ = run_cli(ready_check, [str(repo)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
        found = []
        for line in out.splitlines():
            head, _, fix = line.partition(": ")
            if head.startswith("fail  ") and head[6:] in ("token scopes", "label bug", "actions read", "run-state ignore") or head.startswith("fail  label "):
                found.append((head[6:], fix))
        return found

    rows = failing_rows()

    assert tree_state(tmp_path) == before
    assert {"token scopes", "label bug", "actions read", "run-state ignore"} <= {name for name, _ in rows}, rows
    assert any(name.startswith("label ") and name != "label bug" for name, _ in rows), rows
    assert {argv[0] for argv in fake.argvs if argv[0] in ("gh", "git")} == {"gh", "git"}, fake.calls
    for argv in (a for a in fake.argvs if a[0] == "gh"):
        assert argv[1] in ("api", "auth", "label"), argv
        assert "graphql" not in argv, argv
        assert not any(flag in argv for flag in WRITING_FLAGS), argv
        methods = [argv[i + 1] for i, arg in enumerate(argv[:-1]) if arg in ("-X", "--method")]
        assert set(methods) <= {"GET"}, argv
    (repo / ".gitignore").write_text("!.tdd/issue-*-metrics.md\n")
    partial = tree_state(tmp_path)
    rows += [row for row in failing_rows() if row[0] == "run-state ignore"]
    assert tree_state(tmp_path) == partial
    assert all(fix for _, fix in rows), rows
    for name, fix in rows:
        words = shlex.split(fix) if "`" not in fix else []
        one_command = ("\n" not in fix and "—" not in fix and words and words[0] in ("gh", "chmod", "grep")
                       and not any(word in (";", "&&", "||", "|") for word in words))
        settings_key = "\n" not in fix and fix.count("`") == 2
        assert one_command or settings_key, (name, fix)
        if words and words[0] in ("chmod", "grep"):
            assert words[-1] == os.path.abspath(".gitignore"), (name, fix)
