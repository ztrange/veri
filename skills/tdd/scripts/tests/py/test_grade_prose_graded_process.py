"""Cases for grade-prose.sh that start a real process: the GRADED line a pass writes, and --owed."""
import json
import os
import re
import subprocess

import pytest

from conftest import INTERPRETER_VENV
from grade_prose_process_support import PROSE, REQUIREMENTS, SCRIPTS, STUB, rows_stub


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_full_pass_writes_one_graded_line_carrying_the_unit_its_signature_the_date_and_the_grading_events_id(tmp_path, monkeypatch):
    from veri import grade_prose

    (tmp_path / "skills" / "guide").mkdir(parents=True)
    (tmp_path / "skills" / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/unit.md"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "skills/guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    events = tmp_path / ".tdd" / "events.jsonl"
    gradings = [json.loads(line) for line in (events.read_text().splitlines() if events.exists() else [])
                if '"grading"' in line]
    graded = tmp_path / "skills" / "guide" / "GRADED"
    lines = graded.read_text().splitlines() if graded.exists() else []
    fields = lines[0].split() if len(lines) == 1 else []
    has_fields = len(fields) >= 4
    monkeypatch.chdir(tmp_path)
    expected = grade_prose.signature("REQUIREMENTS.md", "skills/guide/unit.md")
    assert [len(gradings), has_fields and fields[0], has_fields and fields[1] == expected,
            has_fields and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields[2])),
            has_fields and fields[3] == gradings[0].get("id", "") != ""] \
        == [1, "skills/guide/unit.md", True, True, True], lines


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_pass_replaces_any_earlier_graded_line_for_the_same_unit_and_leaves_other_units_lines_as_they_were(tmp_path):
    (tmp_path / "skills" / "guide").mkdir(parents=True)
    (tmp_path / "skills" / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/unit.md"))
    other = "skills/guide/other.md " + "b" * 64 + " 2026-01-02 deadbeef"
    old = "skills/guide/unit.md " + "a" * 64 + " 2026-01-01 cafef00d"
    graded = tmp_path / "skills" / "guide" / "GRADED"
    graded.write_text(other + "\n" + old + "\n")
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "skills/guide/unit.md"], cwd=tmp_path,
                   capture_output=True, text=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    lines = graded.read_text().splitlines()
    mine = [line for line in lines if line.startswith("skills/guide/unit.md ")]
    assert [lines.count(other), len(mine), old in lines, len(lines)] == [1, 1, False, 2], lines


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_reject_and_an_exit_2_leave_graded_byte_identical(tmp_path):
    (tmp_path / "skills" / "guide").mkdir(parents=True)
    (tmp_path / "skills" / "guide" / "unit.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/unit.md"))
    graded = tmp_path / "skills" / "guide" / "GRADED"
    before = "skills/guide/other.md " + "b" * 64 + " 2026-01-02 deadbeef\nskills/guide/unit.md " + "a" * 64 + " 2026-01-01 cafef00d\n"
    graded.write_text(before)
    record = tmp_path / "record.txt"
    replies = {"reject": rows_stub({"A2": "hums"}),
               "no verdict": STUB.replace("BEGIN GRADES\\nA1: PASS - ok\\nA2: PASS - ok\\nVERDICT: PASS\\nEND GRADES", "looks fine")}
    seen = {}
    for name, body in replies.items():
        claude = tmp_path / "claude"
        claude.write_text(body)
        claude.chmod(0o755)
        done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "REQUIREMENTS.md", "skills/guide/unit.md"], cwd=tmp_path,
                              capture_output=True, text=True,
                              env={"VERI_HOME": os.environ["VERI_HOME"],
                                   "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                                   "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})
        seen[name] = (done.returncode, graded.read_text() == before)

    assert seen == {"reject": (1, True), "no verdict": (2, True)}, seen


