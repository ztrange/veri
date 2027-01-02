"""In-process cases for veri/github.py: rate-limit refusals, their retries and what kind a refusal is."""
import importlib
import importlib.util
import subprocess
import time

import pytest
from veri import github_ready


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_gh_pr_ready_waits_out_a_rate_limit_refusal_that_clears_and_retries_the_rest_route_2581(fake_processes, monkeypatch, github, tmp_path):
    from veri import pr_ready
    monkeypatch.chdir(tmp_path)  # its ready stage's lines go to the case's own .tdd (#4230)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_REFUSAL_SLEEP", raising=False)
    monkeypatch.delenv("VERI_GH_REFUSAL_RETRIES", raising=False)
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "api", "-X", "POST", pulls + "/ccr/ready_for_review"]
    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ["gh", "api", pulls, "--jq", ".head.sha"]:
            return (0, "abc123\n", "")
        if list(args) == ready:
            if fake.argvs.count(ready) == 1:
                return (1, "API rate limit already exceeded\n", "")
            return (0, "{}\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    assert pr_ready.main(["12", "abc123"]) == 0
    assert sleeps == [60]
    assert fake.argvs.count(ready) == 2


def test_gh_pr_ready_retries_a_refused_rest_route_at_most_veri_gh_refusal_retries_times_then_falls_through_to_graphql_2581(fake_processes, monkeypatch, github):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "2")
    monkeypatch.setenv("VERI_GH_REFUSAL_SLEEP", "5")
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "api", "-X", "POST", pulls + "/ccr/ready_for_review"]
    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ready:
            assert fake.argvs.count(ready) <= 10, "still retrying ccr after 10 fake.argvs"
            return (1, "You have exceeded a secondary rate limit\n", "")
        if list(args) == ["gh", "api", pulls, "-q", ".node_id"]:
            return (0, "NODE\n", "")
        if args[:3] == ["gh", "api", "graphql"]:
            return (0, "{}\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    github_ready.gh_pr_ready("12")

    assert fake.argvs.count(ready) == 3
    assert sleeps == [5, 5]
    assert fake.argvs[-1][:3] == ["gh", "api", "graphql"]


def test_gh_pr_ready_with_veri_gh_refusal_retries_unset_retries_a_refused_rest_route_3_times_then_falls_through_to_graphql_2581(fake_processes, monkeypatch, github):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.delenv("VERI_GH_REFUSAL_RETRIES", raising=False)
    monkeypatch.delenv("VERI_GH_REFUSAL_SLEEP", raising=False)
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "api", "-X", "POST", pulls + "/ccr/ready_for_review"]
    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ready:
            assert fake.argvs.count(ready) <= 10, "still retrying ccr after 10 fake.argvs"
            return (1, "You have exceeded a secondary rate limit\n", "")
        if list(args) == ["gh", "api", pulls, "-q", ".node_id"]:
            return (0, "NODE\n", "")
        if args[:3] == ["gh", "api", "graphql"]:
            return (0, "{}\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    github_ready.gh_pr_ready("12")

    assert fake.argvs.count(ready) == 4
    assert sleeps == [60, 60, 60]
    assert fake.argvs[-1][:3] == ["gh", "api", "graphql"]


def test_gh_pr_ready_with_a_rate_limit_refusal_that_never_clears_is_a_no_answer_with_the_refusal_as_the_last_stderr_line_not_a_later_routes_404_2581(fake_processes, monkeypatch, capsys, github, tmp_path):
    from veri import pr_ready
    monkeypatch.chdir(tmp_path)  # its ready stage's lines go to the case's own .tdd (#4230)
    monkeypatch.setenv("VERI_GH_DRIVER", "auto")
    monkeypatch.delenv("VERI_GH_REFUSAL_SLEEP", raising=False)
    monkeypatch.delenv("VERI_GH_REFUSAL_RETRIES", raising=False)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    pulls = "repos/{owner}/{repo}/pulls/12"
    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        assert len(fake.argvs) <= 50, "still calling gh after 50 fake.argvs"
        if list(args) == ["gh", "api", pulls, "--jq", ".head.sha"]:
            return (0, "abc123\n", "")
        if list(args) == ["gh", "pr", "ready", "12"]:
            return (1, "", "API rate limit already exceeded\n")
        return (1, "HTTP 404: Not Found\n", "")

    fake = fake_processes.answers({}, default=fake_run)

    assert pr_ready.main(["12", "abc123"]) == 2
    err_lines = capsys.readouterr().err.splitlines()
    assert err_lines[-1] == "API rate limit already exceeded"


def test_gh_pr_ready_waits_out_a_rate_limit_refusal_that_clears_and_retries_the_graphql_route_2581(fake_processes, monkeypatch, github, tmp_path):
    from veri import pr_ready
    monkeypatch.chdir(tmp_path)  # its ready stage's lines go to the case's own .tdd (#4230)
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
    monkeypatch.delenv("VERI_GH_REFUSAL_SLEEP", raising=False)
    monkeypatch.delenv("VERI_GH_REFUSAL_RETRIES", raising=False)
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "pr", "ready", "12"]
    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ["gh", "api", pulls, "--jq", ".head.sha"]:
            return (0, "abc123\n", "")
        if list(args) == ready:
            if fake.argvs.count(ready) == 1:
                return (1, "", "API rate limit already exceeded\n")
            return (0, "", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    assert pr_ready.main(["12", "abc123"]) == 0
    assert sleeps == [60]
    assert fake.argvs.count(ready) == 2


def test_gh_pr_ready_does_not_retry_a_ccr_404_and_takes_no_sleep_before_falling_through_to_graphql_2581(fake_processes, monkeypatch, github):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    sleeps = []
    monkeypatch.setattr(time, "sleep", lambda seconds: sleeps.append(seconds))
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "api", "-X", "POST", pulls + "/ccr/ready_for_review"]
    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ready:
            assert fake.argvs.count(ready) <= 10, "still retrying ccr after 10 fake.argvs"
            return (1, "gh: HTTP 404: Not Found\n", "")
        if list(args) == ["gh", "api", pulls, "-q", ".node_id"]:
            return (0, "NODE\n", "")
        if args[:3] == ["gh", "api", "graphql"]:
            return (0, "{}\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    github_ready.gh_pr_ready("12")

    assert fake.argvs.count(ready) == 1
    assert sleeps == []
    assert fake.argvs[-1][:3] == ["gh", "api", "graphql"]


def test_gh_pr_ready_with_a_non_integer_veri_gh_refusal_sleep_is_a_no_answer_naming_the_variable_when_ccr_answers_a_rate_limit_refusal_2581(fake_processes, monkeypatch, capsys, github):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setenv("VERI_GH_REFUSAL_SLEEP", "abc")
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "api", "-X", "POST", pulls + "/ccr/ready_for_review"]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ready:
            return (1, "API rate limit already exceeded\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    with pytest.raises(github.NoAnswer):
        github_ready.gh_pr_ready("12")
    assert "VERI_GH_REFUSAL_SLEEP" in capsys.readouterr().err


def test_gh_pr_ready_with_a_negative_veri_gh_refusal_retries_is_a_no_answer_naming_the_variable_when_ccr_answers_a_rate_limit_refusal_2581(fake_processes, monkeypatch, capsys, github):
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "-1")
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    pulls = "repos/{owner}/{repo}/pulls/12"
    ready = ["gh", "api", "-X", "POST", pulls + "/ccr/ready_for_review"]

    def fake_run(line, **kwargs):
        args = fake.argvs[-1]
        if list(args) == ready:
            return (1, "API rate limit already exceeded\n", "")
        return (1, "", "")

    fake = fake_processes.answers({}, default=fake_run)

    with pytest.raises(github.NoAnswer):
        github_ready.gh_pr_ready("12")
    assert "VERI_GH_REFUSAL_RETRIES" in capsys.readouterr().err


