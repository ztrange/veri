"""What the test_skill_edit_half*.py files share: the issue body, a skill-edit step, its worktree, the faked calls."""
import importlib
import os

BODY = "## Acceptance criteria\n\n- [ ] the prompt says so\n"


STEP = "reword the prompt in `skills/tdd/SKILL.md` ⟦skill-edit⟧ ⟦criterion 1⟧"


def _skill_edit_worktree(tmp_path):
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "conductor.pid").write_text("4242\n1700000000\n")
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % STEP)
    return wt


def _fake_calls(monkeypatch, calls, waits):
    """fused.run_script answering each `detach-command.sh wait` with the next of <waits>, every other call with 0."""
    fused = importlib.import_module("veri.fused")
    answers = iter(waits)

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "git":
            return 1, "", ""
        if base == "detach-command.sh" and args[:1] == ("wait",):
            return next(answers)
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)
