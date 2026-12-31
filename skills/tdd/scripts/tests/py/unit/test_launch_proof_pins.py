"""What `launch_plan` answers about the proof a leaf needs: a passed red, or a current check-earlier marker."""
import json
import os

import pytest
from veri import launch_gates

LEDGER = ("first", "second ⟦ci-repair⟧")


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    for var in [var for var in os.environ if var.startswith("VERI_")]:
        monkeypatch.delenv(var)
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("".join(f"- [ ] {step}\n" for step in LEDGER))
    monkeypatch.chdir(tmp_path)
    git_answers(fake_processes)
    return tmp_path


def git_answers(fake_processes, add=0, write_tree=0):
    fake_processes.answers({
        "git -C": (0, "abc\n", ""),
        "git check-ignore": (1, "", ""),
        "git add": (add, "", ""),
        "git write-tree": (write_tree, "tree\n" if write_tree == 0 else "", ""),
        "git rev-parse HEAD": (0, "head\n", ""),
    })


def journal(root, step, *verdicts):
    records = [{"event": "launch", "step": step, "phase": "red"}]
    records += [{"event": "verdict", "step": step, "phase": "red", "verdict": verdict} for verdict in verdicts]
    (root / ".tdd" / "events.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records))


def assert_launches(name):
    plan = launch_gates.launch_plan([name, "true"])

    assert isinstance(plan, launch_gates.Launch), plan.lines
    assert (plan.name, plan.cmd) == (name, ["true"])


@pytest.mark.parametrize("step", ["2", "second ⟦ci-repair⟧"], ids=["by-number", "by-text"])
def test_a_green_leaf_on_a_ci_repair_step_launches_after_an_unpassed_red(work_tree, monkeypatch, step):
    monkeypatch.setenv("VERI_STEP", step)
    journal(work_tree, step)

    assert_launches("develop-green")
