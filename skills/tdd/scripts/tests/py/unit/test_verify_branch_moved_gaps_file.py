"""The verify-branch stage on a pass: the moved-gaps file it writes."""
import importlib
import json
import re

import pytest
from veri import github_issues
from verify_branch_support import BASE


def test_6569_a_pass_with_no_moved_gap_line_writes_no_moved_gaps_file_and_makes_no_github_call(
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
    (wt / ".tdd" / "verify-branch.reason").write_text("every criterion is pinned\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    github_calls = []
    monkeypatch.setattr(github, "bounded", lambda *a, **kw: github_calls.append(a))
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: github_calls.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: github_calls.append(a))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), github_calls) == (0, [], [])


def test_6569_a_pass_with_moved_gap_lines_writes_each_gaps_file_symbol_and_behaviour_to_the_moved_gaps_file_and_exits_0(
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
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    held = [[part in written for part in gap] for gap in (
        ("lib/gears.py", "mesh", "an empty train raises"),
        ("lib/springs.py", "recoil", "a slack spring is refused"))]
    assert (code, held) == (0, [[True, True, True], [True, True, True]])


@pytest.mark.parametrize("gap_line", [
    "Moved_Gap: lib/gears.py | mesh | an empty train raises",
    "   MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "`MOVED_GAP: lib/gears.py | mesh | an empty train raises`",
], ids=["other-case", "leading-space", "list-bullet", "opening-backtick"])
def test_6569_a_pass_with_a_leniently_written_moved_gap_line_writes_that_gap_to_the_moved_gaps_file(
        monkeypatch, run_cli, tmp_path, gap_line):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("%s\nVERDICT: PASS\n" % gap_line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    held = [part in written for part in ("lib/gears.py", "mesh", "an empty train raises")]
    assert (code, held) == (0, [True, True, True])


def test_6569_the_moved_gaps_file_records_beside_each_gap_the_filed_issues_number_or_that_of_the_legacy_issue_holding_it(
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
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "https://github.com/o/r/issues/99\n")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [[re.findall(r"\d+", line) for line in lines if behaviour in line]
             for behaviour in ("an empty train raises", "a slack spring is refused")]
    assert (code, named) == (0, [[["40"]], [["99"]]])


def test_6569_the_moved_gaps_file_names_the_filed_issue_by_the_number_that_ends_the_created_url(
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
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create",
                        lambda *a: "https://github.com/acme9/gears2/issues/57\n")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: None)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    written = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text()
    assert (code, re.findall(r"#(\d+)", written)) == (0, ["57"])


@pytest.mark.parametrize("gap_line", [
    "MOVED_GAP: none",
    "Moved_Gap: None.",
    "- MOVED_GAP: NONE",
    "- MOVED_GAP: none.",
], ids=["plain", "other-case-full-stop", "bulleted", "bulleted-full-stop"])
def test_6593_a_pass_whose_only_moved_gap_line_is_none_writes_no_moved_gaps_file_and_files_no_issue(
        monkeypatch, run_cli, tmp_path, gap_line):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(gap_line + "\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    filed = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: filed.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: filed.append(a))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), len(filed)) == (0, [], 0)


def test_6593_a_pass_whose_none_moved_gap_lines_have_trailing_whitespace_writes_no_gaps_file_and_files_no_issue(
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
    (wt / ".tdd" / "verify-branch.reason").write_text("MOVED_GAP: none \t\nMOVED_GAP: none.  \nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    filed = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: filed.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: filed.append(a))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), len(filed)) == (0, [], 0)
