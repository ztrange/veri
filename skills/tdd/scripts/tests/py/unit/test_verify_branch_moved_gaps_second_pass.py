"""The verify-branch stage called again: a second pass and a call on the same tip, for the moved-gaps issue."""
import importlib
import json
import re

import pytest
from veri import github_issues
from verify_branch_support import BASE


def test_6569_a_second_pass_on_a_new_tip_replaces_the_body_of_the_runs_open_moved_gaps_issue_and_files_no_other(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    own = json.dumps([{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
                       "labels": [{"name": "legacy"}],
                       "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
                               "MOVED_GAP: lib/brakes.py | clamp | a worn pad is reported\n"}])
    created, replaced = [], []

    def edit(number, body_file):
        with open(body_file) as handle:
            body = handle.read()
        replaced.append((str(number), [part in body for part in (
            "lib/gears.py | mesh", "lib/springs.py | recoil", "lib/brakes.py | clamp")]))

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: own)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, *a: created.append(title) or "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, created, replaced) == (0, [], [("40", [True, True, False])])


@pytest.mark.parametrize("reason", [
    "VERDICT: PASS\n",
    "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n",
], ids=["none-found", "all-held-by-another-issue"])
def test_6569_a_second_pass_with_no_gap_left_to_list_replaces_the_body_of_the_runs_open_issue_by_one_line(
        monkeypatch, run_cli, tmp_path, reason):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    listed = json.dumps([
        {"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
         "labels": [{"name": "legacy"}],
         "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"},
        {"number": 41, "title": "Replace the untested gear code", "url": "/issues/41",
         "labels": [{"name": "legacy"}],
         "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])
    created, replaced = [], []

    def edit(number, body_file):
        with open(body_file) as handle:
            body = handle.read()
        replaced.append((str(number), len([line for line in body.split("\n") if line.strip()]),
                         "an empty train raises" in body))

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: listed)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, *a: created.append(title) or "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", edit)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, created, replaced) == (0, [], [("40", 1, False)])


def test_6569_a_second_pass_with_no_moved_gap_line_removes_the_moved_gaps_file_an_earlier_pass_wrote(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    gaps.write_text("MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("every criterion is pinned\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    listed = json.dumps([
        {"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
         "labels": [{"name": "legacy"}],
         "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"}])
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: listed)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (code, gaps.exists()) == (0, False)


def test_6569_called_again_on_the_same_tip_after_github_gave_no_answer_the_stage_files_the_issue_without_the_reviewer(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    answering, filed, launched = [], [], []

    def create(title, *a):
        if not answering:
            raise github.NoAnswer("", "HTTP 502: Bad Gateway")
        filed.append(title)
        return "/issues/99"

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", create)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launched.append(a))
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    first = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    answering.append(True)
    again = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (first, again, len(launched), filed) == (2, 0, 1, ["Replace the untested code #12 moved"])


def test_6569_called_on_a_new_tip_after_github_gave_no_answer_the_stage_launches_the_reviewer_again(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    tip, launched = ["e" * 40], []

    def unanswered(*a):
        raise github.NoAnswer("", "HTTP 502: Bad Gateway")

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", unanswered)
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launched.append(tip[0]))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, tip[0] + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    tip[0] = "f" * 40
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert launched == ["e" * 40, "f" * 40]


def test_6569_called_again_on_the_same_tip_once_the_issue_is_filed_it_launches_no_reviewer_and_writes_nothing_to_github(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    writes, launched = [], []

    def write(name, answer=None):
        return lambda *a, **kw: writes.append(name) or answer

    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", write("label-ensure"))
    monkeypatch.setattr(github, "gh_issue_add_label", write("add-label"))
    monkeypatch.setattr(github, "gh_issue_create", write("create", "/issues/99"))
    monkeypatch.setattr(github, "gh_issue_edit", write("edit"))
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "replace_body", write("replace-body"))
    monkeypatch.setattr(github_queue, "queue_issue", write("queue"))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: launched.append(a))
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    first = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (first, len(launched), writes.count("create")) == (0, 1, 1)
    writes.clear()
    launched.clear()
    again = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    assert (again, launched, writes) == (0, [], [])


def test_6569_on_a_second_pass_the_moved_gaps_file_names_the_runs_open_issue_beside_each_gap_it_lists(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "issue-12-branch-verified").write_text(BASE + "\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    own = json.dumps([{"number": 40, "title": "Replace the untested code #12 moved", "url": "/issues/40",
                       "labels": [{"name": "legacy"}],
                       "body": "## Untested code\n\nMOVED_GAP: lib/gears.py | mesh | an empty train raises\n"}])
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: own)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github, "gh_issue_edit", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "f" * 40 + "\n", "")
                        if a[:2] == ("git", "rev-parse") else (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [[re.findall(r"#(\d+)", line) for line in lines if behaviour in line]
             for behaviour in ("an empty train raises", "a slack spring is refused")]
    assert (code, named) == (0, [[["40"]], [["40"]]])
