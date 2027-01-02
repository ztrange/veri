"""Cases for supervise.sh dropping a leaf's test-records file on exit."""
import json
import os
import signal
import subprocess
import sys
import time

import pytest

from conftest import SCRIPTS
from supervise_process_support import work_tree_hashes_to_tree  # noqa: F401


def _records_worktree(tmp_path):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
           "VERI_POLL": "0.05", "VERI_ISSUE": "4860", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    return work, work / ".tdd" / "test-records" / "work.json", env


def _dropped(work):
    events = work / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    return [(line["name"], line["file"]) for line in lines if line["event"] == "test-records-dropped"]


WRITES_RECORD = 'mkdir -p .tdd/test-records && echo "{}" > .tdd/test-records/work.json; exit %d'


@pytest.mark.process("supervise.sh and git run for real: a stub developer leaf writes its worktree's record file, then exits 0 or 1")
@pytest.mark.parametrize("status", [0, 1])
def test_issue_4860_a_leaf_not_named_verify_has_its_worktrees_record_file_deleted_on_exit_with_one_test_records_dropped_event(
        status, tmp_path):
    work, file, env = _records_worktree(tmp_path)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-green-1", "sh", "-c", WRITES_RECORD % status],
                         cwd=work, capture_output=True, text=True, env=env)

    assert (ran.returncode, file.exists(), _dropped(work)) == (status, False, [("develop-green-1", str(file))]), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a stub verifier leaf writes its worktree's record file")
def test_issue_4860_a_verify_leafs_record_file_is_left_in_place_with_no_test_records_dropped_event(tmp_path):
    work, file, env = _records_worktree(tmp_path)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verify-refactor-1", "sh", "-c", WRITES_RECORD % 0],
                         cwd=work, capture_output=True, text=True, env=env)

    assert (ran.returncode, file.read_text(), _dropped(work)) == (0, "{}\n", []), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a stub developer leaf in a worktree with no record file")
def test_issue_4860_a_leaf_exiting_with_no_record_file_writes_no_test_records_dropped_event(tmp_path):
    work, file, env = _records_worktree(tmp_path)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-green-1", "sh", "-c", "exit 0"],
                         cwd=work, capture_output=True, text=True, env=env)

    assert (ran.returncode, file.exists(), _dropped(work)) == (0, False, []), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a verdict-* wrapper's stub leaf writes its worktree's record file")
def test_issue_4860_a_verdict_wrapper_has_its_record_file_deleted_with_one_test_records_dropped_event(tmp_path):
    work, file, env = _records_worktree(tmp_path)

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verdict-green", "sh", "-c", WRITES_RECORD % 0],
                         cwd=work, capture_output=True, text=True, env=env)

    assert (ran.returncode, file.exists(), _dropped(work)) == (0, False, [("verdict-green", str(file))]), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: SIGTERM reaches supervise while its stub developer leaf,"
                     " having written the record file, sleeps")
def test_issue_4860_a_signalled_supervise_deletes_the_record_file_with_one_test_records_dropped_event(tmp_path):
    work, file, env = _records_worktree(tmp_path)
    leaf = 'mkdir -p .tdd/test-records && echo "{}" > .tdd/test-records/work.json; sleep 60'
    proc = subprocess.Popen([str(SCRIPTS / "supervise.sh"), "develop-green-1", "sh", "-c", leaf],
                            cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, env=env)
    deadline = time.monotonic() + 20
    while not file.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    written = file.exists()
    proc.send_signal(signal.SIGTERM)
    _, err = proc.communicate(timeout=20)

    assert (written, proc.returncode, file.exists(), _dropped(work)) == (
        True, 2, False, [("develop-green-1", str(file))]), err
