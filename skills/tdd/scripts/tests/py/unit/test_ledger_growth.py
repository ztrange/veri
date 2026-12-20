"""In-process cases for veri/ledger_growth.py, the module ledger-growth.sh is a shim over."""
import importlib
import json

import pytest


@pytest.fixture
def ledger_growth():
    return importlib.import_module("veri.ledger_growth")


def test_2130_a_hand_added_step_line_without_the_added_mark_exits_1_naming_the_line(tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n"
        "- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] a sneaked in step ⟦criterion 1⟧\n"
    )
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (code, out, "a sneaked in step" in err) == (1, "", True)


def test_2130_ticks_refactor_pending_and_phase_marks_on_planned_lines_exit_0_and_a_missing_argument_or_file_exits_2(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text(
        "# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n"
        "- [ ] a wheel turns ⟦phases: expand, migrate⟧ ⟦criterion 2⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] a wheel turns ⟦phases: expand, migrate⟧ ⟦criterion 2⟧ ⟂ expand done\n")
    unchanged = run_cli(ledger_growth, [str(plan), str(ledger)])
    no_arguments = run_cli(ledger_growth, [])
    unreadable = run_cli(ledger_growth, [str(plan), str(tmp_path / "missing.md")])
    assert (unchanged, no_arguments[0], "usage" in no_arguments[2], unreadable[0]) == (
        (0, "", ""), 2, True, 2)


def test_2130_a_hand_added_step_line_with_the_added_mark_but_no_add_ledger_step_record_exits_1_naming_the_line(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n"
        "- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] a hand written step ⟦added⟧ ⟦criterion 1⟧\n"
    )
    (tmp_path / "events.jsonl").write_text(
        '{"ts": 1, "issue": "42", "event": "step-added", "anchor": "a hand written step", "added": "1"}\n')
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (code, out, "a hand written step" in err) == (1, "", True)


def test_2130_an_added_step_line_with_its_add_ledger_step_record_exits_0_silently(tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    line = "- [ ] a inserted step ⟦added⟧ ⟦criterion 1⟧"
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n" + line + "\n")
    (tmp_path / "events.jsonl").write_text(
        '{"event": "step-added", "actor": "add-ledger-step", "step": "' + line + '"}\n')
    assert run_cli(ledger_growth, [str(plan), str(ledger)]) == (0, "", "")


def test_2130_an_unmarked_repair_step_line_is_accepted_with_its_add_ledger_step_record_and_refused_without(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    line = "- [ ] repair the suite ⟦suite-repair⟧ ⟦criterion 1⟧"
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n" + line + "\n")
    missing = run_cli(ledger_growth, [str(plan), str(ledger)])
    (tmp_path / "events.jsonl").write_text(
        '{"event": "step-added", "actor": "add-ledger-step", "step": "' + line + '"}\n')
    recorded = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (missing[0], "repair the suite" in missing[2], recorded) == (1, True, (0, "", ""))


def test_2130_a_record_covers_a_ledger_line_only_by_equal_step_text_never_by_substring(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    recorded = "- [ ] fix the suite: x ⟦suite-repair⟧ ⟦criterion 1⟧"
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] fix the suite\n- [ ] x ⟦suite-repair⟧ ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").write_text(
        '{"event": "step-added", "actor": "add-ledger-step", "step": "' + recorded + '"}\n')
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    named = [line for line in err.splitlines()
             if line.endswith(": fix the suite") or line.endswith(": x ⟦suite-repair⟧ ⟦criterion 1⟧")]
    assert (code, out, len(named)) == (1, "", 2)


def test_2130_an_added_line_recorded_in_the_tracked_added_file_still_exits_0_with_events_jsonl_deleted(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    line = "- [ ] a inserted step ⟦added⟧ ⟦criterion 1⟧"
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n" + line + "\n")
    (tmp_path / "issue-42-added.md").write_text(line + "\n")
    assert not (tmp_path / "events.jsonl").exists()
    assert run_cli(ledger_growth, [str(plan), str(ledger)]) == (0, "", "")


def test_2130_plan_sha_prints_the_newest_plan_scope_or_rewrite_commit_and_exits_2_when_there_is_none(run_cli, ledger_growth):
    log = (
        f"{'e' * 40} plan: replace #42 step 2 (#42)\n"
        f"{'d' * 40} plan: split #42 step 1 (#42)\n"
        f"{'c' * 40} plan: rewrite #42 after verify-plan REJECT (#42)\n"
        f"{'b' * 40} plan: scope #42 into 2 steps (#42)\n"
        f"{'a' * 40} chore: unrelated\n"
    )
    newest = run_cli(ledger_growth, ["plan-sha", "42"], stdin=log)
    none = run_cli(ledger_growth, ["plan-sha", "42"], stdin=f"{'a' * 40} plan: scope #7 into 3 steps (#7)\n")
    assert (newest, none[0]) == ((0, "c" * 40 + "\n", ""), 2)


def test_5944_plan_sha_skips_a_newer_plan_commit_naming_another_issue(run_cli, ledger_growth):
    log = (
        f"{'c' * 40} plan: scope #7 into 3 steps (#7)\n"
        f"{'b' * 40} plan: scope #42 into 2 steps (#42)\n"
        f"{'a' * 40} chore: unrelated\n"
    )
    code, out, _ = run_cli(ledger_growth, ["plan-sha", "42"], stdin=log)
    assert (code, out) == (0, "b" * 40 + "\n")


def test_5944_plan_sha_given_no_issue_number_exits_2_with_a_usage_line_and_prints_no_baseline(run_cli, ledger_growth):
    log = f"{'c' * 40} plan: scope #7 into 3 steps (#7)\n"
    code, out, err = run_cli(ledger_growth, ["plan-sha"], stdin=log)
    assert (code, out, "usage" in err) == (2, "", True)


def test_5944_plan_sha_skips_a_newer_plan_commit_naming_only_a_longer_issue_number_starting_with_the_issue(run_cli, ledger_growth):
    log = (
        f"{'c' * 40} plan: scope #420 into 2 steps (#420)\n"
        f"{'b' * 40} plan: scope #42 into 2 steps (#42)\n"
    )
    code, out, _ = run_cli(ledger_growth, ["plan-sha", "42"], stdin=log)
    assert (code, out) == (0, "b" * 40 + "\n")


def test_2130_an_unreadable_ledger_exits_2_naming_the_file_on_stderr(tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    missing = tmp_path / "issue-42.md"
    code, out, err = run_cli(ledger_growth, [str(plan), str(missing)])
    assert (code, out, str(missing) in err) == (2, "", True)


def test_2130_an_unreadable_plan_ledger_file_exits_2_naming_it_never_exit_1(tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    plan.mkdir()
    ledger = tmp_path / "issue-42.md"
    ledger.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (code, out, str(plan) in err) == (2, "", True)


def test_2209_a_directory_in_the_place_of_the_added_record_file_exits_2_naming_it_never_exit_1(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] a inserted step ⟦added⟧ ⟦criterion 1⟧\n")
    (tmp_path / "issue-42-added.md").mkdir()
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (code, out, "issue-42-added.md" in err) == (2, "", True)


def test_2209_a_directory_in_the_place_of_events_jsonl_exits_2_naming_it_never_exit_1(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] a inserted step ⟦added⟧ ⟦criterion 1⟧\n")
    (tmp_path / "events.jsonl").mkdir()
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (code, out, "events.jsonl" in err) == (2, "", True)


def test_2209_with_neither_the_added_record_file_nor_events_jsonl_present_a_new_step_without_added_exits_1_naming_it_never_2(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [ ] a sneaked in step ⟦criterion 1⟧\n")
    code, out, err = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (code, out, "a sneaked in step" in err) == (1, "", True)


def test_2209_no_arguments_exits_2_and_the_usage_line_names_the_plan_sha_subcommand(run_cli, ledger_growth):
    code, out, err = run_cli(ledger_growth, [])
    assert (code, out, "plan-sha" in err) == (2, "", True)


def test_2351_a_step_reworded_in_a_plan_rewrite_commit_is_the_baseline_and_passes_the_growth_check(
        tmp_path, run_cli, ledger_growth):
    log = (
        f"{'c' * 40} plan: rewrite #42 step 2 on the coordinator's ruling (#42)\n"
        f"{'b' * 40} plan: scope #42\n"
    )
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    reworded = "- [ ] step 2's red cases leak through mkdir, so every guard is pinned ⟦criterion 2⟧"
    plan.write_text("# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧\n" + reworded + "\n")
    ledger.write_text("# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n" + reworded + "\n")
    baseline = run_cli(ledger_growth, ["plan-sha", "42"], stdin=log)
    growth = run_cli(ledger_growth, [str(plan), str(ledger)])
    assert (baseline, growth) == ((0, "c" * 40 + "\n", ""), (0, "", ""))


def test_3439_steps_a_verify_plan_rewrite_added_are_recorded_by_record_rewrite_and_a_later_hand_step_still_exits_1(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    pre = tmp_path / "pre-rewrite.md"
    ledger = tmp_path / "issue-42.md"
    head = "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    pre.write_text(head + "- [ ] one broad step ⟦added⟧ ⟦criterion 1⟧\n")
    (tmp_path / "issue-42-added.md").write_text("- [ ] one broad step ⟦added⟧ ⟦criterion 1⟧\n")
    ledger.write_text(
        head + "- [ ] landed lines ⟦added⟧ ⟦criterion 1⟧\n- [ ] waiting bail lines ⟦added⟧ ⟦criterion 1⟧\n")
    run_cli(ledger_growth, ["record-rewrite", str(pre), str(ledger)])
    assert run_cli(ledger_growth, [str(plan), str(ledger)]) == (0, "", "")
    ledger.write_text(ledger.read_text() + "- [ ] a hand step ⟦added⟧ ⟦criterion 1⟧\n")
    assert run_cli(ledger_growth, [str(plan), str(ledger)]) == (
        1, "", "ledger-growth.sh: step added without an add-ledger-step.sh record: a hand step ⟦added⟧ ⟦criterion 1⟧\n")


def test_3439_record_rewrite_keeps_earlier_records_adds_only_steps_the_pre_rewrite_file_lacked_and_exits_2_when_the_records_file_cannot_be_written(
        tmp_path, run_cli, ledger_growth):
    pre = tmp_path / "pre-rewrite.md"
    ledger = tmp_path / "issue-42.md"
    records = tmp_path / "issue-42-added.md"
    pre.write_text("# Plan for #42\n\n- [ ] kept step ⟦added⟧ ⟦criterion 1⟧\n")
    records.write_text("- [ ] earlier record ⟦added⟧ ⟦criterion 1⟧\n")
    ledger.write_text("# Plan for #42\n\n- [ ] kept step ⟦added⟧ ⟦criterion 1⟧\n"
                      "- [ ] fresh step ⟦added⟧ ⟦criterion 1⟧\n")
    code = run_cli(ledger_growth, ["record-rewrite", str(pre), str(ledger)])[0]
    assert (code, records.read_text()) == (0, "- [ ] earlier record ⟦added⟧ ⟦criterion 1⟧\n"
                                              "- [ ] fresh step ⟦added⟧ ⟦criterion 1⟧\n")
    blocked = tmp_path / "blocked"
    (blocked / "issue-43-added.md").mkdir(parents=True)
    (blocked / "issue-43.md").write_text("# Plan for #43\n\n- [ ] fresh step ⟦added⟧ ⟦criterion 1⟧\n")
    code, out, err = run_cli(ledger_growth, ["record-rewrite", str(pre), str(blocked / "issue-43.md")])
    assert (code, out, err.startswith(f"ledger-growth.sh: {blocked / 'issue-43-added.md'}: ")) == (2, "", True)


def test_3439_record_rewrite_appends_no_line_for_a_step_an_existing_record_covers_and_records_the_new_step(
        tmp_path, run_cli, ledger_growth):
    pre = tmp_path / "pre-rewrite.md"
    ledger = tmp_path / "issue-42.md"
    records = tmp_path / "issue-42-added.md"
    pre.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    records.write_text("- [ ] covered step ⟦added⟧ ⟦criterion 1⟧\n")
    ledger.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n"
                      "- [ ] covered step ⟦added⟧ ⟦criterion 1⟧\n- [ ] new step ⟦added⟧ ⟦criterion 1⟧\n")
    code = run_cli(ledger_growth, ["record-rewrite", str(pre), str(ledger)])[0]
    assert (code, records.read_text()) == (0, "- [ ] covered step ⟦added⟧ ⟦criterion 1⟧\n"
                                              "- [ ] new step ⟦added⟧ ⟦criterion 1⟧\n")


def test_3427_reopen_unticks_a_passed_skill_edit_step_with_the_change_and_added_mark_and_records_it(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [x] ⟦skill-edit⟧ regrade `skills/tdd/SCRIPTS.md` against A1 ⟦criterion 2⟧ ⟂ refactor pending\n")
    code, out, err = run_cli(ledger_growth, [
        "reopen", str(ledger), "regrade `skills/tdd/SCRIPTS.md`", "extend it with the reopen"])
    step = ("⟦skill-edit⟧ regrade `skills/tdd/SCRIPTS.md` against A1 change: extend it with the reopen"
            " ⟦added⟧ ⟦criterion 2⟧")
    added = tmp_path / "issue-42-added.md"
    assert (code, ledger.read_text(), added.read_text() if added.exists() else None) == (
        0,
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n- [ ] " + step + "\n",
        "- [ ] " + step + "\n")


def test_4684_reopen_of_a_step_whose_skill_edit_mark_is_trailing_keeps_it_a_skill_edit_step_naming_the_same_unit(
        tmp_path, run_cli, ledger_growth):
    from veri import ledger
    ledger_file = tmp_path / "issue-42.md"
    ledger_file.write_text(
        "# Plan for #42\n\n- [x] reword `skills/x/SKILL.md` row X1 ⟦skill-edit⟧ ⟦added⟧ ⟦criterion 2⟧\n")
    code = run_cli(ledger_growth, ["reopen", str(ledger_file), "row X1", "drop row X1"])[0]
    body = ledger_file.read_text().splitlines()[-1].removeprefix("- [ ] ")
    assert (code, ledger.is_skill_edit(body), ledger.unit_of(body)) == (0, True, "skills/x/SKILL.md")


def test_3427_reopen_on_an_unreadable_ledger_exits_2_naming_the_ledger_file_on_stderr(
        tmp_path, run_cli, ledger_growth):
    missing = tmp_path / "issue-42.md"
    code, out, err = run_cli(ledger_growth, ["reopen", str(missing), "regrade", "a change"])
    assert (code, out, str(missing) in err, (tmp_path / "issue-42-added.md").exists()) == (2, "", True, False)


def test_3427_reopen_skips_header_and_prose_lines_holding_the_needle_and_reopens_the_step_line(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(
        "# Plan for #42: regrade the scripts doc\n\nWe regrade it after review.\n"
        "- [x] ⟦skill-edit⟧ regrade the doc ⟦criterion 1⟧ ⟂ refactor pending\n")
    code = run_cli(ledger_growth, ["reopen", str(ledger), "regrade", "a change"])[0]
    assert (code, ledger.read_text()) == (
        0,
        "# Plan for #42: regrade the scripts doc\n\nWe regrade it after review.\n"
        "- [ ] ⟦skill-edit⟧ regrade the doc change: a change ⟦added⟧ ⟦criterion 1⟧\n")


def test_3427_reopen_of_a_passed_skill_edit_step_already_marked_added_keeps_exactly_one_added_mark(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    ledger.write_text(
        "# Plan for #42\n\n"
        "- [x] ⟦skill-edit⟧ regrade `skills/tdd/SCRIPTS.md` against A1 ⟦added⟧ ⟦criterion 2⟧ ⟂ refactor pending\n")
    code = run_cli(ledger_growth, ["reopen", str(ledger), "regrade", "extend it"])[0]
    step = "⟦skill-edit⟧ regrade `skills/tdd/SCRIPTS.md` against A1 change: extend it ⟦added⟧ ⟦criterion 2⟧"
    added = tmp_path / "issue-42-added.md"
    assert (code, ledger.read_text(), added.read_text() if added.exists() else None) == (
        0, "# Plan for #42\n\n- [ ] " + step + "\n", "- [ ] " + step + "\n")


def test_3427_reopen_of_a_passed_plain_step_exits_2_naming_the_step_and_leaves_the_ledger_untouched(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    text = "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
    ledger.write_text(text)
    code, out, err = run_cli(ledger_growth, ["reopen", str(ledger), "a cog exists", "a change"])
    assert (code, "a cog exists" in err, ledger.read_text(), (tmp_path / "issue-42-added.md").exists()) == (
        2, True, text, False)


def test_3427_reopen_with_no_step_matching_the_needle_exits_3_leaving_the_ledger_and_the_record_untouched(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    text = "# Plan for #42\n\n- [x] ⟦skill-edit⟧ regrade the doc ⟦criterion 1⟧ ⟂ refactor pending\n"
    ledger.write_text(text)
    code = run_cli(ledger_growth, ["reopen", str(ledger), "no such step", "a change"])[0]
    assert (code, ledger.read_text(), (tmp_path / "issue-42-added.md").exists()) == (3, text, False)


def test_3427_reopen_with_a_needle_matching_two_steps_exits_2_naming_both_and_changes_nothing(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    text = ("# Plan for #42\n\n"
            "- [x] ⟦skill-edit⟧ regrade the doc ⟦criterion 1⟧ ⟂ refactor pending\n"
            "- [x] ⟦skill-edit⟧ regrade the scripts ⟦criterion 2⟧ ⟂ refactor pending\n")
    ledger.write_text(text)
    code, out, err = run_cli(ledger_growth, ["reopen", str(ledger), "regrade", "a change"])
    assert (code, "regrade the doc" in err, "regrade the scripts" in err, ledger.read_text(),
            (tmp_path / "issue-42-added.md").exists()) == (2, True, True, text, False)


def test_3427_reopen_of_an_unticked_skill_edit_step_exits_3_and_appends_no_added_record(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    text = "# Plan for #42\n\n- [ ] ⟦skill-edit⟧ regrade the doc ⟦criterion 1⟧\n"
    ledger.write_text(text)
    code = run_cli(ledger_growth, ["reopen", str(ledger), "regrade", "a change"])[0]
    assert (code, ledger.read_text(), (tmp_path / "issue-42-added.md").exists()) == (3, text, False)


def test_3427_after_a_reopen_of_a_passed_skill_edit_step_the_growth_check_against_the_original_plan_exits_0_silently(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text(
        "# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n"
        "- [ ] ⟦skill-edit⟧ regrade `skills/tdd/SCRIPTS.md` against A1 ⟦criterion 2⟧\n")
    ledger.write_text(
        "# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧ ⟂ refactor pending\n"
        "- [x] ⟦skill-edit⟧ regrade `skills/tdd/SCRIPTS.md` against A1 ⟦criterion 2⟧ ⟂ refactor pending\n")
    reopened = run_cli(ledger_growth, ["reopen", str(ledger), "regrade", "extend it with the reopen"])[0]
    assert (reopened, run_cli(ledger_growth, [str(plan), str(ledger)])) == (0, (0, "", ""))


def reworded_lines(run):
    """The `step-reworded` lines of the event log under <run>/.tdd, as (from, to, issue)."""
    log = run / ".tdd" / "events.jsonl"
    lines = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return [(line["from"], line["to"], line["issue"]) for line in lines if line["event"] == "step-reworded"]


def test_4226_record_rewrite_writes_one_step_reworded_per_position_whose_step_text_differs_when_the_counts_match(
        tmp_path, run_cli, ledger_growth):
    run = tmp_path / "run"
    (run / ".tdd").mkdir(parents=True)
    pre = tmp_path / "pre-rewrite.md"
    ledger = run / ".tdd" / "issue-42.md"
    pre.write_text("# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧\n- [ ] a broad step ⟦criterion 2⟧\n"
                   "- [ ] kept as is ⟦criterion 2⟧\n- [ ] another broad step ⟦criterion 3⟧\n")
    ledger.write_text("# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧\n- [ ] a narrow step ⟦criterion 2⟧\n"
                      "- [ ] kept as is ⟦criterion 2⟧\n- [ ] another narrow step ⟦criterion 3⟧\n")

    code = run_cli(ledger_growth, ["record-rewrite", str(pre), str(ledger)])[0]

    assert (code, reworded_lines(run)) == (0, [
        ("a broad step ⟦criterion 2⟧", "a narrow step ⟦criterion 2⟧", "42"),
        ("another broad step ⟦criterion 3⟧", "another narrow step ⟦criterion 3⟧", "42")])


def test_4226_record_rewrite_writes_no_step_reworded_when_the_step_counts_differ_and_exits_as_before(
        tmp_path, run_cli, ledger_growth):
    run = tmp_path / "run"
    (run / ".tdd").mkdir(parents=True)
    pre = tmp_path / "pre-rewrite.md"
    ledger = run / ".tdd" / "issue-42.md"
    pre.write_text("# Plan for #42\n\n- [ ] a broad step ⟦criterion 1⟧\n- [ ] kept as is ⟦criterion 2⟧\n")
    ledger.write_text("# Plan for #42\n\n- [ ] a narrow step ⟦criterion 1⟧\n- [ ] its twin ⟦criterion 1⟧\n"
                      "- [ ] kept as is ⟦criterion 2⟧\n")

    code = run_cli(ledger_growth, ["record-rewrite", str(pre), str(ledger)])

    assert (code, reworded_lines(run)) == ((0, "", ""), [])


def test_4709_reopen_of_a_passed_step_only_quoting_skill_edit_in_its_prose_exits_2_as_not_a_skill_edit_step(
        tmp_path, run_cli, ledger_growth):
    ledger = tmp_path / "issue-42.md"
    text = "# Plan for #42\n\n- [x] document the `⟦skill-edit⟧` mark in `a.md` ⟦criterion 1⟧\n"
    ledger.write_text(text)

    code, out, err = run_cli(ledger_growth, ["reopen", str(ledger), "document the", "a change"])

    assert (code, "not a skill-edit step" in err, ledger.read_text()) == (2, True, text), err


def test_4953_a_ledger_holding_more_added_steps_than_the_verified_plan_held_steps_each_recorded_exits_0_silently(
        tmp_path, run_cli, ledger_growth):
    plan = tmp_path / "plan.md"
    ledger = tmp_path / "issue-42.md"
    plan.write_text("# Plan for #42\n\n- [ ] a cog exists ⟦criterion 1⟧\n")
    added = [f"- [ ] inserted step {n} ⟦added⟧ ⟦criterion 1⟧" for n in range(1, 4)]
    ledger.write_text("# Plan for #42\n\n- [x] a cog exists ⟦criterion 1⟧\n" + "".join(line + "\n" for line in added))
    (tmp_path / "issue-42-added.md").write_text("".join(line + "\n" for line in added))

    assert run_cli(ledger_growth, [str(plan), str(ledger)]) == (0, "", "")


def test_4953_no_arguments_prints_a_usage_line_naming_every_form_but_no_split(run_cli, ledger_growth):
    code, out, err = run_cli(ledger_growth, [])

    usage = [line for line in err.splitlines() if line.startswith("usage:")]
    assert (code, out, len(usage), [word in err for word in ("plan-sha", "record-existing", "record-rewrite", "reopen")],
            "split" in err) == (2, "", 1, [True] * 4, False), err


def test_5944_no_arguments_usage_names_plan_sha_with_the_issue_number_and_the_other_forms(run_cli, ledger_growth):
    code, out, err = run_cli(ledger_growth, [])
    usage_line = next((ln for ln in err.splitlines() if ln.startswith("usage:")), "")
    assert (code, out, "plan-sha <n>" in usage_line, [w in err for w in ("record-existing", "record-rewrite", "reopen")]) == (
        2, "", True, [True] * 3), err


def next_unchecked(text):
    """What next-unchecked.sh prints for the ledger `text`: the first handed-out step's text."""
    ledger = importlib.import_module("veri.ledger")
    return next(r.text for r in ledger.ledger_steps(text) if ledger.handed_out(r))


def test_5528_a_deviation_line_inserted_by_add_ledger_step_passes_growth_is_skipped_by_next_unchecked_and_names_its_rule(
        tmp_path, run_cli, ledger_growth, fake_processes):
    fake_processes.answers({})
    plan = tmp_path / "plan.md"
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    planned = "# Plan for #42\n\n- [ ] step one ⟦criterion 1⟧\n- [ ] step two ⟦criterion 2⟧\n"
    plan.write_text(planned)
    ledger.write_text(planned)
    deviation = "deviated from tests-frozen at step 1: x — y ⟦human-owed⟧ ⟦deviation tests-frozen⟧"

    code, _, err = run_cli(importlib.import_module("veri.add_ledger_step"),
                           [str(ledger), "after", next_unchecked(planned), deviation])

    grown = ledger.read_text()
    line = next((line for line in grown.splitlines() if deviation in line), "")
    ledger.write_text(grown.replace("- [ ] step one ⟦criterion 1⟧\n", "- [x] step one ⟦criterion 1⟧ ⟂ refactor pending\n"))
    record = tmp_path / ".tdd" / "issue-42-added.md"
    added = record.read_text().splitlines() if record.exists() else []
    assert (code, line, line in added, run_cli(ledger_growth, [str(plan), str(ledger)]), next_unchecked(ledger.read_text())) == (
        0, "- [ ] " + deviation + " ⟦added⟧ ⟦criterion 1⟧", True, (0, "", ""), "step two ⟦criterion 2⟧"), err + grown