def test_a_failed_graphql_gh_call_carries_gh_stderr_in_the_no_answer_detail_only_when_the_call_asked_for_it_piped_3651(fake_processes, monkeypatch, github):
    """The fake honours the stderr argument like the real subprocess: no text unless PIPE was passed, so a
    caller that stops capturing stderr loses the 'HTTP 503' that dispatch.sh's retry reads from the detail."""
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")

    def fake_run(line, **kwargs):
        said = "gh: Service Unavailable (HTTP 503)\n" if kwargs.get("stderr") == subprocess.PIPE else None
        return (1, "", said)

    fake_processes.answers({}, default=fake_run)

    with pytest.raises(github.NoAnswer) as no_answer:
        github.gh_list("repos/{owner}/{repo}/pulls", "pr", "list", "--json", "number")

    assert no_answer.value.detail == "gh: Service Unavailable (HTTP 503)\n"


@pytest.mark.parametrize("text, kind", [
    ("gh: API rate limit exceeded for user (HTTP 403)", "rate-limit"),
    ("HTTP 403: secondary thing\nRetry-After: 30", "rate-limit"),
    ("X-RateLimit-Remaining: 0", "rate-limit"),
    ("HTTP 502: Bad Gateway", "transient"),
    ("error connecting to api.github.com", "transient"),
    ("HTTP 404: Not Found", "refused"),
    ("", "refused"),
])
def test_refusal_kind_names_what_kind_of_refusal_gh_stderr_describes(github, text, kind):
    assert github.refusal_kind(text) == kind


def test_a_rate_limit_marker_wins_over_a_transient_one(github):
    assert github.refusal_kind("HTTP 503 and then: rate limit exceeded") == "rate-limit"


def test_a_network_level_failure_mid_read_is_transient_5378(github):
    url = 'Get "https://api.github.com/repos/o/r/issues?state=all&per_page=100&page=7": '
    texts = [
        url + "read tcp 192.168.1.2:50000->140.82.112.6:443: read: connection reset by peer",
        url + "dial tcp 140.82.112.6:443: i/o timeout",
        url + "net/http: TLS handshake timeout",
        url + "unexpected EOF",
    ]

    assert [github.refusal_kind(text) for text in texts] == ["transient"] * 4


def test_a_request_ended_by_a_bare_eof_is_transient_5378(github):
    text = 'Get "https://api.github.com/repos/o/r/issues?state=all&per_page=100&page=7": EOF'

    assert github.refusal_kind(text) == "transient"


def test_a_rate_limit_marker_wins_over_a_network_level_failure_5378(github):
    texts = [
        "read: connection reset by peer\nAPI rate limit exceeded",
        "i/o timeout\nRetry-After: 30",
        "TLS handshake timeout\nX-RateLimit-Remaining: 0",
        "unexpected EOF\nsecondary rate limit",
    ]

    assert [github.refusal_kind(text) for text in texts] == ["rate-limit"] * 4


@pytest.mark.parametrize("answer, detail, kind", [
    ("", "API rate limit exceeded", "rate-limit"),
    ("API rate limit exceeded", "", "rate-limit"),
    ("", "HTTP 503", "transient"),
    ("", "", "refused"),
    ("partial answer", "", "refused"),
])
def test_no_answer_kind_classifies_its_detail_else_its_answer(github, answer, detail, kind):
    assert github.NoAnswer(answer, detail).kind == kind
