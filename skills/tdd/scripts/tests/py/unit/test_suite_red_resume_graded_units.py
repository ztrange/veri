"""In-process cases for the insert verb of veri/suite_red_resume.py when a red names a graded unit."""
import importlib
import json


def test_insert_adds_no_suite_repair_step_when_the_red_is_only_a_stale_grade_of_the_unit_the_first_unchecked_skill_edit_step_names_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ regrade `{unit}` against SC48\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert (code, ledger.read_text()) == (0, text)


def test_insert_still_adds_the_suite_repair_step_before_the_skill_edit_step_when_a_branch_red_suite_is_red_for_another_reason_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    skill_edit = f"- [ ] ⟦skill-edit⟧ regrade `{unit}` against SC48"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{skill_edit}\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:2] == [step, skill_edit]


def test_insert_still_adds_the_suite_repair_step_when_the_stale_graded_unit_has_no_pending_skill_edit_step_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [x] ⟦skill-edit⟧ regrade `{unit}` against SC48\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_prd_016_short_names.py ⟦suite-repair⟧ ⟦criterion 3⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][0] == step


def test_insert_still_adds_the_suite_repair_step_when_the_first_unchecked_skill_edit_step_names_a_different_unit_3004(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    stale = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", stale)], []))
    ledger = tmp_path / "issue-7.md"
    skill_edit = "- [ ] ⟦skill-edit⟧ regrade `skills/tdd/RESUME.md` against RS28"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{skill_edit}\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_prd_016_short_names.py ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:2] == [step, skill_edit]


def test_insert_with_a_red_naming_a_case_no_graded_unit_pins_alongside_cases_that_do_adds_the_suite_repair_step_and_no_skill_edit_step_3009(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py — FAIL SCRIPTS.md synopsis\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py — FAIL SCRIPTS.md synopsis; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧ ⟦criterion 1⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")] == [step]
    assert "⟦skill-edit⟧" not in ledger.read_text()


def test_insert_with_a_red_whose_every_case_pins_one_graded_unit_adds_one_skill_edit_step_naming_it_and_no_suite_repair_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {unit} synopsis\ntest_prd_016_short_names.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    unchecked = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0
    assert len(unchecked) == 1 and "⟦skill-edit⟧" in unchecked[0] and f"`{unit}`" in unchecked[0]
    assert "⟦suite-repair⟧" not in ledger.read_text()


def test_insert_with_a_red_pinned_by_two_listed_units_at_once_adds_one_skill_edit_step_naming_one_of_them_and_no_suite_repair_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SCRIPTS.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {units[0]} and {units[1]} agree\ntest_prd_016_short_names.py — FAIL {units[0]} and {units[1]} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    unchecked = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0
    assert len(unchecked) == 1 and "⟦skill-edit⟧" in unchecked[0]
    assert any(f"`{u}`" in unchecked[0] for u in units)
    assert "⟦suite-repair⟧" not in ledger.read_text()


def test_insert_with_graded_reds_where_only_one_names_the_stale_unit_adds_the_suite_repair_step_and_no_skill_edit_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {unit} synopsis\ntest_prd_016_short_names.py — FAIL some other reason\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    unchecked = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0
    assert len(unchecked) == 1 and "⟦suite-repair⟧" in unchecked[0]
    assert "⟦skill-edit⟧" not in ledger.read_text()


def test_insert_after_a_done_repair_skill_edit_step_with_a_red_naming_a_case_no_graded_unit_pins_exits_1_and_adds_no_suite_repair_step_3009(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure by editing `skills/tdd/SCRIPTS.md`: test_prd_015_prose_signed.py — FAIL synopsis ⟦skill-edit⟧\n"
    )
    before = ledger.read_text()
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_unrelated_parser.py — FAIL parser broke\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 1
    assert "⟦suite-repair⟧" not in ledger.read_text()
    assert ledger.read_text() == before


def test_insert_after_a_done_repair_skill_edit_step_with_a_second_red_pinning_that_same_graded_unit_exits_1_and_adds_no_second_skill_edit_step_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        f"- [x] fix the full-suite failure by editing `{unit}`: test_prd_015_prose_signed.py — FAIL {unit} synopsis ⟦skill-edit⟧\n"
    )
    before = ledger.read_text()
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_016_short_names.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 1
    assert ledger.read_text().count("⟦skill-edit⟧") == 1
    assert ledger.read_text() == before


