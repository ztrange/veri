"""In-process cases for veri/github.py: gh_pr_reready turning a PR to draft and back to ready."""
import importlib
import importlib.util

import pytest
from veri import github_ready


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


@pytest.mark.parametrize("driver", ["rest", "auto", "graphql"])
def test_4992_gh_pr_reready_turns_the_pr_back_to_draft_over_the_graphql_api_then_marks_it_ready_without_gh_pr_porcelain(fake_processes, monkeypatch, github, driver):
    monkeypatch.setenv("VERI_GH_DRIVER", driver)
    pulls = "repos/{owner}/{repo}/pulls/12"
    def fake_run(line, **kwargs):
        args = list(fake.argvs[-1])
        if args == ["gh", "api", pulls, "-q", ".node_id"]:
            return (0, "PR_node\n", "")
        if args[:3] == ["gh", "api", "graphql"] or args[:2] == ["gh", "pr"]:
            return (0, "{}\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    github_ready.gh_pr_reready("12")

    calls = [" ".join(argv) for argv in fake.argvs]
    to_draft = [i for i, call in enumerate(calls) if "convertPullRequestToDraft" in call]
    to_ready = [i for i, call in enumerate(calls) if "markPullRequestReadyForReview" in call or call.startswith("gh pr ready")]
    undo = [call for call in calls if "--undo" in call]
    assert (len(to_draft), bool(to_draft and to_ready) and to_ready[-1] > to_draft[0], undo) == (1, True, [])


def test_4992_gh_pr_reready_whose_draft_call_fails_never_marks_ready_and_names_the_pr_on_stderr(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    pulls = "repos/{owner}/{repo}/pulls/12"
    def fake_run(line, **kwargs):
        if list(fake.argvs[-1]) == ["gh", "api", pulls, "-q", ".node_id"]:
            return (0, "PR_node\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    github_ready.gh_pr_reready("12")

    calls = [" ".join(argv) for argv in fake.argvs]
    readied = [call for call in calls if "ready" in call.lower() and "convertPullRequestToDraft" not in call]
    assert (readied, "PR 12 could not be turned back to draft" in capsys.readouterr().err) == ([], True)


def test_4992_gh_pr_reready_whose_ready_gets_no_answer_on_any_route_returns_and_names_the_pr_on_stderr(fake_processes, monkeypatch, capsys, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "0")
    pulls = "repos/{owner}/{repo}/pulls/12"
    def fake_run(line, **kwargs):
        args = " ".join(fake.argvs[-1])
        if args == "gh api %s -q .node_id" % pulls:
            return (0, "PR_node\n", "")
        if "convertPullRequestToDraft" in args:
            return (0, "{}\n", "")
        return (1, "", "HTTP 404\n")

    fake = fake_processes.answers({}, default=fake_run)

    github_ready.gh_pr_reready("12")

    assert "PR 12 is a draft again and got no answer marking it ready" in capsys.readouterr().err
