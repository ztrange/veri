"""The verify-branch stage on a pass: a gap another open legacy issue names is left out of the filed issue."""
import importlib
import json
import re

import pytest
from veri import github_issues
from verify_branch_support import BASE


def test_6569_a_gap_whose_file_and_symbol_another_open_legacy_issue_names_is_left_out_of_the_filed_issues_body(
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
    naming_mesh = "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"
    naming_recoil = "Replace `recoil` in `lib/springs.py` by a component built with TDD.\n"
    issues = [{"number": 40, "title": "Replace the untested gear code", "state": "OPEN",
               "labels": [{"name": "legacy"}], "body": naming_mesh},
              {"number": 41, "title": "Replaced the untested spring code", "state": "CLOSED",
               "labels": [{"name": "legacy"}], "body": naming_recoil},
              {"number": 42, "title": "A slack spring", "state": "OPEN", "labels": [], "body": naming_recoil}]

    def listing(*args, **kw):
        asked = dict(zip(args[::2], args[1::2], strict=True))
        by_label = asked.get("--label") == "legacy" or "label:legacy" in asked.get("--search", "")
        return json.dumps([issue for issue in issues
                           if (asked.get("--state") != "open" or issue["state"] == "OPEN")
                           and (not by_label or {"name": "legacy"} in issue["labels"])])

    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", listing)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | mesh", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[False, True]]


def test_6569_a_gap_named_by_an_open_legacy_issue_past_the_default_page_of_the_listing_is_left_out_of_the_filed_issues_body(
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
    issues = [{"number": number, "title": "Replace other code %d" % number, "body": "Replace `other`.\n"}
              for number in range(40, 70)]
    issues.append({"number": 70, "title": "Replace the untested gear code",
                   "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"})

    def listing(*args, **kw):
        asked = dict(zip(args[::2], args[1::2], strict=True))
        return json.dumps(issues[:int(asked.get("--limit", "30"))])

    bodies = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", listing)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: bodies.append(body) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    listed = [[part in body for part in ("lib/gears.py | mesh", "lib/springs.py | recoil")] for body in bodies]
    assert listed == [[False, True]]


def test_6569_a_gap_whose_file_or_symbol_another_open_legacy_issue_holds_followed_by_a_dot_or_a_hyphen_and_no_further_name_is_left_out_of_the_filed_issues_body(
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
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\n"
        "MOVED_GAP: lib/cams.py | lift | a flat cam is refused\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "The gear train needs run- and wind-up work, all of it in lib/gears.py.\n"
                                  "The spring code is in lib/springs.py- the function to replace is recoil.\n"}])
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
    listed = [[part in body for part in ("lib/gears.py | run", "lib/springs.py | recoil", "lib/cams.py | lift")]
              for body in bodies]
    assert listed == [[False, False, True]]


def test_6569_a_dot_in_a_gaps_file_matches_only_a_dot_in_another_open_legacy_issues_body_so_the_gap_stays_in_the_filed_issue(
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
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears_py` by a component built with TDD.\n"}])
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
    assert ["lib/gears.py | mesh" in body for body in bodies] == [True]


def test_6569_a_moved_gap_line_without_its_three_parts_is_listed_whole_in_the_filed_issue_though_another_open_legacy_issue_names_its_parts(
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
    (wt / ".tdd" / "verify-branch.reason").write_text("MOVED_GAP: lib/gears.py | mesh\nVERDICT: PASS\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"}])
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
    assert ["MOVED_GAP: lib/gears.py | mesh" in body.split("\n") for body in bodies] == [True]


def test_6569_when_other_open_legacy_issues_name_every_gap_no_issue_is_filed_and_the_stage_exits_0(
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
                          "body": "Replace `mesh` in `lib/gears.py` by a component built with TDD.\n"},
                         {"number": 41, "title": "Replace the untested spring code", "labels": [{"name": "legacy"}],
                          "body": "Replace `recoil` in `lib/springs.py` by a component built with TDD.\n"}])
    filed = []
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: others)
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda title, body, *given: filed.append(title) or "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    lines = (wt / ".tdd" / "issue-12-moved-gaps.md").read_text().splitlines()
    named = [[re.findall(r"\d+", line) for line in lines if behaviour in line]
             for behaviour in ("an empty train raises", "a slack spring is refused")]
    assert (code, filed, named) == (0, [], [[["40"]], [["41"]]])


def test_6569_an_open_legacy_issue_with_a_null_body_names_no_gap_and_the_pass_files_the_issue_with_its_gaps(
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
    others = json.dumps([{"number": 40, "title": "Replace the untested gear code", "labels": [{"name": "legacy"}],
                          "body": None}])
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
    code = run_cli(verify_branch, ["12"], cwd=str(tmp_path))[0]
    listed = ["MOVED_GAP: lib/gears.py | mesh | an empty train raises" in body.split("\n") for body in bodies]
    assert (code, listed) == (0, [True])


def test_6593_a_gap_named_by_no_open_legacy_issue_but_the_runs_own_is_listed_in_the_filed_issue_not_held_by_it(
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
    others = json.dumps([{"number": 12, "title": "Move the gear code", "labels": [{"name": "legacy"}],
                          "body": "Replace mesh in lib/gears.py by a component built with TDD.\n"}])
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
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gap = "MOVED_GAP: lib/gears.py | mesh | an empty train raises"
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    assert (code, [gap in body for body in bodies], written) == (0, [True], gap + " | #99\n")


@pytest.mark.parametrize("gap, other_body", [
    ("MOVED_GAP: a.py | | module-level code", "Replace the untested code in a.py by a component built with TDD.\n"),
    ("MOVED_GAP:  | mesh | an empty train raises", "Replace mesh by a component built with TDD.\n"),
], ids=["empty symbol", "empty file"])
def test_6593_a_gap_with_an_empty_file_or_symbol_is_not_held_by_a_legacy_issue_naming_its_other_part_and_is_listed_whole(
        monkeypatch, run_cli, tmp_path, gap, other_body):
    fused = importlib.import_module("veri.fused")
    github = importlib.import_module("github")
    github_queue = importlib.import_module("github_queue")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(gap + "\nVERDICT: PASS\n")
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
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    assert (code, [gap in body.split("\n") for body in bodies], written) == (0, [True], gap + " | #99\n")
