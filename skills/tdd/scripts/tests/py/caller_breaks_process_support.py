"""A repository holding a whole replacement group but its retire-pins step, and the texts its files and plan are made
of, for the caller-breaks process cases."""
from repo_builder import commit_all, git

SEAM = "surround `region.py:1-2` through `app.shout` ⟦phases: seam,surround⟧"
REPLACEMENT = "the component strips a line ⟦replacement⟧"
MIGRATE = "move the caller and delete the region ⟦phases: migrate, contract-b⟧"
RETIRE = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
APP = "from %s import %s\n\n\ndef shout(line):\n    return %s(line).upper()\n"
OLD_CASE = "from app import shout\n\n\ndef test_old():\n    assert shout('a') == 'A'\n"
PINS = "from app import shout\n\n\ndef test_shout_is_pinned():\n    assert shout(' a ') == 'A'\n"
COMPONENT_CASE = ("from component import strip\n\n\ndef test_component_strips_a_line():\n"
                  "    assert strip(' a ') == 'a'\n")
USE = "return strip(line).upper()"
BROKEN = "return line.upper()"
FAST = ("python3 -B -c 'import glob, runpy, sys; sys.path.insert(0, \".\"); "
        "[case() for path in glob.glob(\"tests/test_*.py\") "
        "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")


def replacement_group(wt, based=None, migrated=None, earlier=None, pins=PINS, earlier_pins=None, *,
                      commit_all=commit_all):
    """A repository at <wt> with every step of a replacement group done but the retire-pins one; app.py moved.
    <based> adds files to the branch base, <migrated> to the migrate step's first commit, and <earlier> is what the
    migrate step of an earlier region's finished group changed. <earlier_pins>, with <earlier>, gives that group a
    Surround step and a retire-pins step: the pin file Surround added and the text the retire-pins step left of it."""
    steps = (SEAM, REPLACEMENT, MIGRATE, RETIRE)
    done = [SEAM + " ⟂ seam done ⟂ surround done", REPLACEMENT, MIGRATE + " ⟂ migrate done ⟂ contract-b done"]
    moved = "move the earlier caller ⟦phases: migrate, contract-b⟧"
    retired = "delete the earlier pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    pending, finished = [moved, retired] if earlier else [], []

    def commit(message, ticked, **files):
        plan = ["- [x] %s" % line for line in finished + done[:ticked]]
        plan += ["- [ ] %s" % line for line in pending + list(steps[ticked:])]
        return commit_all(wt, message, **{".tdd__issue-12.md": "# Plan for #12\n\n%s\n" % "\n".join(plan), **files})

    (wt / ".tdd").mkdir()
    branch_base = commit("plan", 0, **{".gitignore": ".tdd/*\n!.tdd/issue-*.md\n__pycache__/\n",
                                       "region.py": "def old_strip(line):\n    return line.strip()\n",
                                       "app.py": APP % ("region", "old_strip", "old_strip"),
                                       "tests__test_old.py": OLD_CASE, **(based or {})})
    if earlier:
        if earlier_pins:
            surrounded = "surround `cli.py:1-2` through `cli.name` ⟦phases: seam,surround⟧"
            pending = [surrounded, moved, retired]
            commit("test: pin the earlier region", 0, **{"tests__test_earlier_pins.py": earlier_pins[0]})
            finished, pending = [surrounded + " ⟂ seam done ⟂ surround done"], [moved, retired]
            commit("plan: the earlier surround done", 0)
        commit("refactor: move the earlier caller", 0, **earlier)
        finished, pending = finished + [moved + " ⟂ migrate done ⟂ contract-b done"], [retired]
        if earlier_pins:
            commit("plan: the earlier migrate done", 0)
            commit("test: delete the earlier pins but one", 0, **{"tests__test_earlier_pins.py": earlier_pins[1]})
        finished, pending = finished + [retired], []
        commit("plan: the earlier group done", 0)
    commit("test: pin the region", 0, **{"tests__test_pins.py": pins})
    commit("plan: surround done", 1)
    commit("feat: the component", 1, **{"component.py": "def strip(line):\n    return line.strip()\n",
                                        "tests__test_component.py": COMPONENT_CASE})
    commit("plan: replacement done", 2)
    commit("refactor: move the caller", 2, **{"app.py": APP % ("component", "strip", "strip"), **(migrated or {})})
    git(wt, "rm", "-q", "region.py")
    commit("refactor: delete the region", 2)
    commit("plan: migrate done", 3)
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (wt, FAST))
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
