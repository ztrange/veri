"""What the in-process cases for veri/skill_edit_step.py share: the tree and stubs of a step, and its constants."""
import importlib
import json
import pathlib
import re
import subprocess
import types

UNIT_TEXT = "The widget is painted a deep blue.\n"


LISTING = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget is blue. | because |\n"


ISSUE = "## Problem\n\nText.\n"


def _git_ok(cmd, **kw):
    return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")


def _fake_trace_leaf(monkeypatch, answer):
    fused = importlib.import_module("veri.fused")

    def launch(where, wt, name, command, *args, env, out, err, clear=()):
        pathlib.Path(".tdd", name + ".log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False, "result": answer(args[0])}) + "\n")

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", lambda *a, **k: (0, "", ""))


def make_skill_edit(tmp_path, monkeypatch):
    """A factory: chdir into tmp_path, write the tree (unit.md, REQUIREMENTS.md, issue.md: `unit`, `listing`,
    `issue`, each None to write no such file), and, unless `stubbed=False`, install the four stubs every run
    of the step needs: `grade_prose.grade_unit` (`grade`: a (code, text) answered every time, a list of them answered in order,
    or a callable), the author leaf at `leaf.launch` (`author`: an exit code or a callable), `event.append_at`, and a fake `subprocess`
    whose `run` (`run`: a callable, default answering 0 with "abc1234\\n") stands in for git. `author=None` or
    `run=None` leaves that one unstubbed, for a case that fakes `leaf.launch` or uses `fake_processes`, and
    `grade=None` leaves grading unstubbed, for a case that grades through `fake_processes`;
    `guard`, when given, replaces `skill_edit_guard.offending`. Every case, `stubbed=False` included, gets a
    verify-trace-rows leaf, faked at `fused.launch` and `fused.call`, answering TRACED for every claim, but
    for the claims `case.untraced` names (a list of {claim id: reason} dicts, one per launch, the last repeating);
    `trace=False` leaves them real, for a case that answers the leaf's processes through `fake_processes`. Returns a namespace: `step` (the module) and the recorded
    `graded`, `launched` (author calls), `events` and `commands` (every run argv)."""
    def install(unit=UNIT_TEXT, listing=LISTING, issue=ISSUE, grade=(1, "A1: FAIL - no\n"), author=0,
                run=_git_ok, guard=None, stubbed=True, trace=True):
        monkeypatch.chdir(tmp_path)
        skill_edit_step = importlib.import_module("veri.skill_edit_step")
        for name, text in (("unit.md", unit), ("REQUIREMENTS.md", listing), ("issue.md", issue)):
            if text is not None:
                (tmp_path / name).write_text(text)
        case = types.SimpleNamespace(step=skill_edit_step, graded=[], launched=[], events=[], commands=[],
                                     untraced=[{}])
        if trace:
            launches = []

            def every_claim(prompt):
                claims = re.findall(r"^CLAIM (\S+)", pathlib.Path(prompt).read_text(), re.M)
                said = case.untraced[min(len(launches), len(case.untraced) - 1)]
                launches.append(claims)
                lines = ["UNTRACED %s %s" % (c, said[c]) if c in said else "TRACED %s skills/widget.py:1" % c
                         for c in claims]
                return "\n".join(lines)

            _fake_trace_leaf(monkeypatch, every_claim)
        if not stubbed:
            return case
        if isinstance(grade, list):
            def answer(*a):
                return grade.pop(0)
        elif isinstance(grade, tuple):
            def answer(*a):
                return grade
        else:
            answer = grade
        if grade is not None:
            def grade_unit(*a):
                case.graded.append(a)
                code, out = answer(*a)
                return types.SimpleNamespace(code=code, out=out)

            monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit", grade_unit)
        if author is not None:
            launch = author if callable(author) else (lambda *a: author)

            real_launch = importlib.import_module("veri.leaf").launch

            def author_leaf(name, prompt, *args, env=None):
                if not name.startswith("author-skill-edit"):
                    return real_launch(name, prompt, *args, env=env)
                text = pathlib.Path(prompt).read_text()
                unit = text.split("\n", 1)[0].split("You edit the prose of ", 1)[1].split(" so that", 1)[0]
                rest = text.split("Grader FAIL reasons:\n", 1)[1]
                cut = rest.find("\nChange to make: ")
                cut = rest.find("\nPin files: ") if cut < 0 else cut
                a = (unit, str(tmp_path / "REQUIREMENTS.md"), (rest if cut < 0 else rest[:cut])[:-1])
                case.launched.append(a)
                return types.SimpleNamespace(returncode=launch(*a))

            monkeypatch.setattr(importlib.import_module("veri.leaf"), "launch", author_leaf)
            monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
        monkeypatch.setattr(skill_edit_step.event, "append_at", lambda *a, **k: case.events.append(a))
        if guard is not None:
            monkeypatch.setattr(skill_edit_step.skill_edit_guard, "offending", guard)
        if run is not None:
            monkeypatch.setattr(skill_edit_step, "subprocess", types.SimpleNamespace(
                run=lambda cmd, **kw: case.commands.append(cmd) or run(cmd, **kw), PIPE=subprocess.PIPE))
        return case
    return install
