"""Cases for diff-step.sh (PRD 038.3, #4435) that start a real process: the shim's usage, and a step
under a real live conductor, driven by the fixture and the script stand-in of unit/test_diff_step.py."""
import importlib.util
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo

_SPEC = importlib.util.spec_from_file_location("diff_step_small_cases",
                                               SCRIPTS / "tests" / "py" / "unit" / "test_diff_step.py")
_SMALL = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_SMALL)
Fake, LEDGER, POSSIBLE_BUG, QUALITY, diff = (
    _SMALL.Fake, _SMALL.LEDGER, _SMALL.POSSIBLE_BUG, _SMALL.QUALITY, _SMALL.diff)


@pytest.mark.process("diff-step.sh's /bin/sh shim exec'd on the interpreter with no argument")
def test_4435_the_shim_with_no_argument_prints_its_usage_and_exits_2(tmp_path):
    ran = subprocess.run([str(SCRIPTS / "diff-step.sh")], cwd=tmp_path, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)

    assert (ran.returncode, ran.stdout, ran.stderr) == (2, "", "usage: diff-step.sh <n>\n")


@pytest.mark.process("git commits of a real repository whose conductor.pid names a real live process")
def test_6185_a_possible_bug_under_a_live_non_ancestor_conductor_appends_the_quality_repair_step_and_ticks(
        diff, monkeypatch):
    monkeypatch.delenv("VERI_QUALITY_REPAIRS", raising=False)
    run_script = importlib.import_module("veri.fused").run_script

    class RealGit(Fake):
        def __call__(self, name, *args, **kw):
            answered = super().__call__(name, *args, **kw)
            return run_script(name, *args, **kw) if name == "git" else answered

    new_repo(diff.wt)
    git(diff.wt, "config", "user.name", "veri")
    git(diff.wt, "config", "user.email", "veri@example.test")
    base = commit_all(diff.wt, "base", **{".tdd__issue-12.md": LEDGER % QUALITY})
    conductor = subprocess.Popen(["sleep", "30"])
    try:
        importlib.import_module("veri.pid_file").record(str(diff.wt / ".tdd" / "conductor.pid"), conductor.pid)
        diff(step=QUALITY, fake=RealGit({("wait-leaf.sh", "develop-diff"): (3, "")}))
        code, out, err, fake = diff(step=QUALITY, fake=RealGit(report="SUITE: ok\n" + POSSIBLE_BUG))
    finally:
        conductor.kill()
        conductor.wait()

    steps = [line for line in git(diff.wt, "show", "HEAD:.tdd/issue-12.md").split("\n") if line.startswith("- [")]
    assert code == 0, out + err
    assert ["⟦quality-repair⟧" in line for line in steps] == [False, False, False, True]
    assert git(diff.wt, "log", "--format=%s", base + "..HEAD").split("\n") == ["plan: quality-repair step"]
    assert "step-tick.sh" in fake.names()
