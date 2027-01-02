"""In-process cases for veri/refactor_candidates.py: a write a secondary rate limit refused, and its queue."""
import importlib
import subprocess
import sys

import pytest
from refactor_candidates_support import OWED
from veri import github_issues


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


@pytest.mark.parametrize("refusal", ["HTTP 403: Resource not accessible", "API rate limit exceeded"],
                         ids=["not-accessible", "primary-rate-limit"])
@pytest.mark.parametrize("found, write", [
    ([], "gh api repos/{owner}/{repo}/issues -f "),
    ([{"number": 13, "title": "Refactor candidates left by #42"}],
     "gh api -X PATCH repos/{owner}/{repo}/issues/13 "),
], ids=["create", "edit"])
def test_6345_a_create_or_edit_refused_for_another_reason_than_a_secondary_rate_limit_exits_2_queueing_nothing(
        found, write, refusal, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setenv("VERI_GH_REFUSAL_RETRIES", "0")
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(found))
    said = "gh: %s\n" % refusal

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({write: refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert not (tmp_path / ".tdd" / "github-queue").exists()
    assert said in err


@pytest.mark.parametrize("found, write", [
    ([], "gh api repos/{owner}/{repo}/issues -f "),
    ([{"number": 13, "title": "Refactor candidates left by #42"}],
     "gh api -X PATCH repos/{owner}/{repo}/issues/13 "),
], ids=["create", "edit"])
def test_6345_a_create_or_edit_refused_by_a_secondary_rate_limit_queues_the_issue_and_exits_3(
        found, write, tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(found))
    said = "gh: You have exceeded a secondary rate limit and have been temporarily blocked (HTTP 403)\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({write: refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | rename helper in %s/lib/util.py\n" % tmp_path)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (3, ""), err
    [entry] = [json.loads(line) for line in (tmp_path / ".tdd" / "github-queue").read_text().splitlines()]
    assert (entry["type"], entry["title"]) == ("issue", "Refactor candidates left by #42")
    assert "rename helper in " in entry["body"] and "lib/util.py" in entry["body"]
    assert str(tmp_path) not in entry["body"]
    assert sorted(entry["labels"]) == ["refactor", "refactor-owed"]
    assert "queued" in err


def test_6345_an_issue_whose_label_add_a_secondary_rate_limit_refused_carries_both_labels_after_the_replay(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    import re
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    said = "gh: You have exceeded a secondary rate limit and have been temporarily blocked (HTTP 403)\n"
    issues, blocked = [], [True]
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(
        [{key: issue[key] for key in ("number", "title", "url", "body")} for issue in issues]))

    def gh(line, **kwargs):
        if blocked[0] and "/issues/77/labels" in line:
            if kwargs.get("stderr") == subprocess.PIPE:
                return 1, "", said
            sys.stderr.write(said)
            return 1, "", ""
        if line.startswith("gh api repos/{owner}/{repo}/issues -f "):
            issues.append({"number": 77, "title": "Refactor candidates left by #42", "url": "https://x/issues/77",
                           "body": "", "labels": set(re.findall(r"labels\[\]=(\S+)", line))})
            return 0, "https://x/issues/77\n", ""
        if "repos/{owner}/{repo}/issues/77" in line:
            issues[0]["labels"].update(re.findall(r"labels\[\]=(\S+)", line))
        return 0, "{}", ""

    fake_processes.answers({"gh": gh})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    owed.write_text(OWED)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (3, ""), err
    blocked[0] = False
    code, out, err = run_cli(importlib.import_module("veri.github_queue"), ["replay"], cwd=tmp_path)
    assert code == 0, err
    assert [sorted(issue["labels"]) for issue in issues] == [["refactor", "refactor-owed"]]


def test_6345_a_second_refusal_on_a_resume_leaves_one_queued_entry_of_the_title_with_the_newer_body(
        tmp_path, monkeypatch, github, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    github_queue = importlib.import_module("veri.github_queue")
    monkeypatch.setattr(github_queue, "incident", lambda: False)
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: "[]")
    said = "gh: You have exceeded a secondary rate limit and have been temporarily blocked (HTTP 403)\n"

    def refused(line, **kwargs):
        if kwargs.get("stderr") == subprocess.PIPE:
            return 1, "", said
        sys.stderr.write(said)
        return 1, "", ""

    fake_processes.answers({"gh api repos/{owner}/{repo}/issues -f ": refused})
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    owed = tmp_path / "owed.md"
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    queue = tmp_path / ".tdd" / "github-queue"

    def queued():
        return [json.loads(line) for line in queue.read_text().splitlines()]

    github_queue.queue_comment(str(tmp_path), github_queue.QueuedComment(42, "note", "before"))
    owed.write_text("- out-of-bounds | rename helper in lib/util.py\n")
    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)
    assert (code, out) == (3, ""), err
    github_queue.queue_issue(str(tmp_path), "Refactor candidates left by #420", "another run's\n", ["refactor"])
    github_queue.queue_tick(str(tmp_path), 42, 1)
    others = [entry for entry in queued() if entry.get("title") != "Refactor candidates left by #42"]
    owed.write_text("- out-of-bounds | split parse() in src/parse.py\n")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out) == (3, ""), err
    assert [entry["body"] for entry in queued() if entry.get("title") == "Refactor candidates left by #42"] == [
        "## src\n- out-of-bounds | split parse() in src/parse.py\n"]
    assert [entry for entry in queued() if entry.get("title") != "Refactor candidates left by #42"] == others


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_later_runs_direct_write_of_the_candidates_issue_drops_the_rate_limit_queued_entry_so_a_replay_keeps_its_body(
        tmp_path, monkeypatch, github, run_cli, already_open):
    import json
    github_queue = importlib.import_module("veri.github_queue")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    (tmp_path / ".git").mkdir()
    issues = [{"number": 77, "title": "Refactor candidates left by #42", "url": "/issues/77",
               "body": "## old\n"}] if already_open else []
    limited = [True]

    def refuse_while_limited():
        if limited[0]:
            raise github.NoAnswer("", "gh: You have exceeded a secondary rate limit (HTTP 403)")

    def create(title, body, *labels):
        refuse_while_limited()
        issues.append({"number": 77, "title": title, "url": "/issues/77", "body": body})
        return "/issues/77"

    def edit(number, body_file):
        refuse_while_limited()
        with open(body_file) as handle:
            issues[0]["body"] = handle.read()

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: json.dumps(issues))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    owed = tmp_path / "owed.md"

    def run(row):
        owed.write_text("- out-of-bounds | %s\n" % row)
        return run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)[0]

    first = run("rename helper in lib/util.py")
    limited[0] = False
    second = run("split parse() in src/parse.py")
    github_queue.replay(str(tmp_path))
    assert (first, second, [("lib/util.py" in issue["body"], "src/parse.py" in issue["body"])
                            for issue in issues]) == (3, 0, [(False, True)])


