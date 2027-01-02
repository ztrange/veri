"""In-process cases for veri/skill_edit_step.py: what a refused or failed attempt puts back."""
import importlib
import subprocess

import pytest
from skill_edit_step_support import UNIT_TEXT, make_skill_edit


@pytest.fixture
def skill_edit(tmp_path, monkeypatch):
    return make_skill_edit(tmp_path, monkeypatch)


def test_a_guard_rejected_attempts_edits_to_the_unit_are_reset_before_the_next_author_attempt_1959(tmp_path, skill_edit, run_cli):
    unit = tmp_path / "unit.md"
    seen = []

    def author(*a):
        seen.append(unit.read_text())
        unit.write_text("Edited by attempt %d.\n" % len(seen))
        return 0

    def guard(unit, base, pins):
        return ["stray.md"] if seen else []

    skill_edit_step = skill_edit(author=author, guard=guard).step

    run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "2"})

    assert seen == ["The widget is painted a deep blue.\n"] * 2, seen


def test_the_author_prompt_names_every_pin_file_and_tells_it_to_update_the_checksum_or_verbatim_pins_there_2232(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    prompts = []

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0].endswith("supervise.sh"):
            prompts.append(open(cmd[3]).read())
        return 0, "abc1234\n", ""

    skill_edit_step = skill_edit(grade=lambda *a: next(grades), author=None, run=None,
                                 guard=lambda unit, base, pins: []).step
    monkeypatch.setattr(importlib.import_module("veri.grader_leaf"), "modern_python_dir", lambda: "")
    fake = fake_processes.answers({"": run})
    for pins in (["tests/test_alpha.py", "tests/test_beta.py"], []):
        grades = iter([(1, "A1: FAIL - no\n"), (0, "")])
        run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md", *pins])

    with_pins, without = prompts
    assert (all(p in with_pins for p in ["tests/test_alpha.py", "tests/test_beta.py", "checksum", "verbatim"]),
            "tests/test_" in without) == (True, False), (with_pins, without)


def test_a_rejected_attempts_edits_to_a_pin_file_are_reset_with_the_unit_so_the_committed_pin_matches_the_committed_unit_2232(tmp_path, skill_edit, run_cli):
    committed = []
    attempts = iter([
        lambda: ((tmp_path / "unit.md").write_text("The widget is red.\n"),
                 (tmp_path / "pin.py").write_text("PINNED = 'The widget is red.'\n")),
        lambda: (tmp_path / "unit.md").write_text((tmp_path / "unit.md").read_text() + "It hums.\n"),
    ])

    def run(cmd, **kw):
        if cmd[:2] == ["git", "commit"]:
            committed.append(((tmp_path / "unit.md").read_text(), (tmp_path / "pin.py").read_text()))
        return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

    skill_edit_step = skill_edit(
        unit="The widget is blue.\n",
        listing="## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget hums. | because |\n",
        grade=[(1, "A1: FAIL - silent\n"), (1, "A1: FAIL - red is wrong\n"), (0, "")],
        author=lambda *a: next(attempts)() and 0, run=run, guard=lambda unit, base, pins: []).step
    (tmp_path / "pin.py").write_text("PINNED = 'The widget is blue.'\n")

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md", "pin.py"])

    assert (code, committed) == (0, [("The widget is blue.\nIt hums.\n", "PINNED = 'The widget is blue.'\n")]), (code, err)


HUMS_LISTING = "## unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A1 | The widget hums. | because |\n"


def test_a_refused_attempts_edit_to_a_file_the_guard_names_is_restored_so_the_next_attempt_is_accepted_with_the_file_unchanged_2281(tmp_path, skill_edit, run_cli):
    attempts = iter([
        lambda: ((tmp_path / "unit.md").write_text("The widget hums.\n"),
                 (tmp_path / "stray_test.py").write_text("EDITED = 1\n")),
        lambda: (tmp_path / "unit.md").write_text("The widget hums.\n"),
    ])
    guarded = []

    def guard(unit, base, pins):
        guarded.append([unit, base, *pins])
        return ["stray_test.py"] if len(guarded) == 2 else []

    skill_edit_step = skill_edit(unit="The widget is blue.\n", listing=HUMS_LISTING,
                                 grade=[(1, "A1: FAIL - silent\n"), (0, "")],
                                 author=lambda *a: next(attempts)() and 0, guard=guard).step
    (tmp_path / "stray_test.py").write_text("ORIGINAL = 1\n")

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, (tmp_path / "stray_test.py").read_text()) == (0, "ORIGINAL = 1\n"), (code, err)


