"""The verify-branch stage on a reject returning a repaired reason: the bail, its note and its exit."""
import importlib

import pytest
from verify_branch_support import BASE


def test_6607_a_reject_with_no_unpinned_line_whose_whole_reason_a_closed_diff_checked_repair_step_holds_bails_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the   usage ⟦added⟧ string\nomits the flag ⟂   here\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: the usage [added] string omits the flag here VERDICT: REJECT"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)


def test_6607_a_reject_with_no_unpinned_line_that_only_begins_with_a_repaired_reason_appends_its_step_and_does_not_bail(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\nand the exit table omits code 3\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: the usage string omits the flag"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    after = (wt / ".tdd" / "issue-12.md").read_text()
    appended = after.removeprefix(before).split("\n")[:-1]
    assert (code, "bail.sh" in calls, after.startswith(before), appended) == (1, False, True, [
        "- [ ] fix what verify-branch rejected: the usage string omits the flag and the exit table omits code 3"
        " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"])


def test_6607_the_note_file_of_a_returned_problems_bail_names_the_repaired_behaviour_and_not_the_new_one(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    reason = "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n"
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] a gear meshes ⟦criterion 1⟧\n"
        "- [x] fix what verify-branch rejected: a gear meshes ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    notes = []

    def call(name, *args, **kw):
        if name.endswith("bail.sh"):
            notes.append((wt / args[args.index("--note-file") + 1]).read_text())
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert len(notes) == 1
    beyond_the_reason = notes[0].replace(reason.strip(), "")
    assert (reason.strip() in notes[0], "a gear meshes" in beyond_the_reason,
            "a spring recoils" in beyond_the_reason) == (True, True, False)


def test_6607_the_note_of_a_bail_with_several_returned_behaviours_names_each_of_them(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    reason = "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n"
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] fix what verify-branch rejected: a gear meshes ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n"
        "- [x] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    notes = []

    def call(name, *args, **kw):
        if name.endswith("bail.sh"):
            notes.append((wt / args[args.index("--note-file") + 1]).read_text())
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert len(notes) == 1
    beyond_the_reason = notes[0].replace(reason.strip(), "")
    assert (reason.strip() in notes[0], "a gear meshes" in beyond_the_reason,
            "a spring recoils" in beyond_the_reason) == (True, True, True)


@pytest.mark.parametrize("rounds, repaired", [
    (4, ""),
    (1, "- [x] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n"),
], ids=["rounds_spent", "behaviour_returned"])
def test_6607_a_branch_rejected_bail_that_bail_sh_exits_2_on_ends_the_stage_with_exit_2(
        monkeypatch, run_cli, tmp_path, rounds, repaired):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n" + repaired)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    bails = []

    def call(name, *args, **kw):
        if name.endswith("bail.sh"):
            bails.append(args[:2])
            return (2, "", "")
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * rounds, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, bails) == (2, [("12", "branch-rejected")])


def test_6607_a_reject_with_no_unpinned_line_whose_reason_without_its_moved_gap_lines_was_already_repaired_bails_at_once(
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
        "- `MOVED_GAP: lib/springs.py | recoil | a slack spring is refused`\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: the usage string omits the flag VERDICT: REJECT"
              " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
    (wt / ".tdd" / "issue-12.md").write_text(before)
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n", "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, (wt / ".tdd" / "issue-12.md").read_text()) == (1, [("12", "branch-rejected")], before)
