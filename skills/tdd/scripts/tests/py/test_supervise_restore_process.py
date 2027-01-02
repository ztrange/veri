"""Cases for supervise.sh restoring what a leaf may not change."""
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from supervise_process_support import work_tree_hashes_to_tree  # noqa: F401


@pytest.mark.process("supervise.sh runs a real verify-pin leaf whose shell appends to a committed mutation record")
def test_2927_a_verify_pin_leaf_that_appends_to_a_mutations_record_keeps_the_append_and_gets_no_restore_event(tmp_path):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    record = work / ".tdd" / "issue-2927-mutations.md"
    record.write_bytes(b"mutation: flip the sign\nwatched: FAILED\n")

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "verify-pin", "sh", "-c", 'echo probe >> "$1"', "sh", str(record)],
                         cwd=work, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_ISSUE": "2927", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    lines = (work / ".tdd" / "events.jsonl").read_text().splitlines()
    naming = [line for line in lines if "mutation-record-restored" in line]

    assert (ran.returncode, record.read_bytes(), naming) == (
        0, b"mutation: flip the sign\nwatched: FAILED\nprobe\n", []), ran.stderr


@pytest.mark.process("supervise.sh runs a real develop leaf, then a real revise leaf, each editing a mutation record")
def test_4741_a_develop_or_revise_leafs_edit_to_a_mutations_record_stays_and_no_restore_event_is_emitted(tmp_path):
    work = tmp_path / "work"
    (work / ".tdd").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    record = work / ".tdd" / "issue-4741-mutations.md"
    record.write_bytes(b"mutation: flip the sign\n")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
           "VERI_POLL": "0.05", "VERI_ISSUE": "4741", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"}

    develop = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-green-1", "sh", "-c", 'echo developed >> "$1"', "sh", str(record)],
                             cwd=work, capture_output=True, text=True, env=env)
    revise = subprocess.run([str(SCRIPTS / "supervise.sh"), "revise-red-1", "sh", "-c", 'echo revised >> "$1"', "sh", str(record)],
                            cwd=work, capture_output=True, text=True, env=env)
    events = (work / ".tdd" / "events.jsonl").read_text()

    assert (develop.returncode, revise.returncode, record.read_bytes(), "mutation-record-restored" in events) == (
        0, 0, b"mutation: flip the sign\ndeveloped\nrevised\n", False), develop.stderr + revise.stderr


@pytest.mark.process("supervise.sh and git run for real: a red leaf's shell writes the committed copy over an uncommitted production file")
def test_3277_a_red_leaf_that_overwrites_an_uncommitted_production_file_with_its_committed_copy_has_it_restored(tmp_path):
    work = tmp_path / "work"
    (work / "src").mkdir(parents=True)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    prod = work / "src" / "app.py"
    prod.write_bytes(b"VALUE = 1\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    prod.write_bytes(b"VALUE = 2\n")

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red-1", "sh", "-c", 'git show HEAD:src/app.py > src/app.py'],
                         cwd=work, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_ISSUE": "3277", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"})

    assert (ran.returncode, prod.read_bytes()) == (0, b"VALUE = 2\n"), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a red leaf overwrites a production file and edits a test file, then a refactor leaf overwrites the production file")
