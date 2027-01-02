"""In-process cases for what veri/skill_edit_half.py's main prints under the quiet wrapper (#4919)."""
import importlib
import os

from skill_edit_half_support import BODY, _skill_edit_worktree


def test_4919_main_prints_the_tick_next_line_under_the_quiet_wrapper(monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    _skill_edit_worktree(tmp_path)

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "git":
            return 1, "", ""
        if base == "step-tick.sh":
            return 0, "next=cycle\n", ""
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, "next=cycle" in out.splitlines()) == (0, True), (code, out)


def test_4919_main_exits_with_a_failing_ticks_code_and_prints_no_next_line_under_the_quiet_wrapper(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    _skill_edit_worktree(tmp_path)

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "git":
            return 1, "", ""
        if base == "step-tick.sh":
            return 1, "", "step-tick.sh: tick refused\n"
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, [line for line in out.splitlines() if line.startswith("next=")]) == (1, []), (code, out)


def test_4919_main_on_a_unit_graded_after_the_ledger_prints_the_tick_next_line_under_the_quiet_wrapper(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    graded = "docs: requirements for skills/tdd/SKILL.md, graded"

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "git" and args[:1] == ("log",):
            if "--" in args and ".tdd/issue-12.md" in args:
                return 0, "aaaaaaa\n", ""
            return 0, "%s\n" % graded, ""
        if base == "step-tick.sh":
            return 0, "next=cycle\n", ""
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    code, out, _ = run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    assert (code, "next=cycle" in out.splitlines()) == (0, True), (code, out)
