"""In-process cases for veri/issue_claims.py: who holds an issue, and the refusal of a run whose issue another holds."""
import importlib
import json

import pytest

LS_REMOTE = "git ls-remote --heads origin refs/heads/tdd/7-*"
SHA = "1111111111111111111111111111111111111111"
HELD = "%s\trefs/heads/tdd/7-slug\n" % SHA
GITHUB = "https://github.com/o/r.git\n"
PR = "https://github.com/o/r/pull/9"


@pytest.fixture
def issue_claims():
    return importlib.import_module("veri.issue_claims")


@pytest.fixture(autouse=True)
def case_works_in_its_scratch_tree(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)


def origin_answering(fake_processes, code, stdout):
    return fake_processes.answers({LS_REMOTE: (code, stdout, "")}, exact=True)


def github_answering(tmp_path, monkeypatch, name, records):
    (tmp_path / name).write_text(json.dumps(records))
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))


def open_pr(body, url=PR, cross=False):
    return {"state": "OPEN", "isCrossRepository": cross, "body": body, "url": url}


def merged_pr(body, cross=False):
    return {"number": 9, "state": "MERGED", "baseRefName": "stack", "isCrossRepository": cross, "body": body, "url": PR}


@pytest.mark.parametrize("code, stdout, branch", [(0, HELD, "tdd/7-slug"), (0, "", ""), (2, HELD, None)])
def test_remote_issue_branch_names_origins_branch_of_the_issue_else_empty_and_none_when_origin_gives_no_answer(
        fake_processes, issue_claims, code, stdout, branch):
    fake = origin_answering(fake_processes, code, stdout)

    assert (issue_claims.remote_issue_branch("tdd/7"), fake.calls) == (branch, [LS_REMOTE])


@pytest.mark.parametrize("url, asked", [(GITHUB, True), ("git@github.com:o/r.git\n", True),
                                        ("/srv/origin.git\n", False), ("file:///srv/origin.git\n", False)])
def test_github_origin_is_true_for_a_remote_url_and_false_for_a_local_path(issue_claims, url, asked):
    assert issue_claims.github_origin(url) is asked


def test_github_origin_is_true_for_a_local_path_when_a_fixture_directory_is_set(tmp_path, monkeypatch, issue_claims):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))

    assert issue_claims.github_origin("/srv/origin.git\n") is True


@pytest.mark.parametrize("prs, claim", [([open_pr("Closes #63", "other"), open_pr("Closes #62")], PR),
                                        ([open_pr("Closes #62", url="")], "an open PR"),
                                        ([open_pr("Closes #63")], ""), ([open_pr("Closes #62", cross=True)], ""),
                                        ([dict(open_pr("Closes #62"), state="CLOSED")], "")])
def test_claiming_pr_names_the_open_pull_request_of_this_repository_that_closes_the_issue(
        tmp_path, monkeypatch, issue_claims, prs, claim):
    github_answering(tmp_path, monkeypatch, "prs.json", prs)

    assert issue_claims.claiming_pr("62", GITHUB) == claim


def test_claiming_pr_is_none_when_github_gives_no_answer_and_empty_when_origin_is_not_githubs(
        tmp_path, monkeypatch, issue_claims):
    assert issue_claims.claiming_pr("62", "/srv/origin.git\n") == ""

    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))

    assert issue_claims.claiming_pr("62", GITHUB) is None


@pytest.mark.parametrize("prs, joined", [([merged_pr("Closes #7")], True), ([merged_pr("Closes #8")], False),
                                         ([merged_pr("Closes #7", cross=True)], False)])
def test_joined_claim_tells_whether_a_pull_request_merged_into_the_stack_closes_the_issue(
        tmp_path, monkeypatch, issue_claims, prs, joined):
    github_answering(tmp_path, monkeypatch, "stack-prs.json", prs)

    assert issue_claims.joined_claim("7", GITHUB, "stack") is joined


def test_joined_claim_is_none_when_github_gives_no_answer_and_false_when_origin_is_not_githubs(
        tmp_path, monkeypatch, issue_claims):
    assert issue_claims.joined_claim("7", "/srv/origin.git\n", "stack") is False

    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))

    assert issue_claims.joined_claim("7", GITHUB, "stack") is None


