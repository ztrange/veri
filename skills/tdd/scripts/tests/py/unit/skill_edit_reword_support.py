"""What the in-process cases for the correction of an UNTRACED issue row share: the step's run and its constants."""
import importlib
import json
import pathlib
import re
import subprocess
import types

HEADER = "| ID | Requirement | Why |\n|---|---|---|\n"


ROW_TEXT = "The widget is round."


REASON = "no code makes the widget round"


def _launched_by_the_step(tmp_path, monkeypatch, run_cli, body, answers, ran=None, events=None,
                          commands=None, untraced="A2", journal=False, late=(), body_name="issue-7-body"):
    """Runs the step on `body` with the leaves faked: each row `untraced` names is traced UNTRACED, every other claim TRACED, and a leaf
    named in `answers` answers that, a list one item per launch. Returns (leaf, command, prompt) per launch; `ran`
    takes the step's (code, out, err), `events` each (event, fields) the step appends, `commands` the argv of each call
    the step makes through its own subprocess or fused.call; with `journal` the step's events are written, not faked;
    a leaf named in `late` has its log written only by the wait-leaf.sh call naming it."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n")
    (tmp_path / body_name).write_text(body)
    step = importlib.import_module("veri.skill_edit_step")
    fused = importlib.import_module("veri.fused")
    launched, running = [], {}

    def launch(where, wt, name, command, *args, env, out, err, clear=()):
        prompt = pathlib.Path(args[0]).read_text()
        launched.append((name, command, prompt))
        given = answers.get(name)
        if isinstance(given, list):
            given = given.pop(0)
        answer = given or "\n".join(
            "UNTRACED %s %s" % (c, REASON) if c in untraced.split() else "TRACED %s skills/widget.py:1" % c
            for c in re.findall(r"^CLAIM (\S+)", prompt, re.M))
        running[name] = json.dumps(
            {"type": "result", "subtype": "success", "is_error": False, "result": answer}) + "\n"
        if name not in late:
            finish(name)

    def finish(name):
        pathlib.Path(".tdd", name + ".log").write_text(running.pop(name))

    monkeypatch.setattr(fused, "launch", launch)
    def called(cmd, answer):
        if pathlib.Path(str(cmd[0])).name == "wait-leaf.sh" and cmd[1] in running:
            finish(cmd[1])
        if commands is not None:
            commands.append([str(part) for part in cmd])
        return answer

    monkeypatch.setattr(fused, "call", lambda *a, **k: called(a, (0, "", "")))
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda *a: types.SimpleNamespace(code=0, out=""))
    if not journal:
        monkeypatch.setattr(step.event, "append_at", lambda place, event, fields=(), ts=None:
                            None if events is None else events.append((event, list(fields))))
    monkeypatch.setattr(step, "subprocess", types.SimpleNamespace(
        run=lambda cmd, **kw: called(cmd, subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")),
        PIPE=subprocess.PIPE))

    result = run_cli(step, ["--added", "add A2", body_name, "unit.md"])
    if ran is not None:
        ran.extend(result)
    return launched