@pytest.mark.process("grade-prose.sh --owed launching a stub claude through supervise.sh")
def test_grade_prose_owed_grades_exactly_the_non_orphan_units_prose_owed_prints_and_no_others(tmp_path):
    skill = tmp_path / "skills" / "guide"
    skill.mkdir(parents=True)
    for name in ("one", "two"):
        (skill / (name + ".md")).write_text(PROSE)
    (skill / "GRADED").write_text("skills/guide/gone.md %s 2026-01-01 abc\n" % ("0" * 64))
    (tmp_path / "REQUIREMENTS.md").write_text(
        REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/one.md") + "\n"
        + REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/two.md"))
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace('{ printf \'%s\\n\' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"',
                                   '{ printf \'%s\\n\' "$@"; cat; } >> "$VERI_TEST_STUB_RECORD"'))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--owed"], cwd=tmp_path, capture_output=True,
                   env={"VERI_HOME": os.environ["VERI_HOME"],
                        "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                        "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert re.findall(r"^Unit: (\S+)$", received, re.M) == ["skills/guide/one.md", "skills/guide/two.md"], received


@pytest.mark.process("grade-prose.sh --owed launching a stub claude through supervise.sh")
def test_grade_prose_owed_grades_the_owed_unit_and_neither_the_unit_whose_signature_is_current_nor_the_orphan_1725(
        tmp_path, monkeypatch):
    from veri import grade_prose

    skill = tmp_path / "skills" / "guide"
    skill.mkdir(parents=True)
    for name in ("owed", "current"):
        (skill / (name + ".md")).write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(
        REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/owed.md") + "\n"
        + REQUIREMENTS.replace("## guide/unit.md", "## skills/guide/current.md"))
    monkeypatch.chdir(tmp_path)
    current = grade_prose.signature("REQUIREMENTS.md", "skills/guide/current.md")
    (skill / "GRADED").write_text("skills/guide/current.md %s 2026-01-01 g1\nskills/guide/gone.md %s 2026-01-01 g2\n"
                                  % (current, current))
    claude = tmp_path / "claude"
    claude.write_text(STUB.replace('{ printf \'%s\\n\' "$@"; cat; } > "$VERI_TEST_STUB_RECORD"',
                                   '{ printf \'%s\\n\' "$@"; cat; } >> "$VERI_TEST_STUB_RECORD"'))
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    ran = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "--owed"], cwd=tmp_path, capture_output=True, text=True,
                         env={"VERI_HOME": os.environ["VERI_HOME"],
                              "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                              "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    received = record.read_text() if record.exists() else ""
    assert (ran.returncode, re.findall(r"^Unit: (\S+)$", received, re.M)) == (0, ["skills/guide/owed.md"]), ran.stderr


@pytest.mark.process("grade-prose.sh launching a stub claude through supervise.sh")
def test_a_pass_on_a_root_unit_listed_in_the_root_requirements_writes_its_signature_into_the_root_graded(tmp_path, monkeypatch):
    from veri import grade_prose

    (tmp_path / "CLAUDE.md").write_text(PROSE)
    (tmp_path / "REQUIREMENTS.md").write_text(REQUIREMENTS.replace("## guide/unit.md", "## CLAUDE.md"))
    claude = tmp_path / "claude"
    claude.write_text(STUB)
    claude.chmod(0o755)
    record = tmp_path / "record.txt"

    done = subprocess.run([str(SCRIPTS / "grade-prose.sh"), "./REQUIREMENTS.md", "CLAUDE.md"], cwd=tmp_path,
                          capture_output=True, text=True,
                          env={"VERI_HOME": os.environ["VERI_HOME"],
                               "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(tmp_path), "VERI_VENV": INTERPRETER_VENV,
                               "CLAUDE_BIN": str(claude), "VERI_TEST_STUB_RECORD": str(record)})

    graded = tmp_path / "GRADED"
    lines = graded.read_text().splitlines() if graded.exists() else []
    fields = lines[0].split() if len(lines) == 1 else []
    monkeypatch.chdir(tmp_path)
    expected = grade_prose.signature("./REQUIREMENTS.md", "CLAUDE.md")
    assert [done.returncode, len(fields) >= 4 and fields[0], len(fields) >= 4 and fields[1] == expected] \
        == [0, "CLAUDE.md", True], (done.stderr, lines)
