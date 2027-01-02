"""In-process cases for veri/github.py: the line each bounded gh call notes under VERI_HOME."""
import importlib
import importlib.util
import json
import sys
import time

import pytest

from process_fakes import HANGS


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_6311_a_gh_api_read_through_bounded_appends_one_line_to_the_utc_days_file_of_veri_home(github, fake_processes, monkeypatch, tmp_path):
    fake_processes.answers({"gh api rate_limit": (1, "", "")})
    for name in ("VERI_ISSUE", "VERI_STATE_LABEL_ISSUE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(sys, "argv", ["/opt/veri/scripts/probe.py", "--flag"])
    try:
        with monkeypatch.context() as clock:
            clock.setenv("TZ", "Etc/GMT-14")
            time.tzset()
            clock.setattr(time, "time", lambda: 1767225599.75)
            github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)
    finally:
        time.tzset()

    written = {path.name: [json.loads(line) for line in path.read_text().splitlines()]
               for path in (tmp_path / "gh-calls").glob("*")}
    assert written == {"2025-12-31.jsonl": [
        {"ts": 1767225599, "issue": "", "script": "probe.py", "method": "GET", "path": "rate_limit", "exit": 1}]}
    assert type(written["2025-12-31.jsonl"][0]["ts"]) is int


def test_6311_a_bounded_call_that_starts_no_gh_process_leaves_no_gh_calls_file_under_veri_home(github, fake_processes, tmp_path):
    fake = fake_processes.answers({"glab api rate_limit": (0, "", ""),
                                   "gh api rate_limit": FileNotFoundError(2, "No such file or directory", "gh")})

    github.bounded(["glab", "api", "rate_limit"], capture_output=True, text=True)
    with pytest.raises(FileNotFoundError):
        github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)

    assert (fake.calls, list(tmp_path.glob("gh-calls/*"))) == (["glab api rate_limit", "gh api rate_limit"], [])


def test_6311_a_line_that_cannot_be_written_under_veri_home_leaves_the_bounded_calls_answer_and_streams_as_they_were(github, fake_processes, monkeypatch, tmp_path, capfd):
    fake_processes.answers({"gh api rate_limit": (1, "answered\n", "refused\n")})
    home = tmp_path / "home-that-is-a-file"
    home.write_text("")

    def call():
        done = github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    writable = call()
    capfd.readouterr()
    monkeypatch.setenv("VERI_HOME", str(home))
    unwritable = call()

    assert (unwritable, tuple(capfd.readouterr()), home.read_text()) == (writable, ("", ""), "")
    assert writable == (1, "answered\n", "refused\n")


def test_6311_a_noted_lines_issue_is_veri_issue_also_when_the_state_label_issue_names_another(github, fake_processes, monkeypatch, tmp_path):
    fake_processes.answers({"gh api rate_limit": (0, "", "")})
    monkeypatch.setenv("VERI_ISSUE", "41")
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "57")

    github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)

    assert [json.loads(line)["issue"] for path in (tmp_path / "gh-calls").glob("*")
            for line in path.read_text().splitlines()] == ["41"]


def test_6311_a_noted_lines_issue_is_the_state_label_issue_when_veri_issue_is_unset_or_empty(github, fake_processes, monkeypatch, tmp_path):
    fake_processes.answers({"gh api rate_limit": (0, "", "")})
    monkeypatch.setenv("VERI_STATE_LABEL_ISSUE", "57")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)
    monkeypatch.setenv("VERI_ISSUE", "")
    github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)

    assert [json.loads(line)["issue"] for path in sorted((tmp_path / "gh-calls").glob("*"))
            for line in path.read_text().splitlines()] == ["57", "57"]


def test_6311_a_noted_lines_path_is_the_endpoint_wherever_it_stands_and_no_option_value_is_written(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))
    options = [("-H", "x-header: held-h"), ("-q", ".held_q"), ("--jq", ".held_jq"), ("-f", "a=held-f"),
               ("-F", "b=held-typed"), ("--field", "c=held-field"), ("--input", "held-input.json")]
    flat = [word for option in options for word in option]

    github.bounded(["gh", "api", *flat, "rate_limit"], capture_output=True, text=True)
    github.bounded(["gh", "api", "rate_limit", *flat], capture_output=True, text=True)

    written = "".join(path.read_text() for path in sorted((tmp_path / "gh-calls").glob("*")))
    assert ([json.loads(line)["path"] for line in written.splitlines()],
            [value for _, value in options if value in written]) == (["rate_limit", "rate_limit"], [])


def test_6311_a_noted_lines_path_is_the_endpoint_after_raw_field_header_host_cache_template_and_preview_options(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))
    options = [("--raw-field", "d=held-raw"), ("--header", "x-header: held-header"), ("--hostname", "held-host.invalid"),
               ("--cache", "4321s"), ("-t", "held-t"), ("--template", "held-template"), ("-p", "held-p"),
               ("--preview", "held-preview")]

    github.bounded(["gh", "api", *[word for option in options for word in option], "rate_limit"],
                   capture_output=True, text=True)

    written = "".join(path.read_text() for path in sorted((tmp_path / "gh-calls").glob("*")))
    assert ([json.loads(line)["path"] for line in written.splitlines()],
            [value for _, value in options if value in written]) == (["rate_limit"], [])