def test_exhausted_author_attempts_exit_1_with_the_tree_as_before_the_run_requirements_list_included_2281(tmp_path, skill_edit, run_cli):
    authored = []

    def author(*a):
        authored.append(a)
        (tmp_path / "unit.md").write_text("The widget hums.\n")
        (tmp_path / "stray_test.py").write_text("EDITED = 1\n")
        return 0

    def guard(unit, base, pins):
        return ["stray_test.py"] if authored else []

    skill_edit_step = skill_edit(
        unit="The widget is blue.\n", listing=HUMS_LISTING,
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
        "| A2 | The widget glows. | light |\n",
        grade=(1, "A2: FAIL - dark\n"), author=author, guard=guard).step
    (tmp_path / "stray_test.py").write_text("ORIGINAL = 1\n")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    after = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert (code, after) == (1, before), (code, err)


def test_a_guard_refusal_never_deletes_a_tdd_file_the_guard_names_that_it_holds_no_snapshot_for_2281(tmp_path, skill_edit, run_cli):
    def guard(unit, base, pins):
        return [".tdd/issue-9-added.md", ".tdd/issue-9.md"] if case.launched else []

    case = skill_edit(unit="The widget is blue.\n", listing=HUMS_LISTING,
                      grade=(1, "A1: FAIL - silent\n"), guard=guard)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-9-added.md").write_text("an untracked added ledger\n")
    (tmp_path / ".tdd" / "issue-9.md").write_text("a dirty ledger\n")
    before = {p.name: p.read_bytes() for p in (tmp_path / ".tdd").iterdir()}

    run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "1"})

    after = {p.name: p.read_bytes() for p in (tmp_path / ".tdd").iterdir()}
    assert (after, len(case.launched)) == (before, 1), after


def test_a_guard_refusal_removes_a_new_file_the_author_created_and_the_guard_named_beside_a_surviving_tdd_file_2281(tmp_path, skill_edit, run_cli):
    authored = []

    def author(*a):
        (tmp_path / "stray.py").write_text("NEW = 1\n")
        authored.append((tmp_path / "stray.py").exists())
        return 0

    def guard(unit, base, pins):
        return ["stray.py", ".tdd/issue-9.md"] if authored else []

    skill_edit_step = skill_edit(unit="The widget is blue.\n", listing=HUMS_LISTING,
                                 grade=(1, "A1: FAIL - silent\n"), author=author, guard=guard).step
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-9.md").write_text("a dirty ledger\n")

    run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "1"})

    left = (authored, (tmp_path / "stray.py").exists(), (tmp_path / ".tdd" / "issue-9.md").read_text())
    assert left == ([True], False, "a dirty ledger\n")


def test_a_guard_refusal_leaves_a_pre_existing_untracked_symlink_the_guard_names_and_still_removes_a_new_file_2281(tmp_path, skill_edit, run_cli):
    authored = []

    def author(*a):
        (tmp_path / "stray.py").write_text("NEW = 1\n")
        authored.append((tmp_path / "stray.py").exists())
        return 0

    def guard(unit, base, pins):
        return ["link", "stray.py"] if authored else []

    skill_edit_step = skill_edit(unit="The widget is blue.\n", listing=HUMS_LISTING,
                                 grade=(1, "A1: FAIL - silent\n"), author=author, guard=guard).step
    (tmp_path / "target").mkdir()
    (tmp_path / "link").symlink_to("target", target_is_directory=True)

    run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "1"})

    left = (authored, (tmp_path / "link").is_symlink(), (tmp_path / "stray.py").exists())
    assert left == ([True], True, False)