def test_outage_held_refusal_refuses_naming_the_first_tracked_branch_and_passes_when_there_is_none(
        capsys, issue_claims):
    assert (issue_claims.outage_held_refusal([]), capsys.readouterr()[:]) == (None, ("", ""))

    assert (issue_claims.outage_held_refusal(["tdd/7-slug", "tdd/7-other"]), capsys.readouterr()[:]) == (
        2, ("", "issue-worktree: GitHub reports a Git Operations outage and this clone already tracks"
                " origin/tdd/7-slug — another run holds the issue; origin cannot be asked until the outage ends\n"))


@pytest.mark.parametrize("stdout, code, stderr", [
    (HELD, 2, "issue-worktree: tdd/7-my-slug is already on origin — another run holds it;"
              " to take it over run: issue-worktree.sh --take-over 7 my-slug\n"),
    ("", None, "")])
def test_held_refusal_refuses_with_the_take_over_command_only_when_origin_holds_the_issue(
        fake_processes, capsys, issue_claims, stdout, code, stderr):
    origin_answering(fake_processes, 0, stdout)

    assert (issue_claims.held_refusal("tdd/7-my-slug"), capsys.readouterr()[:]) == (code, ("", stderr))


@pytest.mark.parametrize("claim, code, stderr", [
    ("", None, ""),
    ("the-claim", 2, "issue-worktree: the-claim holds it\n"),
    (None, 2, "issue-worktree: the lookup got no answer — cannot tell whether another run claimed the issue\n")])
def test_claim_refusal_passes_no_claim_and_refuses_a_claim_or_no_answer(capsys, issue_claims, claim, code, stderr):
    assert (issue_claims.claim_refusal(claim, "the lookup", "holds it"), capsys.readouterr()[:]) == (
        code, ("", stderr))


@pytest.mark.parametrize("status, stdout, code, stderr", [
    (0, "", None, ""),
    (0, HELD, 2, "issue-worktree: tdd/7-slug is already on origin — another run claimed the issue\n"),
    (2, "", 2, "issue-worktree: git ls-remote origin got no answer"
               " — cannot tell whether another run claimed the issue\n")])
def test_branch_claim_refusal_refuses_an_issue_origin_holds_a_branch_of_or_cannot_be_asked_about(
        fake_processes, capsys, issue_claims, status, stdout, code, stderr):
    origin_answering(fake_processes, status, stdout)

    assert (issue_claims.branch_claim_refusal("7"), capsys.readouterr()[:]) == (code, ("", stderr))


@pytest.mark.parametrize("prs, code, stderr", [
    ([], None, ""),
    ([open_pr("Closes #62")], 2, "issue-worktree: %s claims the issue (Closes #62)\n" % PR),
    (None, 2, "issue-worktree: the open-PR lookup got no answer"
              " — cannot tell whether another run claimed the issue\n")])
def test_pr_claim_refusal_refuses_an_issue_an_open_pull_request_closes_or_github_cannot_be_asked_about(
        tmp_path, monkeypatch, capsys, issue_claims, prs, code, stderr):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    if prs is not None:
        github_answering(tmp_path, monkeypatch, "prs.json", prs)

    got = issue_claims.pr_claim_refusal("62", GITHUB)

    assert (got, capsys.readouterr().err.splitlines(True)[-1:]) == (code, [stderr] if stderr else [])


@pytest.mark.parametrize("prs, code, stderr", [
    ([], None, ""),
    ([merged_pr("Closes #7")], 2, "issue-worktree: a pull request merged into the stack branch stack claims the issue"
                                  " (Closes #7): its run has joined and the issue stays claimed until it lands\n"),
    (None, 2, "issue-worktree: the lookup of pull requests merged into stack got no answer"
              " — cannot tell whether a joined run claims the issue\n")])
def test_join_refusal_refuses_an_issue_a_pull_request_merged_into_the_stack_closes_or_github_cannot_be_asked_about(
        tmp_path, monkeypatch, capsys, issue_claims, prs, code, stderr):
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    if prs is not None:
        github_answering(tmp_path, monkeypatch, "stack-prs.json", prs)

    got = issue_claims.join_refusal("tdd/7-slug", GITHUB, "stack")

    assert (got, capsys.readouterr().err.splitlines(True)[-1:]) == (code, [stderr] if stderr else [])
