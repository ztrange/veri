"""Characterization cases for what skill-edit-step.sh does from applying an issue's rows to grading the unit."""
import importlib
import json
import pathlib
import re
import subprocess
import types

import pytest

UNIT = "The widget is painted a deep blue.\n"
HEAD = "| ID | Requirement | Why |\n|---|---|---|\n"
A1 = "| A1 | The widget is blue. | because |\n"
LISTING = "## unit.md\n\n" + HEAD + A1
OTHER = "## other.md\n\n" + HEAD + "| B1 | Other. | o |\n"
NO_ROWS = "## Problem\n\nText.\n"
REFUSED = "added step names a unit no requirements list claims, so nothing would change: add a line\n"


@pytest.fixture
def step(tmp_path, monkeypatch, run_cli):
    """Runs skill-edit-step.sh's main over a tree in tmp_path, with the grader, the author, the trace leaf, git and
    the event log faked. A file given as None is not written."""
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.skill_edit_step")
    seen = types.SimpleNamespace(graded=0, authored=[], claims=[], git=[], events=[])

    def run(flags=(), unit=UNIT, listing=LISTING, issue=NO_ROWS, graded=None, grades=(), author=None):
        for name, text in (("unit.md", unit), ("REQUIREMENTS.md", listing), ("issue.md", issue), ("GRADED", graded)):
            if text is not None:
                (tmp_path / name).write_bytes(text.encode())
        answers = list(grades)

        def grade_unit(*a):
            seen.graded += 1
            code, out = answers.pop(0)
            return types.SimpleNamespace(code=code, out=out)

        def launch_author(name, prompt, *args, env=None):
            seen.authored.append(pathlib.Path(prompt).read_text())
            if author is not None:
                (tmp_path / "unit.md").write_text(author)
            return types.SimpleNamespace(returncode=0)

        def launch_trace(where, wt, name, command, prompt, env, out, err, clear=()):
            claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
            seen.claims.append(claims)
            said = "\n".join("TRACED %s skills/widget.py:1" % c for c in claims)
            pathlib.Path(".tdd", name + ".log").write_text(json.dumps(
                {"type": "result", "subtype": "success", "is_error": False, "result": said}) + "\n")

        def git(cmd, **kw):
            seen.git.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

        fused = importlib.import_module("veri.fused")
        monkeypatch.setattr(fused, "launch", launch_trace)
        monkeypatch.setattr(fused, "call", lambda *a, **k: (0, "", ""))
        monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit", grade_unit)
        monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", launch_author)
        monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
        monkeypatch.setattr(module.skill_edit_guard, "offending", lambda *a: [])
        monkeypatch.setattr(module.event, "append_at", lambda place, name, data: seen.events.append((name, data)))
        monkeypatch.setattr(module, "subprocess", types.SimpleNamespace(run=git, PIPE=subprocess.PIPE))
        seen.code, seen.out, seen.err = run_cli(module, [*flags, "issue.md", "unit.md"])
        return seen

    def read(name):
        path = tmp_path / name
        return path.read_bytes().decode() if path.exists() else None

    run.read = read
    return run


def commits(seen):
    return [c for c in seen.git if c[1] != "rev-parse"]


TABLED_UNIT = UNIT + "\n## Requirements\n\n" + HEAD
UNSIGNED = "other.md sig2 2026-01-01 g2 t2"


@pytest.mark.parametrize("listing", [None, OTHER], ids=["no-list", "other-sections-only"])
@pytest.mark.parametrize("flags", [("--added", "add a line"), ("--added", "add a line", "--change", "do it")],
                         ids=["added", "added-and-change"])
def test_an_added_step_on_an_unclaimed_unit_is_refused_leaving_list_unit_and_graded_byte_identical(step, flags,
                                                                                                    listing):
    seen = step(flags, unit=TABLED_UNIT, listing=listing, graded=UNSIGNED)

    assert (seen.code, seen.out, seen.err) == (2, "", REFUSED)
    assert commits(seen) == []
    assert (step.read("REQUIREMENTS.md"), step.read("unit.md"), step.read("GRADED")) == (listing, TABLED_UNIT, UNSIGNED)
    assert (seen.graded, seen.authored, seen.claims) == (0, [], [])