def test_a_pass_on_the_unchanged_text_of_a_unit_with_a_recorded_reject_signs_nothing_in_graded_without_an_author_changing_it_2121(tmp_path, monkeypatch, skill_edit, run_cli, fake_processes):
    case = skill_edit(grade=None, run=None, guard=lambda unit, base, pins: [])
    skill_edit_step = case.step
    grade_prose = importlib.import_module("veri.grade_prose")
    (tmp_path / "skills" / "tdd" / "scripts").mkdir(parents=True)
    (tmp_path / "skills" / "tdd" / "grader.conf").write_text("model=sonnet-4\n")
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(grade_prose, "SCRIPTS", str(tmp_path / "skills" / "tdd" / "scripts"))
    sig = grade_prose.signature("REQUIREMENTS.md", "unit.md")
    (tmp_path / ".tdd" / "grade-prose-rejected").write_text("unit.md %s 2026-10-22 earlier\n" % sig)

    def run(line, **kw):
        cmd = fake.argvs[-1]
        if cmd[0] == "git":
            return 0, "abc1234\n", ""
        (tmp_path / ".tdd" / "grade-prose.log").write_text(
            '{"type":"result","subtype":"success","is_error":false,"result":'
            '"BEGIN GRADES\\nA1: PASS - blue\\nVERDICT: PASS\\nEND GRADES"}\n')
        return 0, "", ""

    monkeypatch.setenv("PATH", "")
    fake = fake_processes.answers({"": run})

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"],
                             env={"VERI_SKILL_EDIT_BUDGET": "1"})

    authors = case.launched
    assert (len(authors), (tmp_path / "GRADED").exists()) == (1, False), (code, out, err, authors)


A2_ISSUE = ("## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
            "| A2 | The widget glows. | light |\n")


def test_an_author_leaf_failing_exits_2_leaving_the_list_the_unit_and_graded_byte_identical_2576(tmp_path, skill_edit, run_cli):
    def grade(path, unit):
        (tmp_path / "GRADED").write_text("new signature\n")
        return 1, "A2: FAIL - dark\n"

    def author(*a):
        (tmp_path / "unit.md").write_text("The widget glows.\n")
        return 2

    skill_edit_step = skill_edit(issue=A2_ISSUE, grade=grade, author=author,
                                 guard=lambda unit, base, pins: []).step
    (tmp_path / "GRADED").write_text("old signature\n")
    names = ["unit.md", "GRADED", "REQUIREMENTS.md"]
    before = {n: (tmp_path / n).read_bytes() for n in names}

    code, out, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    after = {n: (tmp_path / n).read_bytes() for n in names}
    assert (code, after) == (2, before), (code, err, after)


def test_a_grader_answering_no_verdict_exits_2_leaving_the_list_the_unit_and_graded_byte_identical_2576(tmp_path, skill_edit, run_cli):
    def grade(path, unit):
        (tmp_path / "GRADED").write_text("new signature\n")
        return 2, "no verdict\n"

    case = skill_edit(issue=A2_ISSUE, grade=grade)
    (tmp_path / "GRADED").write_text("old signature\n")
    names = ["unit.md", "GRADED", "REQUIREMENTS.md"]
    before = {n: (tmp_path / n).read_bytes() for n in names}

    code, out, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    authors = case.launched
    after = {n: (tmp_path / n).read_bytes() for n in names}
    assert (code, after, authors) == (2, before, []), (code, err, after)


