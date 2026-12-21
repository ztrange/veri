"""Cases for replan.sh that start the real entry point."""
import os
import subprocess

import pytest

from conftest import SCRIPTS

IDENT = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
         "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
STEP = "a wheel turns ⟦phases: expand, cover-new, migrate⟧ ⟦criterion 1⟧"


@pytest.mark.process("replan.sh phased-base run on a ledger committed in a scratch git repository")
def test_issue_5938_phased_base_prints_the_plan_commit_of_a_step_whose_phases_were_marked(tmp_path):
    def git(*args):
        done = subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True,
                              env={**os.environ, **IDENT})
        return done.stdout.strip()

    git("init", "-q")
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text(f"# Plan for #42\n\n- [ ] {STEP}\n")
    git("add", ".")
    git("commit", "-q", "-m", "plan")
    plan = git("rev-parse", "HEAD")
    (tmp_path / "code.txt").write_text("x\n")
    git("add", ".")
    git("commit", "-q", "-m", "code")
    for mark in (" ⟂ expand done", " ⟂ cover-new done"):
        ledger.write_text(ledger.read_text().rstrip("\n") + mark + "\n")
        git("commit", "-q", "-am", "tick" + mark)

    ran = subprocess.run([str(SCRIPTS / "replan.sh"), "phased-base", "42", STEP], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout.strip()) == (0, plan)


@pytest.mark.process("replan.sh phased-base run on a ledger committed in a scratch git repository")
def test_issue_5938_phased_base_refuses_a_step_with_no_phases_mark(tmp_path):
    step = "a wheel turns ⟦criterion 1⟧"
    env = {**os.environ, **IDENT}
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text(f"# Plan for #42\n\n- [ ] {step}\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, env=env)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True, env=env)
    subprocess.run(["git", "commit", "-q", "-m", "plan"], cwd=tmp_path, check=True, env=env)

    ran = subprocess.run([str(SCRIPTS / "replan.sh"), "phased-base", "42", step], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ran.returncode == 2
    assert len(ran.stderr.strip().splitlines()) == 1 and "phased-base" in ran.stderr


@pytest.mark.process("replan.sh phased-base run on a ledger committed in a scratch git repository")
def test_issue_5938_phased_base_refuses_a_step_absent_from_the_ledger(tmp_path):
    env = {**os.environ, **IDENT}
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text("# Plan for #42\n\n- [ ] a gear turns ⟦phases: expand, migrate⟧ ⟦criterion 1⟧\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, env=env)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True, env=env)
    subprocess.run(["git", "commit", "-q", "-m", "plan"], cwd=tmp_path, check=True, env=env)

    ran = subprocess.run([str(SCRIPTS / "replan.sh"), "phased-base", "42", STEP], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert ran.returncode == 2
    assert len(ran.stderr.strip().splitlines()) == 1 and "phased-base" in ran.stderr


@pytest.mark.process("replan.sh phased-base run on a ledger committed then deleted in a scratch git repository")
def test_issue_5959_phased_base_exits_2_with_no_sha_when_a_git_call_fails(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True,
                       env={**os.environ, **IDENT})

    git("init", "-q")
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_text(f"# Plan for #42\n\n- [ ] {STEP}\n")
    git("add", ".")
    git("commit", "-q", "-m", "plan")
    git("rm", "-q", ".tdd/issue-42.md")
    git("commit", "-q", "-m", "drop the ledger")

    ran = subprocess.run([str(SCRIPTS / "replan.sh"), "phased-base", "42", STEP], cwd=tmp_path,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (2, "")
