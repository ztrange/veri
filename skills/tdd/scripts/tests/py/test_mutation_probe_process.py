"""Medium cases for mutation-probe.sh: the shim and the command it runs, started for real."""
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from repo_builder import new_repo

PROBE = Path(__file__).resolve().parents[2] / "mutation-probe.sh"


@pytest.mark.process("mutation-probe.sh and the sh command it runs against the edited fixture")
def test_command_sees_the_edited_content_and_a_failing_command_exits_0(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("keep alpha keep\n")
    witness = tmp_path / "witness.txt"
    result = subprocess.run(
        [str(PROBE), str(target), "alpha", "beta", "--", "sh", "-c", 'cp "$1" "$2"; ! grep -q beta "$1"', "sh", str(target), str(witness)],
        capture_output=True, text=True, timeout=20)
    assert (result.returncode, witness.read_text() if witness.exists() else None) == (0, "keep beta keep\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh and the sh command it runs, sent SIGTERM midway")
def test_probe_sent_sigterm_while_the_command_runs_restores_the_file_and_leaves_git_status_empty(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    target = tmp_path / "target.txt"
    target.write_text("keep alpha keep\n")
    git("add", "target.txt")
    git("commit", "-q", "-m", "fixture")
    started = tmp_path.parent / (tmp_path.name + "-started")
    probe = subprocess.Popen([str(PROBE), str(target), "alpha", "beta", "--", "sh", "-c", 'echo $$ > "$1"; exec sleep 20', "sh", str(started)],
                             cwd=tmp_path, stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (started.exists() and started.read_text().endswith("\n")):
            time.sleep(0.02)
        assert started.exists(), "the command never started"
        probe.send_signal(signal.SIGTERM)
        probe.wait(timeout=10)
    finally:
        if started.exists() and started.read_text().strip().isdigit():
            try:
                os.kill(int(started.read_text()), signal.SIGKILL)
            except ProcessLookupError:
                pass
        if probe.poll() is None:
            probe.kill()
            probe.wait()
    assert (target.read_text(), git("status", "--porcelain")) == ("keep alpha keep\n", "")


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_exits_1_when_the_test_stays_green_on_the_branch_point_and_leaves_the_tree_unchanged(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "view.txt").write_text("view\n")
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "test.sh").write_text("grep -q view view.txt\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    scratch = tmp_path / "scratch.txt"
    scratch.write_text("untracked\n")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    tree = {name: (tmp_path / name).read_text() for name in ("view.txt", "quote.txt", "test.sh", "scratch.txt")}
    assert (result.returncode, tree, git("status", "--porcelain")) == (
        1, {"view.txt": "view\n", "quote.txt": "10\n", "test.sh": "grep -q view view.txt\n", "scratch.txt": "untracked\n"},
        "?? scratch.txt\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_runs_the_kept_file_as_it_is_and_exits_0_when_that_command_fails(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "test.sh").write_text("grep -q 10 quote.txt\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "test.sh").read_text()) == (0, "grep -q 10 quote.txt\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_leaves_a_kept_file_that_differs_from_the_sha_as_it_is_in_the_working_tree(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "test.sh").write_text("grep -q 10 quote.txt\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "test.sh").read_text()) == (0, "grep -q 10 quote.txt\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_leaves_every_file_under_tdd_as_it_is_in_the_working_tree_while_the_command_runs(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "ledger.md").write_text("old\n")
    (tmp_path / "quote.txt").write_text("0\n")
    (tmp_path / "test.sh").write_text("grep -q new .tdd/ledger.md\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / ".tdd" / "ledger.md").write_text("new\n")
    (tmp_path / "quote.txt").write_text("10\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / ".tdd" / "ledger.md").read_text()) == (1, "new\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_removes_a_file_added_since_the_sha_tracked_or_untracked_while_the_command_runs(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "added.txt").write_text("tracked\n")
    (tmp_path / "test.sh").write_text(
        'for f in added.txt fresh.txt; do if test -e "$f"; then echo "$f present"; else echo "$f absent"; fi; done >> "$1"\n')
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    (tmp_path / "fresh.txt").write_text("untracked\n")
    log = tmp_path.parent / (tmp_path.name + "-log")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh", str(log)],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, log.read_text().endswith("added.txt absent\nfresh.txt absent\n")) == (1, True), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_keeps_a_test_path_that_is_new_since_the_sha_with_its_working_tree_bytes_while_the_command_runs(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "test.sh").write_text("# kept-marker\nexit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "grep", "-q", "kept-marker", "test.sh"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "test.sh").read_text()) == (1, "# kept-marker\nexit 0\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_brings_back_a_file_deleted_since_the_sha_with_its_sha_content_while_the_command_runs(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    (tmp_path / "gone.txt").write_text("sha-content\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    git("rm", "-q", "gone.txt")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    log = tmp_path.parent / (tmp_path.name + "-log")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "-c",
                             'if test -e gone.txt; then cat gone.txt >> "$1"; else echo absent >> "$1"; fi', "sh", str(log)],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, log.read_text().endswith("sha-content\n"), (tmp_path / "gone.txt").exists()) == (
        1, True, False), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_restores_the_working_tree_when_the_command_deletes_a_file_it_brought_back(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "a_gone.txt").write_text("sha-content\n")
    (tmp_path / "b_changed.txt").write_text("sha-content\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    git("rm", "-q", "a_gone.txt")
    (tmp_path / "b_changed.txt").write_text("branch-content\n")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "rm", "-f", "a_gone.txt"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "a_gone.txt").exists(), (tmp_path / "b_changed.txt").read_text(),
            "Traceback" in result.stderr) == (1, False, "branch-content\n", False), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_restores_a_renamed_file_as_the_new_name_removed_and_the_old_name_back_while_the_command_runs(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "old_name.txt").write_text("sha-content line one\nsha-content line two\nsha-content line three\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    git("mv", "old_name.txt", "new_name.txt")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    log = tmp_path.parent / (tmp_path.name + "-log")
    script = ('for f in new_name.txt old_name.txt; do if test -e "$f"; then echo "$f present"; else echo "$f absent"; fi; done >> "$1"; '
              'if grep -q "line two" old_name.txt 2>/dev/null; then echo content-ok >> "$1"; fi')
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "-c", script, "sh", str(log)],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, log.read_text().endswith("new_name.txt absent\nold_name.txt present\ncontent-ok\n"),
            (tmp_path / "new_name.txt").exists(), (tmp_path / "old_name.txt").exists()) == (1, True, True, False), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_puts_a_restored_tracked_file_back_to_its_uncommitted_working_tree_bytes(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "prod.bin").write_bytes(b"sha-content\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "prod.bin").write_bytes(b"branch-content\n")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    dirty = b"\x00\xffuncommitted edit\r\n"
    (tmp_path / "prod.bin").write_bytes(dirty)
    log = tmp_path.parent / (tmp_path.name + "-log")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "-c",
                             'if grep -q sha-content prod.bin; then echo restored >> "$1"; fi', "sh", str(log)],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, log.read_text(), (tmp_path / "prod.bin").read_bytes()) == (1, "restored\n", dirty), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_removes_again_a_file_it_brought_back_when_the_deletion_is_uncommitted(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "gone.txt").write_text("sha-content\n")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "gone.txt").unlink()
    log = tmp_path.parent / (tmp_path.name + "-log")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "-c",
                             'if test -e gone.txt; then echo present >> "$1"; fi', "sh", str(log)],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, log.read_text(), (tmp_path / "gone.txt").exists(), git("status", "--porcelain")) == (
        1, "present\n", False, " D gone.txt\n"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_2900_before_state_probe_puts_back_an_untracked_file_it_removed_byte_for_byte(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "prod.txt").write_text("sha-content\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "prod.txt").write_text("branch-content\n")
    (tmp_path / "test.sh").write_text("exit 0\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    (tmp_path / "sub").mkdir()
    untracked = b"\x00\xff untracked\r\n\x80"
    (tmp_path / "sub" / "scratch.bin").write_bytes(untracked)
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "test", "-e", "sub/scratch.bin"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "sub" / "scratch.bin").read_bytes()) == (0, untracked), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it would run against a scratch repo")
def test_issue_2900_before_state_probe_exits_2_without_running_the_command_when_the_sha_does_not_resolve_to_a_commit(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "untracked.txt").write_text("scratch\n")
    result = subprocess.run([str(PROBE), "--before", "abcdef1234567", "--keep", "test.sh", "--", "touch", "ran.marker"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "ran.marker").exists(), (tmp_path / "untracked.txt").exists()) == (
        2, False, True), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it would run against a scratch repo")
def test_issue_2900_before_state_probe_exits_2_without_running_the_command_when_the_sha_is_not_hex_though_it_resolves(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    (tmp_path / "quote.txt").write_text("10\n")
    result = subprocess.run([str(PROBE), "--before", "HEAD", "--keep", "test.sh", "--", "touch", "ran.marker"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "ran.marker").exists()) == (2, False), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it would run against a scratch repo")
def test_issue_2900_before_state_probe_exits_2_without_running_the_command_when_only_the_test_path_and_tdd_differ_from_the_sha(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    (tmp_path / "test.sh").write_text("old\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "test.sh").write_text("new\n")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "ledger.md").write_text("step\n")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "touch", "ran.marker"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert (result.returncode, (tmp_path / "ran.marker").exists()) == (2, False), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and python running a test that stubs the quote, against a scratch repo")
def test_issue_2900_before_state_probe_exits_1_for_a_test_stubbing_the_quote_and_leaves_the_working_tree_unchanged(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "view.py").write_text('def render(q): return str(q["deps"])\n')
    (tmp_path / "quote.py").write_text('def fetch(deps=()): return {"deps": 0}\n')
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.py").write_text('def fetch(deps=()): return {"deps": 10 * len(deps)}\n')
    (tmp_path / "check_view.py").write_text(
        'import sys\nfrom view import render\nsys.exit(0 if render({"deps": 10}) == "10" else 1)\n')
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "check_view.py", "--", sys.executable, "-B", "check_view.py"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20)
    tree = {name: (tmp_path / name).read_text() for name in ("view.py", "quote.py", "check_view.py")}
    assert (result.returncode, tree, git("status", "--porcelain")) == (
        1, {"view.py": 'def render(q): return str(q["deps"])\n',
            "quote.py": 'def fetch(deps=()): return {"deps": 10 * len(deps)}\n',
            "check_view.py": 'import sys\nfrom view import render\nsys.exit(0 if render({"deps": 10}) == "10" else 1)\n'},
        ""), result.stderr


@pytest.mark.process("git, mutation-probe.sh applying a journal_files.py mutant and a copied timed-test-run.sh in a "
                     "scratch repo")
@pytest.mark.tree_audit("copies the veri scripts and lib trees into a temporary repo")
def test_issue_3383_probe_dropping_o_append_from_journal_files_py_leaves_the_live_journal_append_only(tmp_path):
    import json
    import shutil

    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout.strip()
    scripts = tmp_path / "skills" / "tdd" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy(PROBE.parent / "timed-test-run.sh", scripts)
    shutil.copytree(PROBE.parent / "lib", scripts / "lib")
    shutil.copytree(PROBE.parent / "veri", scripts / "veri", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    new_repo(tmp_path)
    (tmp_path / ".gitignore").write_text(".tdd/events.jsonl\n")
    (tmp_path / ".tdd").mkdir()
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    journal = tmp_path / ".tdd" / "events.jsonl"
    before = "".join(json.dumps({"ts": 1794156370 + n, "event": "step", "note": "x" * 200}) + "\n" for n in range(3))
    journal.write_text(before)

    result = subprocess.run([str(PROBE), str(scripts / "veri" / "journal_files.py"), "os.O_WRONLY | os.O_APPEND | os.O_CREAT", "os.O_WRONLY | os.O_CREAT",
                             "--", str(scripts / "timed-test-run.sh"), "changed", "suite", "true"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=60,
                            env={**os.environ, "VERI_MUTATION_RECORD": str(tmp_path.parent / (tmp_path.name + "-mutations.md"))})

    after = journal.read_text()
    assert (result.returncode, after.startswith(before), after[len(before):] == "" or after.endswith("\n")) == (
        1, True, True), (result.stderr, after)


@pytest.mark.process("mutation-probe.sh and the sh command it runs against the unmutated fixture")
def test_issue_3396_mutate_probe_exits_2_without_a_record_when_the_command_fails_on_the_unmutated_file(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("x")
    record = tmp_path / "issue-3396-mutations.md"
    result = subprocess.run([str(PROBE), str(target), "x", "y", "--", "sh", "-c", "exit 1"],
                            capture_output=True, text=True, timeout=20,
                            env={**os.environ, "VERI_MUTATION_RECORD": str(record)})
    assert (result.returncode, record.exists(), target.read_bytes()) == (2, False, b"x"), result.stderr


@pytest.mark.process("mutation-probe.sh and the sh command it would run against the unmutated fixture")
def test_issue_3396_mutate_probe_with_old_absent_exits_2_without_a_record_and_never_runs_the_command(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("x")
    record = tmp_path / "issue-3396-mutations.md"
    witness = tmp_path / "witness.txt"
    result = subprocess.run([str(PROBE), str(target), "absent", "y", "--", "sh", "-c", 'touch "$1"', "sh", str(witness)],
                            capture_output=True, text=True, timeout=20,
                            env={**os.environ, "VERI_MUTATION_RECORD": str(record)})
    assert (result.returncode, record.exists(), target.read_bytes(), witness.exists()) == (2, False, b"x", False), result.stderr


@pytest.mark.process("mutation-probe.sh and the sh command it runs against the fixture")
def test_issue_3396_mutate_probe_exits_1_without_a_record_when_the_mutant_survives_a_green_baseline(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("x")
    record = tmp_path / "issue-3396-mutations.md"
    result = subprocess.run([str(PROBE), str(target), "x", "y", "--", "sh", "-c", "exit 0"],
                            capture_output=True, text=True, timeout=20,
                            env={**os.environ, "VERI_MUTATION_RECORD": str(record)})
    assert (result.returncode, record.exists(), target.read_bytes()) == (1, False, b"x"), result.stderr


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs against a scratch repo")
def test_issue_4445_before_state_probe_exits_2_without_a_record_when_the_command_fails_on_the_unrestored_tree(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "test.sh").write_text("exit 1\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    record = tmp_path.parent / (tmp_path.name + "-mutations.md")
    result = subprocess.run([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
                            cwd=tmp_path, capture_output=True, text=True, timeout=20,
                            env={**os.environ, "VERI_MUTATION_RECORD": str(record)})
    assert (result.returncode, "command fails on the unmutated file" in result.stderr, record.exists()) == (2, True, False), result.stderr


def probe_under_a_one_second_bound(tmp_path, *command):
    target = tmp_path / "target.txt"
    target.write_text("keep alpha keep\n")
    probe = subprocess.Popen(
        [str(PROBE), str(target), "alpha", "beta", "--", *command],
        cwd=tmp_path, env={**os.environ, "VERI_MUTATION_PROBE_TIMEOUT": "1"}, stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        try:
            _, err = probe.communicate(timeout=10)
            code = probe.returncode
        except subprocess.TimeoutExpired:
            code, err = "still running after 10 s", ""
    finally:
        if probe.poll() is None:
            os.killpg(probe.pid, signal.SIGKILL)
            probe.communicate()
    return target, code, err


@pytest.mark.process("mutation-probe.sh and the sh command it runs, which sleeps under the mutation only")
def test_5157_a_mutated_run_that_outlives_the_probe_timeout_exits_2_naming_the_run_and_bound_and_restores_the_file(tmp_path):
    target, code, err = probe_under_a_one_second_bound(tmp_path, "sh", "-c", 'if grep -q beta "$1"; then sleep 30; fi', "sh", str(tmp_path / "target.txt"))
    named = any("mutated run" in line and re.search(r"(?<!\d)1(?!\d)", line) for line in err.splitlines())
    assert (code, named, target.read_text()) == (2, True, "keep alpha keep\n"), err


@pytest.mark.process("mutation-probe.sh and the sh command it runs, which sleeps on the unmutated file")
def test_5157_a_control_run_that_outlives_the_probe_timeout_exits_2_naming_the_run_and_bound_and_leaves_the_file(tmp_path):
    target, code, err = probe_under_a_one_second_bound(tmp_path, "sh", "-c", "exec sleep 30")
    named = any("control run" in line and re.search(r"(?<!\d)1(?!\d)", line) for line in err.splitlines())
    assert (code, named, target.read_text()) == (2, True, "keep alpha keep\n"), err


@pytest.mark.process("mutation-probe.sh and the sh command it runs, which sleeps on the unmutated file")
def test_5157_a_timed_out_control_run_ends_with_the_probes_own_refusal_and_no_internal_error_line(tmp_path):
    target, code, err = probe_under_a_one_second_bound(tmp_path, "sh", "-c", "exec sleep 30")
    timed_out = any("control run" in line and "VERI_MUTATION_PROBE_TIMEOUT" in line for line in err.splitlines())
    assert (code, timed_out, "UnboundLocalError" in err) == (2, True, False), err


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs, which sleeps on the before-state files only")
def test_5157_a_before_state_run_that_outlives_the_probe_timeout_exits_2_naming_the_run_and_bound_and_restores_the_swapped_files(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "added.txt").write_text("added\n")
    (tmp_path / "test.sh").write_text("if grep -qx 0 quote.txt; then sleep 30; fi\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    probe = subprocess.Popen(
        [str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
        cwd=tmp_path, env={**os.environ, "VERI_MUTATION_PROBE_TIMEOUT": "1"}, stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        try:
            _, err = probe.communicate(timeout=10)
            code = probe.returncode
        except subprocess.TimeoutExpired:
            code, err = "still running after 10 s", ""
    finally:
        if probe.poll() is None:
            os.killpg(probe.pid, signal.SIGKILL)
            probe.communicate()
    named = any("mutated run" in line and re.search(r"(?<!\d)1(?!\d)", line) for line in err.splitlines())
    tree = {name: (tmp_path / name).read_text() if (tmp_path / name).exists() else None for name in ("quote.txt", "added.txt")}
    assert (code, named, tree) == (2, True, {"quote.txt": "10\n", "added.txt": "added\n"}), err


@pytest.mark.process("git, mutation-probe.sh --before run twice and the sh command it runs, which prints or sleeps on the before-state files only")
def test_5157_a_before_state_run_relays_its_output_within_the_bound_and_past_it_ends_with_only_the_probes_own_refusal(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "prints.sh").write_text("if grep -qx 0 quote.txt; then printf 'out\\nlast'; printf 'err\\nend' >&2; fi\n")
    (tmp_path / "sleeps.sh").write_text("if grep -qx 0 quote.txt; then exec sleep 30; fi\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    within = subprocess.run([str(PROBE), "--before", base, "--keep", "prints.sh", "--", "sh", "prints.sh"],
                            cwd=tmp_path, capture_output=True, timeout=20)
    assert (within.returncode, within.stdout, within.stderr) == (1, b"out\nlast", b"err\nend")
    probe = subprocess.Popen(
        [str(PROBE), "--before", base, "--keep", "sleeps.sh", "--", "sh", "sleeps.sh"],
        cwd=tmp_path, env={**os.environ, "VERI_MUTATION_PROBE_TIMEOUT": "1"}, stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        try:
            _, err = probe.communicate(timeout=10)
            code = probe.returncode
        except subprocess.TimeoutExpired:
            code, err = "still running after 10 s", ""
    finally:
        if probe.poll() is None:
            os.killpg(probe.pid, signal.SIGKILL)
            probe.communicate()
    refused = any("mutated run" in line and "VERI_MUTATION_PROBE_TIMEOUT" in line for line in err.splitlines())
    internal = "UnboundLocalError" in err or "Traceback" in err or "internal error" in err
    assert (code, refused, internal) == (2, True, False), err


@pytest.mark.process("git, mutation-probe.sh --before and the sh command it runs, which sleeps on the working-tree files only")
def test_5157_a_before_state_control_run_that_outlives_the_probe_timeout_exits_2_naming_the_run_and_bound_and_leaves_the_files(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    (tmp_path / "added.txt").write_text("added\n")
    (tmp_path / "test.sh").write_text("if grep -qx 10 quote.txt; then exec sleep 20; fi\n")
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    probe = subprocess.Popen(
        [str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh"],
        cwd=tmp_path, env={**os.environ, "VERI_MUTATION_PROBE_TIMEOUT": "1"}, stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        try:
            _, err = probe.communicate(timeout=10)
            code = probe.returncode
        except subprocess.TimeoutExpired:
            code, err = "still running after 10 s", ""
    finally:
        if probe.poll() is None:
            os.killpg(probe.pid, signal.SIGKILL)
            probe.communicate()
    named = any("control run" in line and re.search(r"(?<!\d)1(?!\d)", line) for line in err.splitlines())
    tree = {name: (tmp_path / name).read_text() if (tmp_path / name).exists() else None for name in ("quote.txt", "added.txt")}
    assert (code, named, tree) == (2, True, {"quote.txt": "10\n", "added.txt": "added\n"}), err


@pytest.mark.process("mutation-probe.sh, the sh command it runs and the sleep that sh starts under the mutation only")
def test_5157_a_timed_out_run_leaves_no_sleep_started_by_the_probed_sh_running(tmp_path):
    started = tmp_path / "sleep.pid"
    sleeper = None
    try:
        _, code, err = probe_under_a_one_second_bound(
            tmp_path, "sh", "-c", 'if grep -q beta "$1"; then sleep 30 & echo $! > "$2"; wait; fi',
            "sh", str(tmp_path / "target.txt"), str(started))
        sleeper = int(started.read_text())
        deadline = time.monotonic() + 5
        running = True
        while running and time.monotonic() < deadline:
            try:
                os.kill(sleeper, 0)
                time.sleep(0.05)
            except ProcessLookupError:
                running = False
        assert (code, running) == (2, False), err
    finally:
        if sleeper is not None:
            try:
                os.kill(sleeper, signal.SIGKILL)
            except ProcessLookupError:
                pass


@pytest.mark.process("git, mutation-probe.sh --before in a group of its own, sent SIGTERM as a group, and the sleep its command runs")
def test_5157_a_before_state_probe_whose_group_is_sent_sigterm_leaves_no_command_running(tmp_path):
    def git(*words):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *words], cwd=tmp_path,
                              capture_output=True, text=True, timeout=20, check=True).stdout
    new_repo(tmp_path)
    (tmp_path / "quote.txt").write_text("0\n")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD").strip()
    (tmp_path / "quote.txt").write_text("10\n")
    started = tmp_path.parent / (tmp_path.name + "-started")
    (tmp_path / "test.sh").write_text('echo $$ > "$1"; exec sleep 20\n')
    git("add", ".")
    git("commit", "-q", "-m", "feature")
    probe = subprocess.Popen([str(PROBE), "--before", base, "--keep", "test.sh", "--", "sh", "test.sh", str(started)],
                             cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    sleeper = None
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (started.exists() and started.read_text().endswith("\n")):
            time.sleep(0.02)
        assert started.exists(), "the command never started"
        sleeper = int(started.read_text())
        os.killpg(probe.pid, signal.SIGTERM)
        deadline = time.monotonic() + 5
        running = True
        while running and time.monotonic() < deadline:
            try:
                os.kill(sleeper, 0)
                time.sleep(0.05)
            except ProcessLookupError:
                running = False
        assert running is False
    finally:
        if sleeper is not None:
            try:
                os.kill(sleeper, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if probe.poll() is None:
            os.killpg(probe.pid, signal.SIGKILL)
        probe.wait(timeout=10)


SIGTERM_IN_THE_WINDOW = """
import os, signal, subprocess, sys, time
sys.path.insert(0, sys.argv[1])
moment, started = sys.argv[2], sys.argv[3]
import mutation_probe


def send_sigterm():
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if os.path.exists(started) and open(started).read().endswith("\\n"):
            os.kill(os.getpid(), signal.SIGTERM)
            return
        time.sleep(0.01)


class SignalledPopen(subprocess.Popen):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if kwargs.get("start_new_session") and moment == "before-popen-returns":
            send_sigterm()

    def __enter__(self):
        if moment == "between-return-and-wait":
            send_sigterm()
        return super().__enter__()


mutation_probe.subprocess.Popen = SignalledPopen
sys.exit(mutation_probe.main(sys.argv[4:]))
"""


@pytest.mark.process("python running mutation_probe.main, sent SIGTERM by its own Popen, and the sh and sleep its command runs")
@pytest.mark.parametrize("moment", ["before-popen-returns", "between-return-and-wait"])
def test_6790_a_sigterm_before_the_probe_waits_for_its_command_leaves_no_process_of_the_commands_group_running(tmp_path, moment):
    target = tmp_path / "target.txt"
    target.write_text("keep alpha keep\n")
    started = tmp_path / "started.pid"
    log = tmp_path / "probe.err"
    group = None
    try:
        with log.open("w") as err:
            probe = subprocess.run(
                [sys.executable, "-B", "-c", SIGTERM_IN_THE_WINDOW, str(PROBE.parent / "veri"), moment, str(started),
                 str(target), "alpha", "beta", "--", "sh", "-c", 'sleep 20 & echo $$ > "$1"; wait', "sh", str(started)],
                cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=err, timeout=15)
        group = int(started.read_text())
        deadline = time.monotonic() + 5
        running = True
        while running and time.monotonic() < deadline:
            try:
                os.killpg(group, 0)
                time.sleep(0.05)
            except ProcessLookupError:
                running = False
        assert (probe.returncode, running) == (128 + signal.SIGTERM, False), log.read_text()
    finally:
        if group is None and started.exists() and started.read_text().strip().isdigit():
            group = int(started.read_text())
        if group is not None:
            try:
                os.killpg(group, signal.SIGKILL)
            except ProcessLookupError:
                pass


SIGTERM_BEFORE_THE_KILL = """
import os, signal, subprocess, sys, time
sys.path.insert(0, sys.argv[1])
started = sys.argv[2]
import mutation_probe
real_killpg = os.killpg
sent = []


class TimedOutPopen(subprocess.Popen):
    def __init__(self, *args, **kwargs):
        self.own_group = kwargs.get("start_new_session")
        super().__init__(*args, **kwargs)

    def communicate(self, *args, **kwargs):
        if not self.own_group:
            return super().communicate(*args, **kwargs)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not (os.path.exists(started) and open(started).read().endswith("\\n")):
            time.sleep(0.01)
        raise subprocess.TimeoutExpired(self.args, kwargs.get("timeout"))


def signalled_killpg(group, signum):
    if not sent:
        sent.append(group)
        os.kill(os.getpid(), signal.SIGTERM)
    real_killpg(group, signum)


mutation_probe.subprocess.Popen = TimedOutPopen
mutation_probe.os.killpg = signalled_killpg
sys.exit(mutation_probe.main(sys.argv[3:]))
"""


@pytest.mark.process("python running mutation_probe.main, sent SIGTERM as it kills its timed-out command, and that sh and sleep")
def test_6790_a_sigterm_after_a_timeout_and_before_the_kill_leaves_no_process_of_the_commands_group_running(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("keep alpha keep\n")
    started = tmp_path / "started.pid"
    log = tmp_path / "probe.err"
    probe = group = None
    try:
        with log.open("w") as err:
            probe = subprocess.Popen(
                [sys.executable, "-B", "-c", SIGTERM_BEFORE_THE_KILL, str(PROBE.parent / "veri"), str(started),
                 str(target), "alpha", "beta", "--", "sh", "-c", 'sleep 20 & echo $$ > "$1"; wait', "sh", str(started)],
                cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=err)
        try:
            probe.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        group = int(started.read_text())
        deadline = time.monotonic() + 2
        running = True
        while running and time.monotonic() < deadline:
            try:
                os.killpg(group, 0)
                time.sleep(0.05)
            except ProcessLookupError:
                running = False
        assert (probe.poll(), running) == (128 + signal.SIGTERM, False), log.read_text()
    finally:
        if group is None and started.exists() and started.read_text().strip().isdigit():
            group = int(started.read_text())
        if group is not None:
            try:
                os.killpg(group, signal.SIGKILL)
            except ProcessLookupError:
                pass
        if probe is not None:
            if probe.poll() is None:
                probe.kill()
            probe.wait(timeout=10)
