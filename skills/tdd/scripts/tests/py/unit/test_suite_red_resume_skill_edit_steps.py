"""In-process cases for the insert verb of veri/suite_red_resume.py beside pending or ticked skill-edit steps."""
import importlib
import json


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_the_one_stale_graded_unit_is_named_by_the_first_unchecked_skill_edit_step_3306(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SUITE-REPAIR.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{unit}`\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text


def test_insert_still_adds_the_suite_repair_step_before_two_pending_skill_edit_steps_when_a_branch_red_suite_beside_the_graded_ones_is_red_for_another_reason_3306(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    first = f"- [ ] ⟦skill-edit⟧ sign `{units[0]}`"
    second = f"- [ ] ⟦skill-edit⟧ sign `{units[1]}`"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{first}\n{second}\n- [ ] c ⟦criterion 3⟧\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_016_short_names.py\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_016_short_names.py; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")][:3] == [step, first, second]


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_two_consecutive_pending_skill_edit_steps_together_name_the_two_stale_graded_units_3306(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n- [ ] c ⟦criterion 3⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text


def test_insert_still_adds_the_suite_repair_step_before_the_first_of_two_separated_pending_skill_edit_steps_when_a_branch_red_suite_is_red_for_another_reason_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    first = f"- [ ] ⟦skill-edit⟧ sign `{units[0]}`"
    middle = "- [ ] b ⟦criterion 2⟧"
    second = f"- [ ] ⟦skill-edit⟧ sign `{units[1]}`"
    ledger.write_text(f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n{first}\n{middle}\n{second}\n")
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py\ntest_unrelated_parser.py — FAIL parser broke\n")
    step = "- [ ] fix the full-suite failure: test_prd_015_prose_signed.py; test_prd_016_short_names.py; test_unrelated_parser.py — FAIL parser broke ⟦suite-repair⟧"

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")] == [step, first, middle, second]


def test_insert_adds_no_step_and_exits_2_naming_both_skill_edit_steps_and_reorder_ledger_steps_when_a_plain_step_separates_the_two_stale_graded_units_steps_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] b ⟦criterion 2⟧\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))
    assert code == 2
    lines = err.strip().splitlines()
    assert len(lines) == 1
    assert all(unit in lines[0] for unit in units)
    assert "reorder-ledger-steps.sh" in lines[0]


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_two_adjacent_pending_skill_edit_steps_together_explain_a_red_of_both_stale_graded_suites_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n- [ ] b ⟦criterion 2⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))


def test_rebased_tip_returns_insert_exit_2_unchanged_and_writes_no_rebase_lease_when_a_plain_step_separates_the_two_stale_graded_units_steps_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] b ⟦criterion 2⟧\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\ntest_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, err = run_cli(module, ["rebased-tip", str(ledger), str(branch), "abc1234"])

    assert code == 2
    assert "reorder-ledger-steps.sh" in err
    assert ledger.read_text() == text
    assert not (tmp_path / "rebase-lease").exists()


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_the_branch_red_lists_the_stale_graded_suites_by_full_path_and_two_adjacent_skill_edit_steps_sign_their_units_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    units = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in units], []))
    ledger = tmp_path / "issue-7.md"
    text = f"# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n- [ ] ⟦skill-edit⟧ sign `{units[0]}`\n- [ ] ⟦skill-edit⟧ sign `{units[1]}`\n- [ ] b ⟦criterion 2⟧\n"
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py\nskills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0
    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))


def test_insert_leaves_the_ledger_untouched_and_exits_0_when_the_red_is_the_stale_graded_suites_plus_the_scripts_md_rows_suite_and_pending_skill_edit_steps_cover_all_three_units_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    graded = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in graded], []))
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [])
    ledger = tmp_path / "issue-7.md"
    text = (
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        f"- [ ] ⟦skill-edit⟧ sign `{graded[0]}`\n"
        f"- [ ] ⟦skill-edit⟧ sign `{graded[1]}`\n"
        "- [ ] ⟦skill-edit⟧ add the SC99 row to `skills/tdd/SCRIPTS.md`\n"
        "- [ ] b ⟦criterion 2⟧\n"
    )
    ledger.write_text(text)
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(
        "skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_scripts_md_rows.py — FAIL no SC99 row\n"
    )

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0, err
    assert ledger.read_text() == text
    assert not list(tmp_path.glob("*-added.md"))


def test_insert_adds_the_repair_step_for_a_scripts_md_rows_red_only_when_no_pending_skill_edit_step_owns_skills_tdd_scripts_md_3378(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    graded = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in graded], []))
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [])
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text(
        "skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_scripts_md_rows.py — FAIL no SC99 row\n"
    )
    head = "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n" + "".join(f"- [ ] ⟦skill-edit⟧ sign `{unit}`\n" for unit in graded)
    owned = tmp_path / "owned.md"
    owned_text = head + "- [ ] ⟦skill-edit⟧ add the SC99 row to `skills/tdd/SCRIPTS.md`\n- [ ] b ⟦criterion 2⟧\n"
    owned.write_text(owned_text)
    unowned = tmp_path / "unowned.md"
    unowned.write_text(head + "- [ ] b ⟦criterion 2⟧\n")

    owned_code, _, owned_err = run_cli(module, ["insert", str(owned), str(branch)])
    unowned_code, _, unowned_err = run_cli(module, ["insert", str(unowned), str(branch)])

    assert owned_code == 0, owned_err
    assert owned.read_text() == owned_text
    assert unowned_code == 0, unowned_err
    assert unowned.read_text().count("⟦suite-repair⟧") == 1


def test_insert_still_adds_the_suite_repair_step_for_a_red_mixing_the_stale_graded_suites_with_a_non_graded_suite_no_pending_skill_edit_step_owns_3420(run_cli, tmp_path, monkeypatch):
    module = importlib.import_module("veri.suite_red_resume")
    graded = ["skills/tdd/SUITE-REPAIR.md", "skills/tdd/SKILL.md"]
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", u) for u in graded], []))
    for name in ("requirements", "veri.requirements"):
        required = importlib.import_module(name)
        monkeypatch.setattr(required, "lists", lambda path="REQUIREMENTS.md": [path])
        monkeypatch.setattr(required, "listed_units", lambda path: [])
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(
        "# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n"
        + "".join(f"- [ ] ⟦skill-edit⟧ sign `{unit}`\n" for unit in graded)
        + "- [ ] b ⟦criterion 2⟧\n"
    )
    branch = tmp_path / "branch-red"
    branch.write_text(
        "skills/tdd/scripts/tests/py/unit/test_prd_015_prose_signed.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_prd_016_short_names.py — FAIL stale GRADED\n"
        "skills/tdd/scripts/tests/py/unit/test_unrelated.py — FAIL broken\n"
    )

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 0, err
    assert ledger.read_text().count("⟦suite-repair⟧") == 1


def _quoting_skill_edit_case(run_cli, tmp_path, monkeypatch, steps):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SCRIPTS.md"
    for name in ("prose_owed", "veri.prose_owed"):
        monkeypatch.setattr(importlib.import_module(name), "owed_listed", lambda path="REQUIREMENTS.md": ([("REQUIREMENTS.md", unit)], []))
    ledger = tmp_path / "issue-7.md"
    ledger.write_text("# Plan for #7\n\n- [x] a ⟦criterion 1⟧\n" + steps.replace("UNIT", unit))
    (tmp_path / "events.jsonl").write_text(json.dumps({"event": "bail", "cause": "revise-impossible"}) + "\n")
    branch = tmp_path / "branch-red"
    branch.write_text("test_prd_015_prose_signed.py\n")
    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])
    return code, ledger.read_text()


def test_4709_a_first_unchecked_step_only_quoting_skill_edit_in_its_prose_is_no_pending_skill_edit_step(run_cli, tmp_path, monkeypatch):
    code, text = _quoting_skill_edit_case(
        run_cli, tmp_path, monkeypatch, "- [ ] document the `⟦skill-edit⟧` mark for `UNIT` ⟦criterion 2⟧\n")

    assert code == 0 and "⟦suite-repair⟧" in text


def test_4709_a_later_unchecked_step_only_quoting_skill_edit_in_its_prose_is_no_separated_skill_edit_step(run_cli, tmp_path, monkeypatch):
    code, text = _quoting_skill_edit_case(
        run_cli, tmp_path, monkeypatch,
        "- [ ] b ⟦criterion 2⟧\n- [ ] document the `⟦skill-edit⟧` mark for `UNIT` ⟦criterion 3⟧\n")

    assert code == 0 and "⟦suite-repair⟧" in text


def test_5599_insert_adds_a_skill_edit_step_for_the_unit_a_ticked_skill_edit_step_edited_when_bare_prose_audit_suites_reading_its_file_are_red(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SKILL.md#Guardrails"
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] edit the guardrails section `{unit}` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    branch = tmp_path / "branch-red"
    branch.write_text("unit/test_skill_event_marks.py\nunit/test_skill_green_split.py\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(added) == 1
    assert f"by editing `{unit}`" in added[0] and "⟦skill-edit⟧" in added[0]
    assert "⟦suite-repair⟧" not in ledger.read_text()


def test_5599_insert_still_adds_the_suite_repair_step_when_the_bare_red_suites_name_no_file_a_ticked_skill_edit_step_changed(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    unit = "skills/tdd/SKILL.md#Guardrails"
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] edit the guardrails section `{unit}` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    suite = tmp_path / "test_unrelated_parser.py"
    suite.write_text("def test_parses():\n    assert parse('a') == 'a'\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"{suite}\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)])

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(added) == 1
    assert added[0].endswith("⟦suite-repair⟧ ⟦criterion 1⟧") or "⟦suite-repair⟧" in added[0]
    assert "by editing" not in added[0]


def test_5599_insert_adds_no_step_and_exits_2_naming_the_red_suites_and_both_units_when_two_ticked_skill_edit_steps_edited_units_of_the_file_the_bare_red_suites_read(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    first = "skills/tdd/SKILL.md#Inputs"
    second = "skills/tdd/SKILL.md#Guardrails"
    ledger = tmp_path / "issue-7.md"
    before = (f"# Plan for #7\n\n- [x] edit the inputs section `{first}` ⟦skill-edit⟧ ⟦criterion 1⟧\n"
              f"- [x] edit the guardrails section `{second}` ⟦skill-edit⟧ ⟦criterion 2⟧\n")
    ledger.write_text(before)
    branch = tmp_path / "branch-red"
    branch.write_text("unit/test_skill_event_marks.py\nunit/test_skill_green_split.py\n")

    code, _, err = run_cli(module, ["insert", str(ledger), str(branch)])

    assert code == 2
    assert ledger.read_text() == before
    lines = [line for line in err.splitlines() if line.strip()]
    assert len(lines) == 1
    assert all(name in lines[0] for name in ("unit/test_skill_event_marks.py", "unit/test_skill_green_split.py", first, second))


def test_5599_insert_narrows_to_the_heading_unit_holding_the_skill_md_line_the_red_names_and_adds_one_skill_edit_step_for_it(run_cli, tmp_path):
    module = importlib.import_module("veri.suite_red_resume")
    skill = tmp_path / "skills" / "tdd" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("# title\n\n## Guardrails\nguardrails text\n\n## Inputs\ninputs text\nmore inputs\n")
    guardrails_unit = "skills/tdd/SKILL.md#Guardrails"
    inputs_unit = "skills/tdd/SKILL.md#Inputs"
    ledger = tmp_path / "issue-7.md"
    ledger.write_text(f"# Plan for #7\n\n- [x] edit guardrails `{guardrails_unit}` ⟦skill-edit⟧ ⟦criterion 1⟧\n"
                      f"- [x] edit inputs `{inputs_unit}` ⟦skill-edit⟧ ⟦criterion 2⟧\n")
    suite = tmp_path / "test_prose_audit.py"
    suite.write_text("def test_audit():\n    open('SKILL.md')\n")
    branch = tmp_path / "branch-red"
    branch.write_text(f"{suite} — FAIL SKILL.md:7 calls add-ledger-step.sh with no cause\n")

    code, _, _ = run_cli(module, ["insert", str(ledger), str(branch)], cwd=tmp_path)

    added = [line for line in ledger.read_text().split("\n") if line.startswith("- [ ]")]
    assert code == 0 and len(added) == 1
    assert f"by editing `{inputs_unit}`" in added[0] and "⟦skill-edit⟧" in added[0]
    assert "⟦suite-repair⟧" not in ledger.read_text()
