"""What the cases for diff-step.sh on a ⟦redundant-case⟧ removal step share: the run's repository and its step."""
import importlib

import repo_builder

SUITE = "tests/test_calc.py"


DELETED = SUITE + "::test_adds_again"


KEPT = "tests/test_sum.py::test_adds"


PATCH = ".tdd/redundant.patch"


STEP = ("delete the redundant case %s, covered by %s: both add two numbers "
        "⟦redundant-case⟧ ⟦diff-checked⟧ ⟦criterion 1⟧" % (DELETED, KEPT))


STAYS = "from calc import add\n\n\ndef test_adds_zero():\n    assert add(0, 0) == 0\n"


REDUNDANT = "\n\ndef test_adds_again():\n    assert add(2, 3) == 5\n"


REPORT = "SUITE: make unit 2 passed\nREMOVED: %s | %s | %s | %s\n" % (SUITE, DELETED, KEPT, PATCH)


def removal_repo(tmp_path, **files):
    """(worktree, step base sha) of a run whose one open step is STEP, the base holding SUITE and <files>."""
    wt = repo_builder.new_repo(tmp_path / ".tdd" / "wt" / "12")
    repo_builder.git(wt, "config", "user.name", "veri")
    repo_builder.git(wt, "config", "user.email", "veri@example.test")
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % STEP)
    base = repo_builder.commit_all(wt, "plan", **{SUITE: STAYS + REDUNDANT,
                                                  ".gitignore": "".join(line + "\n" for line in rule), **files})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    return wt, base
