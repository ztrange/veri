"""The verify-branch stage on a reject: how an unpinned line's writing is read into its repair step."""
import importlib

import pytest
from veri import github_issues
from verify_branch_support import BASE, named, open_repairs


@pytest.mark.parametrize("line", ["   UNPINNED: a gear meshes", "- `UNPINNED: a gear meshes`"])
def test_4707_an_unpinned_line_indented_or_written_as_a_backticked_bullet_is_still_named_by_a_branch_repair_step(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("criterion 3 has no case\n%s\nVERDICT: REJECT\n" % line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    removal = "delete the extra code of what verify-branch rejected: " + line.lstrip(" -")
    assert named(open_repairs(wt), removal) == [True]


def test_6172_an_unpinned_line_quoting_no_mark_is_appended_with_its_text_kept_character_for_character(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a gear  meshes\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "UNPINNED: a gear  meshes") == [True]


def test_6172_an_unpinned_line_quoting_the_three_ledger_marks_is_appended_with_them_neutralized(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a `⟦human-owed⟧` line with no `⟦criterion k⟧` before ` ⟂ ` is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = open_repairs(wt)
    assert [("[human-owed]" in line, "[criterion k]" in line, "⟂" in line,
             "⟦human-owed⟧" in line, "⟦criterion k⟧" in line)
            for line in repairs] == [(True, True, False, False, False)]


def test_6569_a_reject_whose_reason_holds_bytes_that_are_not_utf8_appends_its_step_with_replacement_characters(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_bytes(b"UNPINNED: a spring \xff recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, named(open_repairs(wt), "a spring \ufffd recoils")) == (1, [True])


@pytest.mark.parametrize("line", [
    "1. UNPINNED: a gear meshes", "2) UNPINNED: a gear meshes", "- UNPINNED: a gear meshes",
    "* UNPINNED: a gear meshes",
])
def test_6593_a_numbered_or_bulleted_unpinned_line_appends_the_repair_step_the_plain_line_appends(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(line + "\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "UNPINNED: a gear meshes", line) == [True, False]


def test_6593_a_line_with_a_multi_digit_list_number_is_read_as_the_plain_line_with_the_whole_number_stripped(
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
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *a, **kw: "[]")
    monkeypatch.setattr(github, "gh_label_ensure", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda *a: None)
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: "/issues/99")
    monkeypatch.setattr(github_queue, "open_titled", lambda *a: [])
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: pytest.fail("queued %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "10. UNPINNED: a gear meshes\n10) UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    steps = open_repairs(wt)
    monkeypatch.setattr(fused, "call", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "", ""))
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "10. MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "10) MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: PASS\n")
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    gaps = wt / ".tdd" / "issue-12-moved-gaps.md"
    written = gaps.read_text() if gaps.exists() else ""
    assert (named(steps, "UNPINNED: a gear meshes", "UNPINNED: a spring recoils", "10. ", "10) "), written) == (
        [True, True, False, False],
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #99\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused | #99\n")


@pytest.mark.parametrize("line", [
    "1. `UNPINNED: a gear meshes`", "- `UNPINNED: a gear meshes`",
], ids=["number", "bullet"])
def test_6593_a_numbered_or_bulleted_line_opening_with_a_backtick_loses_only_the_number_or_bullet(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(line + "\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert named(open_repairs(wt), "`UNPINNED: a gear meshes`", line) == [True, False]
