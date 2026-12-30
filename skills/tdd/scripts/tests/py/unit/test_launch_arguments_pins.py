"""What `launch_plan` answers for its command line, VERI_STEP and `.tdd/stop`."""
import os

import pytest
from veri import launch_gates


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    for var in [var for var in os.environ if var.startswith("VERI_")]:
        monkeypatch.delenv(var)
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "prompt.md").write_text("do it\n")
    (tmp_path / "empty.md").write_text("")
    (tmp_path / "folder").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git -C": (0, "abc\n", "")})
    return tmp_path


def assert_launches(*argv):
    plan = launch_gates.launch_plan(list(argv))
    assert isinstance(plan, launch_gates.Launch), plan.lines
    assert (plan.name, plan.cmd) == (argv[0], list(argv[1:]))


def assert_refused(argv, reason, name="develop-red", journal_role="VERI_ACTOR=developer VERI_PHASE=red VERI_ATTEMPT=1"):
    refusal = launch_gates.launch_plan(argv)

    assert isinstance(refusal, launch_gates.Refusal)
    assert (refusal.lines, refusal.code, refusal.exit_file) == (
        (f"supervise: refusing to launch {name}: {reason}",), 2, f".tdd/{name}.exit")
    role, env, fields = refusal.journal
    assert (role, fields) == (journal_role, ("launch-refused", f"name={name}", f"reason={reason}"))
    assert env["VERI_SKILL_COMMIT"] == "abc"
    assert not os.path.exists(f".tdd/{name}.exit") and not os.path.exists(".tdd/events.jsonl")


def test_a_relative_prompt_and_the_stop_file_are_read_at_the_work_trees_top(work_tree, monkeypatch):
    monkeypatch.chdir(work_tree / "folder")
    assert_launches("develop-red", "run-leaf.sh", "prompt.md")
    (work_tree / ".tdd" / "stop").write_text("now\n")
    monkeypatch.chdir(work_tree / "folder")

    assert_refused(["develop-red", "true"], "a stop (now) is pending")
