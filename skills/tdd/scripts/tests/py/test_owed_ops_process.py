"""owed-ops.sh drain replaying an owed move against a real local bare origin, from a fresh clone."""
import importlib
import json
import os
import subprocess

import pytest

ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@e"}


def _git(cwd, *args):
    done = subprocess.run(["git", "-c", "protocol.file.allow=always", *args], cwd=cwd, env={**os.environ, **ENV},
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


def _origin_holding_only_the_records_branch(root):
    """A bare origin whose one ref is `refs/heads/veri-runs/77`, as a cloud session pushes it; returns (bare, sha)."""
    bare, seed = root / "origin.git", root / "seed"
    _git(root, "init", "-q", "--bare", "-b", "main", str(bare))
    _git(root, "init", "-q", "-b", "main", str(seed))
    (seed / ".tdd").mkdir()
    (seed / ".tdd" / "issue-77-branch-base").write_text("0" * 40 + "\n")
    _git(seed, "add", ".tdd")
    _git(seed, "commit", "-qm", "records")
    sha = _git(seed, "rev-parse", "HEAD")
    _git(seed, "push", "-q", str(bare), "%s:refs/heads/veri-runs/77" % sha)
    return bare, sha


@pytest.mark.process("owed-ops.sh drain's move: real git fetch and push against a local bare origin")
def test_5494_the_drain_moves_origins_records_branch_to_the_run_ref_and_deletes_the_branch_from_a_fresh_clone(
        tmp_path, run_cli, monkeypatch):
    bare, sha = _origin_holding_only_the_records_branch(tmp_path)
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", str(bare), str(clone))
    module = importlib.import_module("veri.owed_ops")
    github, writes = module.github, []
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    monkeypatch.setattr(github, "gh_issue_list", lambda *args: json.dumps([{"number": 77, "state": "CLOSED"}]))
    monkeypatch.setattr(github, "authenticated_login", lambda: "veri-bot")
    monkeypatch.setattr(github, "issue_comments", lambda number: [
        {"body": "veri-owed: %s\n" % operation, "user": {"login": "owner"}, "author_association": "OWNER"}])
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: writes.append(("unlabel", number, label)))
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "protocol.file.allow")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "always")

    code, out, err = run_cli(module, ["drain"], cwd=str(clone))

    assert (code, _git(bare, "for-each-ref", "--format=%(refname) %(objectname)"), writes) == (
        0, "refs/veri/runs/77 %s" % sha,
        [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")]), err
