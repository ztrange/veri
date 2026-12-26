"""Cases for restart-conductor.sh that start the real entry point."""
import os
import shutil
import subprocess
import sys
import time

import pytest

from conftest import SCRIPTS
from leaf_waits import leaf_left, leaf_started
from repo_builder import commit_all, git, new_repo
from stub_script import write_stub


@pytest.mark.process("restart-conductor.sh refusing a bad growth knob as a real process")
def test_restart_conductor_sh_hands_its_arguments_to_main(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "restart-conductor.sh"), "5"], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         env={**os.environ, "VERI_RESET_GROWTH_CONDUCTOR": "bogus"})

    assert ran.returncode == 2
    assert ran.stdout == ""
    assert "VERI_RESET_GROWTH_CONDUCTOR must be a whole number >= 1, got 'bogus'" in ran.stderr


def _alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.tree_audit("copies the scripts directory, its tests left out, into a scratch skill clone")
@pytest.mark.process("restart_conductor.detach_leaf starting the real detach-leaf.sh and run-conductor.sh with a stub claude and gh, over a real skill clone whose origin has a newer commit and a real caller repository")
def test_the_relaunch_of_a_restart_under_veri_new_skill_1_runs_on_the_recorded_commit_though_origin_has_a_newer_one(
        tmp_path):
    upstream = new_repo(tmp_path / "upstream")
    shutil.copytree(SCRIPTS, upstream / "skills" / "tdd" / "scripts",
                    ignore=shutil.ignore_patterns("__pycache__", "tests"))
    skill = upstream / "skills" / "tdd" / "SKILL.md"
    skill.write_text("recorded procedure\n")
    recorded = commit_all(upstream, "recorded")
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(upstream), str(clone))
    skill.write_text("newer procedure\n")
    newer = commit_all(upstream, "newer")

    repo = new_repo(tmp_path / "repo")
    commit_all(repo, "seed", allow_empty=True)
    git(repo, "worktree", "add", "-q", "-b", "tdd/7-pin", str(repo / ".tdd" / "wt" / "7"))
    record = repo / ".tdd" / "issue-7-skill-commit"
    record.write_text(recorded + "\n")
    launch_env = {"VERI_HOME": os.environ["VERI_HOME"], "VERI_BASH_MAJOR": "5", "VERI_MIN_FREE_GB": "0",
                  "VERI_VENV": os.environ.get("VERI_VENV", sys.prefix)}
    (repo / ".tdd" / "issue-7-launch-env").write_text("".join(f"{k}={v}\n" for k, v in launch_env.items()))

    stubs = tmp_path / "stubs"
    stubs.mkdir()
    seen, launcher = tmp_path / "prompt", tmp_path / "launcher.pid"
    write_stub(stubs / "claude", f'cat > "{seen}"\necho "$PPID" > "{launcher}"\n')
    write_stub(stubs / "gh", "exit 1\n")
    scratch = tmp_path / "scratch"
    scratch.mkdir()

    subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); import restart_conductor; restart_conductor.detach_leaf('7')",
         str(clone / "skills" / "tdd" / "scripts" / "veri")],
        cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=30,
        env={**launch_env, "PATH": f"{stubs}:{os.path.dirname(sys.executable)}:/usr/bin:/bin",
             "CLAUDE_BIN": str(stubs / "claude"), "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1",
             "VERI_NEW_SKILL": "1"})

    pid = leaf_started(lambda: int(launcher.read_text()) if launcher.exists() and launcher.read_text() else None,
                       time.sleep, time.monotonic)
    assert not leaf_left(pid, _alive, time.sleep, time.monotonic)

    events = "".join(path.read_text() for path in repo.rglob("events.jsonl"))
    prompt = seen.read_text()
    assert git(clone, "rev-parse", "origin/HEAD") == newer
    assert (record.read_text().strip(), "conductor-start" in events, "skill-repin" in events,
            "recorded procedure" in prompt, f"name it in the plan comment): {recorded}" in prompt) \
        == (recorded, True, False, True, True), (repo / ".tdd" / "conductor-7.log").read_text()
