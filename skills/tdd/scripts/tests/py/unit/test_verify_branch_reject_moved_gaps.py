"""The verify-branch stage on a reject whose reason holds moved-gap or unchecked lines."""
import importlib

import pytest
from verify_branch_support import BASE, named, open_repairs


def test_6569_a_reject_whose_reason_holds_an_unpinned_line_and_a_moved_gap_line_appends_a_step_for_the_unpinned_line_alone(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    removal = "delete the extra code of what verify-branch rejected: UNPINNED: a spring recoils"
    assert (code, named(open_repairs(wt), removal, "an empty train raises")) == (1, [True, False])


def test_6569_a_reject_whose_reason_holds_a_plain_reason_and_moved_gap_lines_appends_one_diff_checked_step_without_them(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nthe usage string omits the flag\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    carried = [("⟦diff-checked⟧" in line, "the usage string omits the flag" in line,
                [gap for gap in ("MOVED_GAP", "an empty train raises", "a slack spring is refused") if gap in line])
               for line in repairs]
    assert (code, carried) == (1, [(True, True, [])])


def test_6655_a_reject_whose_reason_holds_a_plain_reason_and_unchecked_lines_appends_one_diff_checked_step_without_them(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNCHECKED: an empty train raises\nthe usage string omits the flag\n"
        "UNCHECKED: a slack spring is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    carried = [("⟦diff-checked⟧" in line, "the usage string omits the flag" in line,
                [left for left in ("UNCHECKED", "an empty train raises", "a slack spring is refused") if left in line])
               for line in repairs]
    assert (code, carried) == (1, [(True, True, [])])


def test_6655_a_reject_whose_reason_holds_unpinned_lines_and_unchecked_lines_appends_steps_naming_the_unpinned_behaviours_alone(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNCHECKED: an empty train raises\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\n"
        "UNCHECKED: a slack spring is refused\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    removal = ("delete the extra code of what verify-branch rejected: "
               "UNPINNED: a gear meshes; UNPINNED: a spring recoils")
    assert (code, named(open_repairs(wt), removal,
                        "UNCHECKED", "an empty train raises", "a slack spring is refused")) == (
        1, [True, False, False, False])


@pytest.mark.parametrize("gap_line", [
    "Moved_Gap: lib/gears.py | mesh | an empty train raises",
    "   MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "- MOVED_GAP: lib/gears.py | mesh | an empty train raises",
    "`MOVED_GAP: lib/gears.py | mesh | an empty train raises`",
])
def test_6569_a_reject_with_a_plain_reason_and_a_leniently_written_moved_gap_line_appends_a_step_without_it(
        monkeypatch, run_cli, tmp_path, gap_line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\n%s\nVERDICT: REJECT\n" % gap_line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    carried = [("the usage string omits the flag" in line, "an empty train raises" in line) for line in repairs]
    assert (code, carried) == (1, [(True, False)])


def test_6569_a_reject_with_moved_gap_lines_writes_no_moved_gaps_file_and_files_no_issue(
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
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    filed = []
    monkeypatch.setattr(github, "gh_issue_create", lambda *a: filed.append(a) or "/issues/99")
    monkeypatch.setattr(github_queue, "queue_issue", lambda *a: filed.append(a))
    monkeypatch.setattr(github, "run_gh", lambda *a, **kw: pytest.fail("gh %s" % (a,)))
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", lambda name, *a, **kw: (
        (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")))
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, list(tmp_path.rglob("issue-12-moved-gaps.md")), filed) == (1, [], [])