def test_a_stray_path_present_when_an_author_attempt_would_run_exits_2_naming_it_launching_no_author_and_leaving_unit_list_and_graded_byte_identical_4058(tmp_path, skill_edit, run_cli):
    case = skill_edit(issue=(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A<next> | The widget is round. | shape |\n"),
        grade=(1, "A2: FAIL - not round\n"), guard=lambda unit, base, pins: [".tdd/issue-3481-body.md"])
    skill_edit_step, authors = case.step, case.launched
    unit = tmp_path / "unit.md"
    listed = tmp_path / "REQUIREMENTS.md"
    graded = tmp_path / "GRADED"
    graded.write_text("unit.md oldsig 2026-01-01 id prefix\n")
    before = {p: p.read_bytes() for p in (unit, listed, graded)}

    code, _, err = run_cli(skill_edit_step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, ".tdd/issue-3481-body.md" in err, authors) == (2, True, []), (code, err, len(authors))
    assert {p: p.read_bytes() for p in (unit, listed, graded)} == before


def test_each_stray_path_found_before_an_author_attempt_is_printed_behind_the_fixed_stray_path_prefix_4839(tmp_path, skill_edit, run_cli):
    case = skill_edit(issue=(
        "## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| A<next> | The widget is round. | shape |\n"),
        grade=(1, "A2: FAIL - not round\n"), guard=lambda unit, base, pins: ["stray.txt", "sub/stray.md"])

    code, _, err = run_cli(case.step, [str(tmp_path / "issue.md"), "unit.md"])

    assert (code, err.splitlines(), case.launched) == (
        2, ["skill-edit-step.sh: stray path: stray.txt", "skill-edit-step.sh: stray path: sub/stray.md"], []), err


def test_the_issue_body_file_given_reported_changed_does_not_stop_the_step_whose_author_attempts_run_as_before_4058(tmp_path, skill_edit, run_cli):
    case = skill_edit(grade=(1, "A1: FAIL - no\n"), guard=lambda unit, base, pins: ["issue.md"])
    skill_edit_step, authors = case.step, case.launched

    code = run_cli(skill_edit_step, ["issue.md", "unit.md"], env={"VERI_SKILL_EDIT_BUDGET": "2"})[0]

    assert (code, len(authors)) == (1, 2), (code, len(authors))


@pytest.mark.parametrize("listing", [
    "## other.md\n\n| ID | Requirement | Why |\n|---|---|---|\n| B1 | Other. | o |\n",
    None,
], ids=["another_units_section", "no_list"])
def test_a_refused_added_step_on_an_unclaimed_unit_puts_back_the_requirements_list_6710(
        tmp_path, skill_edit, run_cli, listing):
    case = skill_edit(
        unit=UNIT_TEXT + "\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n",
        listing=listing,
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
              "| A9 | (dropped) | gone |\n")
    (tmp_path / "GRADED").write_text("unit.md abc123 2026-01-01 g1 t1")
    path = tmp_path / "REQUIREMENTS.md"

    code, out, err = run_cli(case.step, ["--added", "paint it", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, err) == (
        2, "added step names a unit no requirements list claims, so nothing would change: paint it\n"), out
    assert (path.read_bytes() if path.exists() else None) == (None if listing is None else listing.encode())


def test_a_refused_added_step_on_an_unclaimed_unit_puts_back_the_unit_file_6710(tmp_path, skill_edit, run_cli):
    original = UNIT_TEXT + "\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n"
    case = skill_edit(
        unit=original, listing=None,
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
              "| A9 | (dropped) | gone |\n")
    (tmp_path / "GRADED").write_text("unit.md abc123 2026-01-01 g1 t1")

    code, out, err = run_cli(case.step, ["--added", "paint it", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, err) == (
        2, "added step names a unit no requirements list claims, so nothing would change: paint it\n"), out
    assert (tmp_path / "unit.md").read_bytes() == original.encode()


def test_a_refused_added_step_on_an_unclaimed_unit_puts_back_graded_6710(tmp_path, skill_edit, run_cli):
    case = skill_edit(
        unit=UNIT_TEXT + "\n## Requirements\n\n| ID | Requirement | Why |\n|---|---|---|\n", listing=None,
        issue="## Requirements\n\n### unit.md\n\n| ID | Requirement | Why |\n|---|---|---|\n"
              "| A9 | (dropped) | gone |\n")
    original = b"unit.md abc123 2026-01-01 g1 t1"
    (tmp_path / "GRADED").write_bytes(original)

    code, out, err = run_cli(case.step, ["--added", "paint it", str(tmp_path / "issue.md"), "unit.md"])

    assert (code, err) == (
        2, "added step names a unit no requirements list claims, so nothing would change: paint it\n"), out
    assert (tmp_path / "GRADED").read_bytes() == original