def test_3277_a_red_leafs_production_overwrite_alone_is_restored_not_its_test_edit_nor_an_untouched_file_nor_a_refactor_leafs_change(tmp_path):
    work = tmp_path / "work"
    (work / "src").mkdir(parents=True)
    (work / "tests").mkdir()
    (work / ".tdd").mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    prod = work / "src" / "app.py"
    untouched = work / "src" / "util.py"
    case = work / "tests" / "test_app.py"
    prod.write_bytes(b"VALUE = 1\n")
    untouched.write_bytes(b"UTIL = 1\n")
    case.write_bytes(b"def test_a(): pass\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    prod.write_bytes(b"VALUE = 2\n")
    untouched.write_bytes(b"UTIL = 2\n")
    case.write_bytes(b"def test_a(): assert False\n")
    env = {"VERI_HOME": os.environ["VERI_HOME"],
           "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
           "VERI_POLL": "0.05", "VERI_ISSUE": "3277", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"}

    red = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red-1", "sh", "-c",
                          "git show HEAD:src/app.py > src/app.py; echo 'def test_b(): pass' > tests/test_app.py"],
                         cwd=work, capture_output=True, text=True, env=env)
    after_red = (prod.read_bytes(), case.read_bytes(), untouched.read_bytes())
    refactor = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-refactor-1", "sh", "-c", "git show HEAD:src/app.py > src/app.py"],
                              cwd=work, capture_output=True, text=True, env=env)
    restored = [line for line in (work / ".tdd" / "events.jsonl").read_text().splitlines() if "production-file-restored" in line]

    assert (red.returncode, after_red, refactor.returncode, prod.read_bytes(),
            [("src/app.py" in line, "src/util.py" in line, "tests/test_app.py" in line) for line in restored]) == (
        0, (b"VALUE = 2\n", b"def test_b(): pass\n", b"UTIL = 2\n"), 0, b"VALUE = 1\n", [(True, False, False)]), red.stderr + refactor.stderr


@pytest.mark.process("supervise.sh and git run for real: a red leaf's shell deletes an uncommitted production file")
def test_3298_a_red_leaf_that_deletes_an_uncommitted_production_file_has_it_restored_and_the_supervisor_exits_with_the_leafs_code(tmp_path):
    work = tmp_path / "work"
    (work / "src").mkdir(parents=True)
    (work / ".tdd").mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    prod = work / "src" / "app.py"
    prod.write_bytes(b"VALUE = 1\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    prod.write_bytes(b"VALUE = 2\n")

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red-1", "sh", "-c", "rm src/app.py; exit 1"],
                         cwd=work, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_ISSUE": "3298", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    events = work / ".tdd" / "events.jsonl"
    restored = [line for line in events.read_text().splitlines() if "production-file-restored" in line] if events.exists() else []

    assert (ran.returncode, prod.read_bytes() if prod.exists() else None, ["src/app.py" in line for line in restored]) == (
        1, b"VALUE = 2\n", [True]), ran.stderr


@pytest.mark.process("supervise.sh and git run for real: a red leaf edits one uncommitted production file and leaves a clean tracked one alone")
def test_3298_a_clean_tracked_production_file_a_red_leaf_does_not_touch_stays_byte_identical_with_no_restore_event(tmp_path):
    work = tmp_path / "work"
    (work / "src").mkdir(parents=True)
    (work / ".tdd").mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "init", "-q"], cwd=work, check=True)
    prod = work / "src" / "app.py"
    clean = work / "src" / "clean.py"
    prod.write_bytes(b"VALUE = 1\n")
    clean.write_bytes(b"CLEAN = 1\n")
    subprocess.run(git + ["add", "."], cwd=work, check=True)
    subprocess.run(git + ["commit", "-q", "-m", "base"], cwd=work, check=True)
    prod.write_bytes(b"VALUE = 2\n")
    os.utime(clean, (1_000_000_000, 1_000_000_000))
    before = clean.stat().st_mtime_ns

    ran = subprocess.run([str(SCRIPTS / "supervise.sh"), "develop-red-1", "sh", "-c", "git show HEAD:src/app.py > src/app.py"],
                         cwd=work, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_STUCK_RETRIES": "0",
                              "VERI_POLL": "0.05", "VERI_ISSUE": "3298", "VERI_STEP": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    restored = [line for line in (work / ".tdd" / "events.jsonl").read_text().splitlines() if "production-file-restored" in line]

    assert (ran.returncode, clean.read_bytes(), clean.stat().st_mtime_ns, ["src/app.py" in line for line in restored], ["clean.py" in line for line in restored]) == (
        0, b"CLEAN = 1\n", before, [True], [False]), ran.stderr