def test_6311_a_noted_lines_path_is_the_endpoint_after_the_method_option(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))

    github.bounded(["gh", "api", "--method", "DELETE", "rate_limit"], capture_output=True, text=True)

    assert [json.loads(line)["path"] for path in (tmp_path / "gh-calls").glob("*")
            for line in path.read_text().splitlines()] == ["rate_limit"]


def test_6311_a_noted_lines_method_is_the_one_the_x_or_method_option_names_also_with_fields(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))

    github.bounded(["gh", "api", "-X", "PATCH", "rate_limit", "-f", "a=b"], capture_output=True, text=True)
    github.bounded(["gh", "api", "rate_limit", "-F", "c=1", "--method", "DELETE"], capture_output=True, text=True)

    assert [json.loads(line)["method"] for path in sorted((tmp_path / "gh-calls").glob("*"))
            for line in path.read_text().splitlines()] == ["PATCH", "DELETE"]


def test_6311_a_noted_lines_method_is_the_one_named_when_the_option_and_its_value_are_one_word(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))

    github.bounded(["gh", "api", "rate_limit", "--method=DELETE"], capture_output=True, text=True)
    github.bounded(["gh", "api", "-XPATCH", "rate_limit"], capture_output=True, text=True)

    assert [json.loads(line)["method"] for path in sorted((tmp_path / "gh-calls").glob("*"))
            for line in path.read_text().splitlines()] == ["DELETE", "PATCH"]


def test_6311_a_noted_lines_method_is_post_when_no_method_is_named_and_the_call_carries_a_field_or_input(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))
    carried = [["-f", "a=b"], ["-F", "c=1"], ["--field", "d=e"], ["--raw-field", "f=g"], ["--input", "body.json"],
               ["-fh=i"], ["-Fj=2"], ["--field=k=l"], ["--raw-field=m=n"], ["--input=body.json"]]

    for words in carried:
        github.bounded(["gh", "api", "rate_limit", *words], capture_output=True, text=True)

    assert [json.loads(line)["method"] for path in sorted((tmp_path / "gh-calls").glob("*"))
            for line in path.read_text().splitlines()] == ["POST"] * len(carried)


@pytest.mark.parametrize("endpoint, shape", [
    ("repos/acme/widget/issues/12/comments?per_page=100&page=2",
     "repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v}"),
    ("repos/{owner}/{repo}/actions/runs/1234567890/attempts/3",
     "repos/{owner}/{repo}/actions/runs/{n}/attempts/{n}"),
    ("repos/acme/widget/commits/9fceb02d0ae598e95dc970b74767f19372d61af8/check-runs?filter=latest",
     "repos/{owner}/{repo}/commits/{sha}/check-runs?filter={v}"),
    ("repos/{owner}/{repo}/git/commits/9fceb02", "repos/{owner}/{repo}/git/commits/{sha}"),
    ("search/issues?q=repo:acme/widget+is:open&sort=created", "search/issues?q={v}&sort={v}"),
], ids=["literal_repository_number_and_query", "placeholder_repository_and_long_numbers", "full_sha",
        "abbreviated_sha", "query_values_only"])
def test_6311_a_noted_lines_path_is_written_as_its_shape(github, fake_processes, tmp_path, endpoint, shape):
    fake_processes.answers({}, default=(0, "", ""))

    github.bounded(["gh", "api", endpoint], capture_output=True, text=True)

    assert [json.loads(line)["path"] for path in (tmp_path / "gh-calls").glob("*")
            for line in path.read_text().splitlines()] == [shape]


def test_6311_a_noted_gh_command_other_than_api_has_no_method_and_its_subcommand_words_as_path(github, fake_processes, tmp_path):
    fake_processes.answers({}, default=(0, "", ""))

    github.bounded(["gh", "run", "rerun", "4812", "--failed"], capture_output=True, text=True)
    github.bounded(["gh", "pr", "ready", "--undo", "12"], capture_output=True, text=True)

    assert [(json.loads(line)["method"], json.loads(line)["path"])
            for path in sorted((tmp_path / "gh-calls").glob("*"))
            for line in path.read_text().splitlines()] == [("", "run rerun"), ("", "pr ready")]


def test_6311_a_gh_process_killed_at_veri_gh_timeout_is_noted_with_exit_124(github, fake_processes, monkeypatch, tmp_path):
    fake_processes.answers({"gh api rate_limit": HANGS})
    monkeypatch.setenv("VERI_GH_TIMEOUT", "7")

    github.bounded(["gh", "api", "rate_limit"], capture_output=True, text=True)

    assert [(json.loads(line)["path"], json.loads(line)["exit"])
            for path in (tmp_path / "gh-calls").glob("*")
            for line in path.read_text().splitlines()] == [("rate_limit", 124)]