def test_insert_appends_a_step_that_ledger_steps_has_mark_skill_edit_finds_so_graded_changed_does_not_bail_it_3009(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL {unit} synopsis\n")

    run_cli(module, ["insert", str(ledger), str(branch)])
    steps = importlib.import_module("veri.ledger_steps")
    monkeypatch.setattr(steps, "read_ledger_stdin", lambda: ledger.read_text())
    code, _, _ = run_cli(steps, ["has-mark", "skill-edit"])

    assert code == 0


def test_insert_with_a_red_from_suites_outside_the_grade_suites_naming_one_listed_unit_adds_a_skill_edit_step_and_a_red_naming_none_keeps_the_suite_repair_step_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    named = tmp_path / "issue-7.md"
    named.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    unnamed = tmp_path / "issue-8.md"
    unnamed.write_text("# Plan for #8\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_other_a.py — FAIL `{unit}` synopsis\ntest_other_b.py — FAIL {unit} name\n")
    stray = tmp_path / "stray-red"
    stray.write_text(f"test_other_a.py — FAIL {unit} synopsis\ntest_other_b.py — FAIL parser broke\n")

    named_code, _, _ = run_cli(module, ["insert", str(named), str(branch)])
    unnamed_code, _, _ = run_cli(module, ["insert", str(unnamed), str(stray)])

    named_steps = [line for line in named.read_text().split("\n") if line.startswith("- [ ]")]
    unnamed_steps = [line for line in unnamed.read_text().split("\n") if line.startswith("- [ ]")]
    assert named_code == 0 and len(named_steps) == 1
    assert named_steps[0].startswith(f"- [ ] fix the full-suite failure by editing `{unit}`: ")
    assert "⟦skill-edit⟧" in named_steps[0] and "⟦suite-repair⟧" not in named.read_text()
    assert unnamed_code == 0 and len(unnamed_steps) == 1 and "⟦suite-repair⟧" in unnamed_steps[0]
    assert "⟦skill-edit⟧" not in unnamed.read_text()


def test_insert_with_reds_outside_the_grade_suites_naming_two_different_listed_units_across_the_reds_adds_the_suite_repair_step_and_no_skill_edit_step_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SCRIPTS.md", "skills/tdd/SKILL.md"]
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: units)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "suite-red"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_other_a.py — FAIL `{units[0]}` synopsis\ntest_other_b.py — FAIL {units[1]} sentence\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1 and "⟦suite-repair⟧" in steps[0]
    assert "⟦skill-edit⟧" not in ledger.read_text()


def test_insert_with_reds_outside_the_grade_suites_all_naming_one_listed_unit_while_the_first_unchecked_step_is_a_skill_edit_step_naming_it_adds_no_step_and_leaves_the_ledger_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] fix the full-suite failure by editing `{unit}`: test_other_a.py — FAIL {unit} synopsis ⟦skill-edit⟧\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_other_a.py — FAIL `{unit}` synopsis\ntest_other_b.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text


def test_insert_with_reds_outside_the_grade_suites_not_naming_the_listed_unit_of_the_first_unchecked_skill_edit_step_adds_the_suite_repair_step_before_it_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    ledger = tmp_path / "issue-7.md"
    skill_edit = f"- [ ] fix the full-suite failure by editing `{unit}`: test_older.py — FAIL {unit} synopsis ⟦skill-edit⟧"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{skill_edit}\n- [ ] c ⟦criterion 3⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_other_a.py — FAIL parser broke\ntest_other_b.py — FAIL lexer broke\n")
    step = "- [ ] fix the full-suite failure: test_other_a.py — FAIL parser broke; test_other_b.py — FAIL lexer broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:2] == [step, skill_edit]


def test_insert_with_a_red_mixing_a_grade_suite_with_an_outside_suite_both_naming_one_listed_unit_adds_the_suite_repair_step_and_no_skill_edit_step_3107(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [unit])
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"test_prd_015_prose_signed.py — FAIL `{unit}` synopsis\ntest_other_b.py — FAIL {unit} name\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    steps = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(steps) == 1 and "⟦suite-repair⟧" in steps[0]
    assert "⟦skill-edit⟧" not in ledger.read_text().replace("⟦suite-repair⟧", "")
