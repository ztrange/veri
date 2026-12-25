"""test-quality.sh started as a script: the shim's entry-point contract (#4119)."""
import os
import subprocess

import pytest

from conftest import SCRIPTS

SCRIPT = SCRIPTS / "test-quality.sh"


@pytest.mark.process("test-quality.sh run as a script")
def test_the_shim_records_a_finding_with_0_and_refuses_an_undefined_case_with_2(tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "test_alpha.py").write_text("def test_adds():\n    assert 1 + 1 == 2\n")

    def record(report):
        ran = subprocess.run([str(SCRIPT), "record", "9"], cwd=tmp_path, input=report, capture_output=True,
                             text=True, env=os.environ)
        return ran.returncode, (tmp_path / ".tdd" / "issue-9-test-quality").read_text()

    recorded = record("FINDING: weak-assertion | test_alpha.py::test_adds | asserts arithmetic only\n")
    refused = record("FINDING: redundant | test_alpha.py::test_gone | gone\n")

    assert (recorded, refused) == (
        (0, "weak-assertion | test_alpha.py::test_adds | asserts arithmetic only\n"),
        (2, "weak-assertion | test_alpha.py::test_adds | asserts arithmetic only\n"))


@pytest.mark.process("test-quality.sh run as a script, running the declared one-file command")
def test_record_runs_the_one_file_command_once_per_file_and_records_not_runnable_when_it_fails_6211(tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "e2e").mkdir()
    (tmp_path / "e2e" / "a.spec.ts").write_text(
        'test("saves the form", async () => {});\n'
        'test("loads the form", async () => {});\n'
        'test("shows the form", async () => {});\n'
        'test("waits for the form", async () => {});\n')
    (tmp_path / "e2e" / "b.spec.ts").write_text('test("clears the form", async () => {});\n')
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `sh one.sh "$1"`\n')
    (tmp_path / "one.sh").write_text(
        'test "$1" = e2e/a.spec.ts || exit 0\n'
        "test -e ran && exit 0\n"
        ": > ran\n"
        "exit 1\n")
    report = ("FINDING: weak-assertion | e2e/a.spec.ts::saves the form | checks only that a call was made\n"
              "FINDING: implementation-coupled | e2e/a.spec.ts::loads the form | pins the helper it calls\n"
              "FINDING: redundant | e2e/a.spec.ts::shows the form | repeats another case\n"
              "FINDING: fixed-wait | e2e/a.spec.ts::waits for the form | sleeps two seconds\n"
              "FINDING: weak-assertion | e2e/b.spec.ts::clears the form | asserts only that it ran\n")

    ran = subprocess.run([str(SCRIPT), "record", "9"], cwd=tmp_path, input=report, capture_output=True,
                         text=True, env=os.environ)

    assert (ran.returncode, (tmp_path / ".tdd" / "issue-9-test-quality").read_text()) == (0, (
        "weak-assertion | e2e/b.spec.ts::clears the form | asserts only that it ran\n"
        "redundant | e2e/a.spec.ts::shows the form | repeats another case\n"
        "fixed-wait | e2e/a.spec.ts::waits for the form | sleeps two seconds\n"
        "not-runnable | e2e/a.spec.ts::saves the form | weak-assertion: checks only that a call was made\n"
        "not-runnable | e2e/a.spec.ts::loads the form | implementation-coupled: pins the helper it calls\n"))


@pytest.mark.process("test-quality.sh run as a script, running the declared one-file command")
def test_record_keeps_each_kind_when_the_one_file_command_exits_0_on_the_file_6211(tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "e2e").mkdir()
    (tmp_path / "e2e" / "a.spec.ts").write_text(
        'test("saves the form", async () => {});\n'
        'test("loads the form", async () => {});\n')
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `sh one.sh "$1"`\n')
    (tmp_path / "one.sh").write_text('test "$1" = e2e/a.spec.ts\n')
    report = ("FINDING: weak-assertion | e2e/a.spec.ts::saves the form | checks only that a call was made\n"
              "FINDING: implementation-coupled | e2e/a.spec.ts::loads the form | pins the helper it calls\n")

    ran = subprocess.run([str(SCRIPT), "record", "9"], cwd=tmp_path, input=report, capture_output=True,
                         text=True, env=os.environ)

    assert (ran.returncode, (tmp_path / ".tdd" / "issue-9-test-quality").read_text()) == (0, (
        "weak-assertion | e2e/a.spec.ts::saves the form | checks only that a call was made\n"
        "implementation-coupled | e2e/a.spec.ts::loads the form | pins the helper it calls\n"))
