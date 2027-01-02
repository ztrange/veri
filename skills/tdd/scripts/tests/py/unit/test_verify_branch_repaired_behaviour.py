"""The verify-branch stage on a reject naming a behaviour a repair step already repaired: it bails branch-rejected."""
import importlib
import re

import pytest
from verify_branch_support import BASE, named


@pytest.mark.parametrize("unpinned,held", [
    ("a spring recoils", [
        "- [x] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"]),
    ("the   ⟦added⟧ mark stays ⟂   put", [
        "- [x] fix what verify-branch rejected: the [added] mark stays  put"
        " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"]),
    ("a spring recoils", [
        "- [x] remove the code of what verify-branch rejected: a spring recoils"
        " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
        "- [x] build again what verify-branch rejected: a spring recoils"
        " ⟦replacement⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"]),
], ids=["same-text", "spacing-and-marks", "rebuild-pair"])
def test_6607_a_reject_naming_a_behaviour_a_closed_branch_repair_step_already_repaired_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path, unpinned, held):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: %s\nVERDICT: REJECT\n" % unpinned)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "".join(line + "\n" for line in ["- [x] a gear meshes ⟦criterion 1⟧", *held])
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


@pytest.mark.parametrize("line", ["unpinned: a spring recoils", "`UNPINNED: a spring recoils`"],
                         ids=["lower-case", "backticked"])
def test_6607_a_repeated_behaviour_bails_branch_rejected_however_the_verdict_accepted_unpinned_line_is_written(
        monkeypatch, run_cli, tmp_path, line):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("%s\nVERDICT: REJECT\n" % line)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: UNPINNED: a spring recoils"
              " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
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


@pytest.mark.parametrize("held", [
    "- [ ] fix what verify-branch rejected: a spring recoils ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
    "- [x] document what verify-branch rejected: a spring recoils ⟦diff-checked⟧ ⟦criterion 1⟧",
], ids=["open-branch-repair", "closed-non-repair"])
def test_6607_a_reject_naming_a_behaviour_no_closed_branch_repair_step_holds_appends_its_step_and_does_not_bail(
        monkeypatch, run_cli, tmp_path, held):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "- [x] a gear meshes ⟦criterion 1⟧\n%s\n" % held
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
    repairs = [line for line in appended if line.startswith("- [ ] ") and "⟦branch-repair⟧" in line]
    assert (code, "bail.sh" in calls, after.startswith(before), named(repairs, "a spring recoils")) == (
        1, False, True, [True])


def test_6607_a_reject_naming_a_behaviour_a_retired_branch_repair_step_already_repaired_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: UNPINNED: a spring recoils"
              " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ ⟂ retired already holds\n")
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


def test_6607_a_repaired_behaviour_on_a_later_unpinned_line_after_a_new_one_still_bails_branch_rejected(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] fix what verify-branch rejected: UNPINNED: a spring recoils"
              " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧\n")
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


@pytest.mark.parametrize("reason, held", [
    ("the usage omits `--flag`\n",
     "- [x] fix what verify-branch rejected: the usage omits `--flag`"
     " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"),
    ("the usage omits `--flag` ",
     "- [x] fix what verify-branch rejected: the usage omits `--flag`"
     " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"),
    ("`UNPINNED: a spring recoils` \nVERDICT: REJECT\n",
     "- [x] fix what verify-branch rejected: `UNPINNED: a spring recoils`"
     " ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧"),
], ids=["whole-reason-line-break", "whole-reason-space", "unpinned-line-space"])
def test_6620_a_repaired_text_ending_in_a_backtick_before_a_space_or_line_break_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path, reason, held):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "- [x] a gear meshes ⟦criterion 1⟧\n%s\n" % held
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


@pytest.mark.parametrize("reason, held, appended", [
    ("",
     "- [x] When x happens ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
     re.escape("- [ ] fix what verify-branch rejected: see .tdd/verify-branch.reason"
               " ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧")),
    ("UNPINNED:\nVERDICT: REJECT\n",
     "- [x] When x happens ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
     r"- \[ \] .*⟦branch-repair⟧ ⟦criterion 1⟧"),
    ("UNPINNED:\nVERDICT: REJECT\n",
     "- [x] fix what verify-branch rejected: UNPINNED: ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 1⟧",
     r"- \[ \] .*⟦branch-repair⟧ ⟦criterion 1⟧"),
], ids=["empty-reason-hand-step", "empty-unpinned-hand-step", "empty-unpinned-repaired"])
def test_6620_a_reject_with_an_empty_text_is_never_a_returned_behaviour_and_appends_its_repair_step(
        monkeypatch, run_cli, tmp_path, reason, held, appended):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(reason)
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = "- [x] a gear meshes ⟦criterion 1⟧\n%s\n" % held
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
    assert (code, "bail.sh" in calls, after.startswith(before),
            bool(re.fullmatch(appended + "\n", after.removeprefix(before)))) == (1, False, True, True)


def test_6660_a_reject_naming_one_of_the_behaviours_a_closed_extra_code_step_names_bails_branch_rejected_at_once(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n"
              "- [x] delete the extra code of what verify-branch rejected: a cam lifts; a spring recoils"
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


def test_6660_a_reject_naming_a_behaviour_with_a_semicolon_in_its_text_that_a_closed_extra_code_step_names_bails(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    extra_code = importlib.import_module("veri.extra_code")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils; then rests\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    before = ("- [x] a gear meshes ⟦criterion 1⟧\n- [x] %s ⟦criterion 1⟧\n"
              % extra_code.step(["a cam lifts", "a spring recoils; then rests"]))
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


def test_6715_a_reject_naming_a_needed_behaviour_no_extra_code_step_named_bails_once_its_repair_step_is_closed(
        monkeypatch, run_cli, tmp_path):
    extra_code = importlib.import_module("veri.extra_code")
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    extra = extra_code.step(["UNPINNED: a gear meshes"])
    held = extra_code.repairs(extra, ["a gear meshes | criterion 1 asks for it",
                                      "a spring recoils | a written rule asks for it"])
    before = "".join("- [x] %s\n" % step for step in ["a gear turns ⟦criterion 1⟧", extra, *held])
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