@pytest.mark.parametrize("already_open", [False, True], ids=["create", "body_update"])
def test_6594_a_direct_write_refused_for_another_reason_than_a_secondary_rate_limit_keeps_the_queued_entry(
        tmp_path, monkeypatch, github, run_cli, already_open):
    import json
    github_queue = importlib.import_module("veri.github_queue")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    (tmp_path / ".git").mkdir()
    title = "Refactor candidates left by #42"
    found = [{"number": 77, "title": title, "url": "/issues/77", "body": "## old\n"}] if already_open else []

    def refused(*args, **kwargs):
        raise github.NoAnswer("", "gh: Validation Failed (HTTP 422)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: json.dumps(found))
    monkeypatch.setattr(github, "gh_issue_create", refused)
    monkeypatch.setattr(github, "gh_issue_edit", refused)
    github_queue.queue_issue(str(tmp_path), title, "## queued\n", ["refactor", "refactor-owed"])
    queue = tmp_path / ".tdd" / "github-queue"
    before = queue.read_text()
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | split parse() in src/parse.py\n")

    code, out, err = run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    assert (code, out, queue.read_text() if queue.exists() else None) == (2, "", before), err


def test_6594_a_direct_create_github_accepts_drops_the_queued_entry_even_when_a_following_label_post_fails(
        tmp_path, monkeypatch, github, run_cli):
    import json
    github_queue = importlib.import_module("veri.github_queue")
    refactor_candidates = importlib.import_module("veri.refactor_candidates")
    (tmp_path / ".git").mkdir()
    title = "Refactor candidates left by #42"
    created = []

    def create(title, body, *labels):
        created.append(body)
        return "/issues/77"

    def refused(number, label):
        raise github.NoAnswer("", "gh: Validation Failed (HTTP 422)")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github, "gh_issue_add_label", refused)
    github_queue.queue_issue(str(tmp_path), title, "## queued\n", ["refactor", "refactor-owed"])
    queue = tmp_path / ".tdd" / "github-queue"
    owed = tmp_path / "owed.md"
    owed.write_text("- out-of-bounds | split parse() in src/parse.py\n")

    run_cli(refactor_candidates, ["42", str(owed)], cwd=tmp_path)

    queued = [json.loads(line)["body"] for line in queue.read_text().splitlines()] if queue.exists() else []
    assert (created, queued) == (["## src\n- out-of-bounds | split parse() in src/parse.py\n"], [])
