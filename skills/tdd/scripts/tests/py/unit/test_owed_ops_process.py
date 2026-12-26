"""owed-ops.sh drain replaying an owed move against a real local origin, from a fresh clone."""
import importlib
import json

import pytest

from repo_builder import commit_all, git, new_repo


def _origin_holding_only_the_records_branch(root):
    """An origin whose one ref is `refs/heads/veri-runs/77`, as a cloud session pushes it; returns (origin, sha)."""
    origin, seed = new_repo(root / "origin"), new_repo(root / "seed")
    sha = commit_all(seed, "records", **{".tdd__issue-77-branch-base": "0" * 40 + "\n"})
    git(seed, "push", "-q", str(origin), "%s:refs/heads/veri-runs/77" % sha)
    return origin, sha


def _posted_answers(writes):
    return [{"body": body, "user": {"login": "github-actions[bot]"}, "author_association": "NONE"}
            for kind, *_, body in writes if kind == "comment"]


def _allow_file_protocol(monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "protocol.file.allow")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "always")


@pytest.mark.process("owed-ops.sh drain's move: real git fetch and push against a local origin")
def test_5494_the_drain_moves_origins_records_branch_to_the_run_ref_and_deletes_the_branch_from_a_fresh_clone(
        tmp_path, run_cli, monkeypatch):
    _allow_file_protocol(monkeypatch)
    origin, sha = _origin_holding_only_the_records_branch(tmp_path)
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    module = importlib.import_module("veri.owed_ops")
    github, writes = module.github, []
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps([{"number": 77, "state": "OPEN"}]))
    monkeypatch.setattr(github, "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: [
        {"body": "veri-owed: %s\n" % operation, "user": {"login": "owner"}, "author_association": "OWNER"}
    ] + _posted_answers(writes))
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: writes.append(("unlabel", number, label)))

    code, out, err = run_cli(module, ["drain"], cwd=str(clone))

    assert (code, git(origin, "for-each-ref", "--format=%(refname) %(objectname)"), writes) == (
        0, "refs/veri/runs/77 %s" % sha,
        [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")]), err


@pytest.mark.process("run_records.move: real git fetch and push against a bare origin already holding another run ref")
def test_5567_move_replaces_an_older_run_ref_on_origin_with_the_branch_commit_and_deletes_the_branch(
        tmp_path, monkeypatch):
    _allow_file_protocol(monkeypatch)
    origin, sha = _origin_holding_only_the_records_branch(tmp_path)
    older = commit_all(new_repo(tmp_path / "older"), "older records", **{".tdd__issue-77-branch-base": "1" * 40 + "\n"})
    git(tmp_path / "older", "push", "-q", str(origin), "%s:refs/veri/runs/77" % older)
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    run_records = importlib.import_module("veri.run_records")

    result = run_records.move("77", str(clone))

    assert (result, git(origin, "for-each-ref", "--format=%(refname) %(objectname)")) == (
        None, "refs/veri/runs/77 %s" % sha)


@pytest.mark.process("owed-ops.sh drain's move: real git fetch and push against a local origin, issue closed")
def test_5567_the_drain_deletes_the_branch_of_a_closed_issue_whose_run_ref_is_gone_and_answers_done_pushing_no_run_ref(
        tmp_path, run_cli, monkeypatch):
    _allow_file_protocol(monkeypatch)
    origin, sha = _origin_holding_only_the_records_branch(tmp_path)
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    module = importlib.import_module("veri.owed_ops")
    github, writes = module.github, []
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps([{"number": 77, "state": "CLOSED"}]))
    monkeypatch.setattr(github, "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: [
        {"body": "veri-owed: %s\n" % operation, "user": {"login": "owner"}, "author_association": "OWNER"}
    ] + _posted_answers(writes))
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: writes.append(("unlabel", number, label)))

    code, out, err = run_cli(module, ["drain"], cwd=str(clone))

    assert (code, git(origin, "for-each-ref", "--format=%(refname) %(objectname)"), writes) == (
        0, "",
        [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")]), err


@pytest.mark.process("owed-ops.sh drain's move: real git fetch and push against a local origin, issue closed, run ref held")
def test_5567_the_drain_of_a_closed_issue_whose_origin_holds_the_run_ref_pushes_the_branch_commit_onto_it_and_answers_done(
        tmp_path, run_cli, monkeypatch):
    _allow_file_protocol(monkeypatch)
    origin, sha = _origin_holding_only_the_records_branch(tmp_path)
    older = commit_all(new_repo(tmp_path / "older"), "older records", **{".tdd__issue-77-branch-base": "1" * 40 + "\n"})
    git(tmp_path / "older", "push", "-q", str(origin), "%s:refs/veri/runs/77" % older)
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    module = importlib.import_module("veri.owed_ops")
    github, writes = module.github, []
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps([{"number": 77, "state": "CLOSED"}]))
    monkeypatch.setattr(github, "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(importlib.import_module("veri.author_trust"), "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: [
        {"body": "veri-owed: %s\n" % operation, "user": {"login": "owner"}, "author_association": "OWNER"}
    ] + _posted_answers(writes))
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: writes.append(("unlabel", number, label)))

    code, out, err = run_cli(module, ["drain"], cwd=str(clone))

    assert (code, git(origin, "for-each-ref", "--format=%(refname) %(objectname)"), writes) == (
        0, "refs/veri/runs/77 %s" % sha,
        [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")]), err
