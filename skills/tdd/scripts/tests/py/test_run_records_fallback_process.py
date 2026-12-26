"""Cases for where `run_records.after_push` leaves a run record, against a real bare origin."""
import importlib
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo
from stub_script import write_stub


@pytest.mark.process("git push of a run record to a bare repository")
def test_6135_with_claude_code_remote_unset_an_origin_accepting_the_veri_ref_gets_no_veri_runs_branch_and_no_owed_move(
        tmp_path, monkeypatch):
    run_records = importlib.import_module("veri.run_records")
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: [])
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    origin = tmp_path / "origin.git"
    repo = tmp_path / "run"
    new_repo(repo)
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(origin)], cwd=tmp_path, check=True)
    commit_all(repo, "initial", allow_empty=True)
    git(repo, "checkout", "-q", "-b", "tdd/7-x")
    git(repo, "remote", "add", "origin", str(origin))
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(repo)

    run_records.after_push()

    assert git(origin, "for-each-ref", "--format=%(refname)") == "refs/veri/runs/7"
    assert git(origin, "show", "refs/veri/runs/7:.tdd/events.jsonl") == '{"issue": "7", "event": "start"}'
    assert writes_made == []


@pytest.mark.process("git push of a run record to a bare repository")
def test_6135_with_claude_code_remote_unset_an_origin_refusing_the_veri_ref_gets_the_same_commit_on_the_veri_runs_branch(
        tmp_path, monkeypatch):
    run_records = importlib.import_module("veri.run_records")
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    origin = tmp_path / "origin.git"
    repo = tmp_path / "run"
    new_repo(repo)
    git(tmp_path, "clone", "-q", "--bare", str(repo), str(origin))
    refused = tmp_path / "refused"
    hook = origin / "hooks" / "update"
    hook.parent.mkdir(exist_ok=True)
    write_stub(hook, 'case "$1" in refs/veri/*) echo "$3" > "%s"; exit 1 ;; esac\n' % refused)
    commit_all(repo, "initial", allow_empty=True)
    git(repo, "checkout", "-q", "-b", "tdd/7-x")
    git(repo, "remote", "add", "origin", str(origin))
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')

    run_records.push(str(repo), 7)

    assert git(origin, "for-each-ref", "--format=%(refname) %(objectname)") == (
        "refs/heads/veri-runs/7 " + refused.read_text().strip())
