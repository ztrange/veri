"""run_line.run_lines: its `changed` command run for real by `sh`."""
import importlib
import shlex
import subprocess

import pytest

from stub_script import write_stub


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_skips_a_path_no_runner_owns_and_says_so_on_its_last_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "PASS $1";; *) echo "no runner owns $1" >&2; exit 2;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 0, ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert "docs/audits/look.spec.ts" in last and "skipped" in last and "no runner owns" in last, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_keeps_exit_2_for_a_path_refused_for_another_reason(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "PASS $1";; *) echo "cannot load $1" >&2; exit 2;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    assert ran.stdout.splitlines() == ["cannot load docs/audits/look.spec.ts", "PASS src/a.test.ts"], ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_keeps_exit_1_for_a_failing_suite_that_prints_the_no_runner_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "PASS $1";; *) echo "no runner owns $1" >&2; exit 1;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_exits_1_for_a_failing_suite_beside_a_path_no_runner_owns(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "FAIL $1"; exit 1;; *) echo "no runner owns $1" >&2; exit 2;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout
    assert ran.stdout.splitlines()[-2:] == ["FAIL src/a.test.ts",
                                            "skipped, no runner owns: docs/audits/look.spec.ts"], ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_with_no_path_any_runner_owns_answers_as_no_result(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh", 'echo "no runner owns $1" >&2; exit 2\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts scripts/old.spec.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert "no result" in last and "no path had a runner" in last, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_keeps_exit_2_of_a_quiet_command_that_refuses_no_path_as_unowned(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh", 'echo "cannot load $*" >&2; exit 2\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    assert "cannot load docs/audits/look.spec.ts src/a.test.ts" in ran.stdout, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_keeps_exit_1_of_a_quiet_command_that_prints_the_no_runner_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh",
               'case "$*" in *docs/*) echo "no runner owns docs/audits/look.spec.ts" >&2; exit 1;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_skips_every_path_a_quiet_command_refuses_one_at_a_time_as_unowned(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh",
               'for f; do case $f in src/*) ;; *) echo "no runner owns $f" >&2; exit 2;; esac; done\n'
               'for f; do echo "PASS $f"; done\n')
    run_line = importlib.import_module("veri.run_line")
    changed = run_line.run_lines(str(tmp_path))[0].decode()
    paths = "docs/audits/look.spec.ts scripts/old.spec.ts src/a.test.ts"

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", paths)],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 0, ran.stdout
    assert "PASS src/a.test.ts" in ran.stdout.splitlines(), ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert all(part in last for part in ("docs/audits/look.spec.ts", "scripts/old.spec.ts", "skipped",
                                         "no runner owns")), ran.stdout
    prefix = run_line.quiet_prefix(str(tmp_path))
    assert shlex.split(changed)[:len(prefix)] == prefix, changed


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_exits_1_for_a_failing_suite_beside_a_path_a_quiet_command_refuses_as_unowned(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh",
               'for f; do case $f in src/*) ;; *) echo "no runner owns $f" >&2; exit 2;; esac; done\n'
               'for f; do echo "FAIL $f"; done; exit 1\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout
    assert "FAIL src/a.test.ts" in ran.stdout.splitlines(), ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_with_no_path_a_quiet_command_owns_answers_as_no_result(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh", 'for f; do echo "no runner owns $f" >&2; exit 2; done\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts scripts/old.spec.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert "no result" in last and "no path had a runner" in last, ran.stdout
