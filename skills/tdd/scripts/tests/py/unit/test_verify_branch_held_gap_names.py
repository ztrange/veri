"""The verify-branch stage on a pass: a gap another open legacy issue names only as part of a longer name stays."""
import importlib
import json

import pytest
from veri import github_issues
from verify_branch_support import BASE


@pytest.mark.parametrize("other_body", [
    "Replace `run_pr` in `lib/gears.py` by a component built with TDD.\n",
    "Replace `run` in `lib/gears.pyi` by a component built with TDD.\n",
], ids=["symbol", "file"])
def test_6569_a_gap_whose_symbol_or_file_is_only_part_of_a_longer_name_in_another_open_legacy_issue_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path, other_body):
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": other_body}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["lib/gears.py | run" in body for body in bodies] == [True]


@pytest.mark.parametrize("other_body", [
    "Replace `run` in `vendor/lib/gears.py` by a component built with TDD.\n",
    "Replace `run-pr` in `lib/gears.py` by a component built with TDD.\n",
], ids=["file", "symbol"])
def test_6569_a_gap_whose_symbol_or_file_another_open_legacy_issue_names_only_inside_a_name_continued_by_punctuation_stays_in_the_filed_issues_body(
        monkeypatch, run_cli, tmp_path, other_body):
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": other_body}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert ["lib/gears.py | run" in body for body in bodies] == [True]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_after_a_hyphen_stays_in_the_filed_issues_body(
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `dry-run` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `old-lib/springs.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_after_a_dot_stays_in_the_filed_issues_body(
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `obj.run` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `old.lib/springs.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_as_the_tail_of_a_longer_word_stays_in_the_filed_issues_body(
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `overrun` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `zlib/springs.py` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_followed_by_a_slash_and_more_name_stays_in_the_filed_issues_body(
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `run/all` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `lib/springs.py/old` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_only_followed_by_a_dot_and_more_name_stays_in_the_filed_issues_body(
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
        "MOVED_GAP: lib/gears.py | run | an empty train raises\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `run.all` in `lib/gears.py` by a component built with TDD.\n"
                                  "Replace `recoil` in `lib/springs.py.orig` by a component built with TDD.\n"}])
    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[True, True]]
