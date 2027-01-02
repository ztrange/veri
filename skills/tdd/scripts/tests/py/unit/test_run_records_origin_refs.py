"""Unit cases for `veri.run_records`: reading the records from origin's two refs, and deleting the branch."""
import importlib

import pytest


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def test_a_read_with_no_veri_ref_on_origin_returns_the_file_of_origins_veri_runs_branch(
        tmp_path, fake_processes, run_records):
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git fetch": lambda line, **kw: (0, "", "") if "veri-runs/7" in line else (128, "", "fatal: couldn't find remote ref\n"),
        "git show": (0, "abc123\n", ""),
    })

    assert run_records.read("7", "issue-7-skill-commit", str(tmp_path)) == "abc123\n"


def test_a_branch_delete_given_a_runner_is_the_one_push_delete_call_on_the_runner_issue_5600(run_records):
    from types import SimpleNamespace
    calls = []

    def runner(worktree, *args):
        calls.append((worktree, args))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    assert run_records.delete_branch("7", "/wt", runner) is None
    assert calls == [("/wt", ("push", "origin", "--delete", "refs/heads/veri-runs/7"))]


def test_a_closed_issues_move_with_no_run_record_on_origin_only_deletes_the_branch_issue_5591(
        fake_processes, run_records):
    fake = fake_processes.answers({
        "git ls-remote": (2, "", ""),
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push": (0, "", ""),
    })

    assert run_records.move_closed("7", "/wt") is None
    lines = [c if isinstance(c, str) else " ".join(map(str, c)) for c in fake.calls]
    assert [x for x in lines if " fetch" in x or "refs/veri/runs/7:refs/veri/runs/7" in x] == []
    assert any("push origin --delete refs/heads/veri-runs/7" in x for x in lines)


def test_a_read_with_both_the_veri_ref_and_the_veri_runs_branch_on_origin_returns_the_file_of_the_later_records_commit_issue_5601(
        tmp_path, fake_processes, run_records):
    holds = {"refs/veri/runs/7": ("1000", "aaa\n"), "refs/heads/veri-runs/7": ("1060", "bbb\n")}
    landed = {}

    def git_call(line, **kw):
        if line.startswith("git remote get-url"):
            return (0, "https://example.invalid/r.git\n", "")
        words = line.split()
        if line.startswith("git fetch"):
            spec = [w for w in words if ":" in w and "refs/" in w][-1].lstrip("+")
            source, _, dest = spec.partition(":")
            if source not in holds:
                return (128, "", "fatal: couldn't find remote ref\n")
            landed[dest] = source
            return (0, "", "")
        shown = [w for w in words if ":.tdd/issue-7-branch-base" in w]
        if shown:
            return (0, holds[landed[shown[0].split(":.tdd/")[0]]][1], "") if shown[0].split(":.tdd/")[0] in landed else (128, "", "")
        named = [dest for dest in landed if dest in words]
        return (0, holds[landed[named[0]]][0] + "\n", "") if named else (128, "", "")

    fake_processes.answers({}, default=git_call)

    assert run_records.read("7", "issue-7-branch-base", str(tmp_path)) == "bbb\n"


def test_a_read_with_both_the_veri_ref_and_the_veri_runs_branch_on_origin_returns_the_file_of_the_veri_ref_when_its_commit_is_later_issue_5601(
        tmp_path, fake_processes, run_records):
    holds = {"refs/veri/runs/7": ("1060", "aaa\n"), "refs/heads/veri-runs/7": ("1000", "bbb\n")}
    landed = {}

    def git_call(line, **kw):
        if line.startswith("git remote get-url"):
            return (0, "https://example.invalid/r.git\n", "")
        words = line.split()
        if line.startswith("git fetch"):
            spec = [w for w in words if ":" in w and "refs/" in w][-1].lstrip("+")
            source, _, dest = spec.partition(":")
            if source not in holds:
                return (128, "", "fatal: couldn't find remote ref\n")
            landed[dest] = source
            return (0, "", "")
        shown = [w for w in words if ":.tdd/issue-7-branch-base" in w]
        if shown:
            return (0, holds[landed[shown[0].split(":.tdd/")[0]]][1], "") if shown[0].split(":.tdd/")[0] in landed else (128, "", "")
        named = [dest for dest in landed if dest in words]
        return (0, holds[landed[named[0]]][0] + "\n", "") if named else (128, "", "")

    fake_processes.answers({}, default=git_call)

    assert run_records.read("7", "issue-7-branch-base", str(tmp_path)) == "aaa\n"
