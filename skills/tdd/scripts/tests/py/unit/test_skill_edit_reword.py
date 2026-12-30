"""In-process cases for the correction of an UNTRACED issue row by skill-edit-step.sh."""
import importlib
import json
import pathlib
import re
import subprocess
import types

HEADER = "| ID | Requirement | Why |\n|---|---|---|\n"
ROW_TEXT = "The widget is round."
REASON = "no code makes the widget round"


def test_an_untraced_row_of_an_issue_n_body_file_launches_develop_row_through_run_leaf_with_the_row_reason_and_unit_6608(
        tmp_path, monkeypatch, run_cli):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "unit.md").write_text("The widget is painted a deep blue.\n")
    (tmp_path / "REQUIREMENTS.md").write_text("## unit.md\n\n" + HEADER + "| A1 | The widget is blue. | because |\n")
    (tmp_path / "issue-7-body").write_text("## Requirements\n\n### unit.md\n\n" + HEADER
                                           + "| A1 | The widget is blue. | because |\n"
                                           + "| A2 | %s | shape |\n" % ROW_TEXT)
    step = importlib.import_module("veri.skill_edit_step")
    fused = importlib.import_module("veri.fused")
    launched = []

    def launch(where, wt, name, command, *args, env, out, err, clear=()):
        prompt = pathlib.Path(args[0]).read_text()
        if name == "develop-row":
            launched.append((command, prompt))
            answer = "CANNOT A2 no true text keeps the ask"
        else:
            answer = "\n".join("UNTRACED %s %s" % (c, REASON) if c == "A2" else "TRACED %s skills/widget.py:1" % c
                               for c in re.findall(r"^CLAIM (\S+)", prompt, re.M))
        pathlib.Path(".tdd", name + ".log").write_text(json.dumps(
            {"type": "result", "subtype": "success", "is_error": False, "result": answer}) + "\n")

    monkeypatch.setattr(fused, "launch", launch)
    monkeypatch.setattr(fused, "call", lambda *a, **k: (0, "", ""))
    monkeypatch.setattr(importlib.import_module("veri.grade_prose"), "grade_unit",
                        lambda *a: types.SimpleNamespace(code=0, out=""))
    monkeypatch.setattr(step.event, "append_at", lambda *a, **k: None)
    monkeypatch.setattr(step, "subprocess", types.SimpleNamespace(
        run=lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "abc1234\n", ""), PIPE=subprocess.PIPE))

    run_cli(step, ["--added", "add A2", "issue-7-body", "unit.md"])

    carried = [(command, [part in prompt for part in ("A2", ROW_TEXT, REASON, "unit.md")])
               for command, prompt in launched]
    assert carried == [("run-leaf.sh", [True, True, True, True])]
