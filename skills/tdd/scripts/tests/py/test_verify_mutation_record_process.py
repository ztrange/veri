"""Cases for veri/verify.py that start a real process: a verifier leaf that writes a mutation record."""
import os
import subprocess
import sys

import pytest

from conftest import INTERPRETER_VENV
from repo_builder import origin_head_at
from stub_script import write_stub
from test_supervise_process import checked_step, committed_head
from verify_process_support import (
    SCRIPTS,
    based,
    no_ambient_leaf_args,  # noqa: F401
)


def run_verify_writing(tmp_path, phase, writes, then="", cwd=None, recorded=None):
    committed_head(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("def test_x():\n    pass\n")
    identity = ["-c", "user.name=veri", "-c", "user.email=veri@example.test"]
    subprocess.run(["git", "-C", str(tmp_path), "add", "tests/test_x.py"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), *identity, "commit", "-q", "-m", "the pin's tracked test file"], check=True)
    origin_head_at(tmp_path)
    head = subprocess.run(["git", "-C", str(tmp_path), "rev-parse", "HEAD"], check=True, capture_output=True,
                          text=True).stdout.strip()
    (tmp_path / "spec.md").write_text("the behavior spec\n")
    (tmp_path / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    record = tmp_path / ".tdd" / "issue-2741-mutations.md"
    if recorded is not None:
        record.parent.mkdir(exist_ok=True)
        record.write_text(recorded)
    claude = tmp_path / "claude-pass"
    write_stub(claude, "" + "".join("echo written >> %s\n" % (tmp_path / path) for path in writes)
                      + then + "printf 'VERDICT: PASS\\nREASON: fine.'\n")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
           "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", "VERI_NO_VERDICT_RETRIES": "0",
           **checked_step(tmp_path, head, issue="2741")}
    if cwd:
        (tmp_path / cwd).mkdir()
    up = "../" if cwd else ""
    done = subprocess.run(
        [str(SCRIPTS / "verify.sh"), *based(tmp_path), "--fast-cmd", "make unit", phase, up + "spec.md", up + "tests/test_x.py"],
        cwd=tmp_path / (cwd or ""), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return done, record


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo, around a stub"
                     " claude that writes the path a mutation record once had before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_writes_only_the_old_mutation_record_path_is_refused_4741(tmp_path):
    done, _ = run_verify_writing(tmp_path, "pin", [".tdd/issue-2741-mutations.md"])

    assert (done.returncode, "modified the repository" in done.stdout) == (2, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh green run as a real shim over veri/verify.py in a throwaway git repo, around a stub"
                     " claude that appends to the mutation record's path before answering VERDICT: PASS")
def test_verify_sh_green_whose_verifier_writes_the_mutation_record_path_is_refused_2741(tmp_path):
    done, _ = run_verify_writing(tmp_path, "green", [".tdd/issue-2741-mutations.md"])

    assert (done.returncode, "modified the repository" in done.stdout) == (2, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo, around a stub"
                     " claude that appends to the mutation record and commits before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_writes_its_mutation_record_and_moves_head_is_refused_2741(tmp_path):
    done, _ = run_verify_writing(tmp_path, "pin", [".tdd/issue-2741-mutations.md"],
                                 then="git -c user.name=v -c user.email=v@v.invalid commit -q --allow-empty -m moved\n")

    assert (done.returncode, "modified the repository" in done.stdout) == (2, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo holding a mutation"
                     " record, around a stub claude that deletes it before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_deletes_its_mutation_record_is_refused_and_the_record_restored_2741(tmp_path):
    done, record = run_verify_writing(tmp_path, "pin", [], recorded="earlier pin\n",
                                      then="rm %s\n" % (tmp_path / ".tdd" / "issue-2741-mutations.md"))

    got = record.read_text() if record.exists() else None
    assert (done.returncode, "modified the repository" in done.stdout, got) == (2, True, "earlier pin\n"), \
        done.stdout + done.stderr


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo holding a mutation"
                     " record, around a stub claude that rewrites it before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_rewrites_its_mutation_record_is_refused_and_the_record_restored_2741(tmp_path):
    done, record = run_verify_writing(tmp_path, "pin", [], recorded="earlier pin\n",
                                      then="echo rewritten > %s\n" % (tmp_path / ".tdd" / "issue-2741-mutations.md"))

    assert (done.returncode, "modified the repository" in done.stdout, record.read_text()) == (2, True, "earlier pin\n"), \
        done.stdout + done.stderr


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo, around a stub"
                     " claude that writes another issue's mutation record before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_writes_another_issues_mutation_record_is_refused_2741(tmp_path):
    done, _ = run_verify_writing(tmp_path, "pin", [".tdd/issue-9-mutations.md"])

    assert (done.returncode, "modified the repository" in done.stdout) == (2, True), done.stdout + done.stderr


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo, around a stub"
                     " claude that makes the mutation record a symlink to an ignored file before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_makes_its_mutation_record_a_symlink_is_refused_2741(tmp_path):
    record = tmp_path / ".tdd" / "issue-2741-mutations.md"
    done, _ = run_verify_writing(tmp_path, "pin", [".tdd/elsewhere"], then="ln -s elsewhere %s\n" % record)

    assert (done.returncode, "modified the repository" in done.stdout, record.is_symlink()) == (2, True, False), \
        done.stdout + done.stderr


@pytest.mark.process("verify.sh pin run as a real shim over veri/verify.py in a throwaway git repo holding a mutation"
                     " record, around a stub claude that replaces it with an empty directory before answering VERDICT: PASS")
def test_verify_sh_pin_whose_verifier_replaces_its_mutation_record_with_a_directory_is_refused_and_the_record_restored_2741(
        tmp_path):
    record = tmp_path / ".tdd" / "issue-2741-mutations.md"
    done, _ = run_verify_writing(tmp_path, "pin", [], recorded="earlier pin\n", then="rm %s; mkdir %s\n" % (record, record))

    got = record.read_text() if record.is_file() else None
    assert (done.returncode, "modified the repository" in done.stdout, got) == (2, True, "earlier pin\n"), \
        done.stdout + done.stderr
