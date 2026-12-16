"""In-process cases for veri/build_adjudicate_prompt.py, the module build-adjudicate-prompt.sh is a shim over."""
import importlib

import pytest


@pytest.fixture
def build_adjudicate_prompt():
    return importlib.import_module("veri.build_adjudicate_prompt")


def test_main_with_no_argument_exits_2_printing_the_usage_line_on_stderr(run_cli, build_adjudicate_prompt):
    code, out, err = run_cli(build_adjudicate_prompt, [])
    assert (code, out, err) == (
        2,
        "",
        "usage: build-adjudicate-prompt.sh <n> <cause> <exit-code> <stderr-file> <command…>\n",
    )


def test_ci_timeout_prints_one_prompt_carrying_the_cause_command_exit_code_stderr_and_ledger_step(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(
        "# Plan for #7\n\n- [x] first done step\n- [ ] the current step to judge\n- [ ] a later step\n"
    )
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("waiting on checks\nstill pending at the deadline\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "ci-timeout", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    assert err == ""
    for expected in (
        "ci-timeout",
        "wait-ci.sh abc1234",
        "still pending at the deadline",
        "waiting on checks",
        "the current step to judge",
        "ADJUDICATION:",
    ):
        assert expected in out
    assert "a later step" not in out


def test_with_every_step_checked_the_prompt_carries_the_last_done_steps_ledger_line(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text(
        "# Plan for #7\n\n- [x] first done step\n- [x] second done step\n- [x] the last done step\n"
    )
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("still pending\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "ci-timeout", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    assert "the last done step" in out
    assert "first done step" not in out
    assert "second done step" not in out


def test_the_prompt_carries_the_exit_code_argument(run_cli, build_adjudicate_prompt, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("still pending\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "ci-timeout", "124", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    assert "124" in out


def test_a_stderr_file_of_more_than_50_lines_carries_exactly_its_last_50(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("".join(f"errline-{i:02d}\n" for i in range(1, 61)))
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "ci-timeout", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    carried = [f"errline-{i:02d}" for i in range(1, 61) if f"errline-{i:02d}" in out]
    assert carried == [f"errline-{i:02d}" for i in range(11, 61)]


def test_a_cause_adjudicate_md_does_not_list_exits_2_with_nothing_on_stdout_and_stderr_naming_it(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("killed\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "killed-stuck", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 2
    assert out == ""
    assert "killed-stuck" in err


def test_ci_timeout_prompt_carries_the_word_none_as_its_route_tokens(run_cli, build_adjudicate_prompt, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("still pending\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "ci-timeout", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    assert "Routes: none\n" in out


def test_a_cause_whose_bullet_lists_route_tokens_prints_them_unquoted_and_comma_separated(
    run_cli, build_adjudicate_prompt, tmp_path, monkeypatch
):
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "ADJUDICATE.md").write_text(
        "### Eligible causes\n\n- `some-cause`: `route-a`, `route-b`\n- `ci-timeout`: none\n"
    )
    monkeypatch.setattr(build_adjudicate_prompt, "__file__", str(skill / "scripts" / "veri" / "build_adjudicate_prompt.py"))
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("still pending\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "some-cause", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    assert "Routes: route-a, route-b\n" in out
    assert "`" not in out.split("Stderr:")[0]


def test_ci_conflict_prompt_carries_rebase_as_its_route_tokens(run_cli, build_adjudicate_prompt, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("the PR conflicts with its base branch\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "ci-conflict", "2", str(stderr_file), "wait-ci.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert (code, err) == (0, "")
    assert "Routes: rebase\n" in out



def test_unreplaced_cases_prompt_carries_replaces_report_as_its_route_tokens(run_cli, build_adjudicate_prompt, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "unreplaced-cases.err"
    stderr_file.write_text("unreplaced-cases: no readable report\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "unreplaced-cases", "2", str(stderr_file), "unreplaced-cases.sh", "the step", ".tdd/develop-red.out"],
        cwd=tmp_path,
    )
    assert (code, err) == (0, "")
    assert "Routes: replaces-report\n" in out

@pytest.mark.parametrize("cause", ["pr-ready-failed", "report-missing", "step-add-refused", "replaces-report-failed", "reconcile-failed",
                                   "criterion-unreadable"])
def test_a_cause_listed_with_no_route_exits_0_its_prompt_carrying_routes_none(
    run_cli, build_adjudicate_prompt, tmp_path, cause
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "leaf.err"
    stderr_file.write_text("the request was refused\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", cause, "2", str(stderr_file), "some-script.sh", "42"], cwd=tmp_path
    )
    assert (code, err) == (0, "")
    assert f"Cause: {cause}\n" in out
    assert "Routes: none\n" in out


def test_4712_a_waivable_cause_s_prompt_names_its_rule_states_its_purpose_and_allows_deviate(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "graded-changed.err"
    stderr_file.write_text("skills/tdd/BAIL.md\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "graded-edit-outside-skill-edit", "1", str(stderr_file), "graded-changed.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert (code, err) == (0, "")
    assert "Rule: graded-edit\n" in out
    assert "Purpose: only a `⟦skill-edit⟧` step signs a graded unit" in out
    assert out.rstrip("\n").splitlines()[-1].startswith("End with one final line: ADJUDICATION: deviate|bail")


def test_4712_ci_timeout_s_prompt_does_not_offer_deviate(run_cli, build_adjudicate_prompt, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "wait-ci.err"
    stderr_file.write_text("still pending\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", "ci-timeout", "2", str(stderr_file), "wait-ci.sh", "abc1234"], cwd=tmp_path
    )
    assert code == 0
    assert "deviate" not in out


def test_4712_a_rule_id_named_only_by_the_waivable_rules_section_is_not_an_eligible_cause(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "x.err"
    stderr_file.write_text("x\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", "graded-edit", "1", str(stderr_file), "graded-changed.sh"], cwd=tmp_path
    )
    assert (code, out) == (2, "")
    assert "cause not eligible: graded-edit" in err


def test_4712_a_waivable_cause_s_purpose_line_holds_the_purpose_alone_not_its_resume_action(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "graded-changed.err"
    stderr_file.write_text("skills/tdd/BAIL.md\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "graded-edit-outside-skill-edit", "1", str(stderr_file), "graded-changed.sh", "abc1234"],
        cwd=tmp_path,
    )
    assert code == 0
    assert [line for line in out.splitlines() if line.startswith("Purpose:")] == [
        "Purpose: only a `⟦skill-edit⟧` step signs a graded unit, so no graded prose lands without a grade."
    ]


def test_4730_tests_frozen_refused_prompt_names_the_rule_tests_frozen_a_purpose_and_offers_deviate_or_bail(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "tests-frozen.err"
    stderr_file.write_text("tests/test_x.py\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "tests-frozen-refused", "1", str(stderr_file), "tests-frozen.sh", "check"],
        cwd=tmp_path,
    )
    assert (code, err) == (0, "")
    assert "Rule: tests-frozen\n" in out
    purposes = [line for line in out.splitlines() if line.startswith("Purpose:")]
    assert len(purposes) == 1 and purposes[0] != "Purpose:"
    assert out.rstrip("\n").splitlines()[-1].startswith("End with one final line: ADJUDICATION: deviate|bail")


def test_4730_tests_frozen_refused_prompt_holds_the_output_of_tests_frozen_diff_for_the_current_step(
    run_cli, build_adjudicate_prompt, tmp_path, fed_history
):
    tests_frozen = importlib.import_module("tests_frozen")
    step = "the current step"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] %s\n" % step)
    suite = tmp_path / "test_x.py"
    suite.write_text("def test_x():\n    assert 1 == 1\n")
    fed_history(("base", "base", {"test_x.py": "def test_x():\n    assert 1 == 1\n"}), root=tmp_path)
    assert run_cli(tests_frozen, ["record", "--step", step, "test_x.py"], cwd=tmp_path)[0] == 0
    suite.write_text("def test_x():\n    assert 2 == 2\n")
    stderr_file = tmp_path / "tests-frozen.err"
    stderr_file.write_text("test_x.py\n")
    code, out, err = run_cli(
        build_adjudicate_prompt,
        ["7", "tests-frozen-refused", "1", str(stderr_file), "tests-frozen.sh", "check", "--step", step],
        cwd=tmp_path,
    )
    assert (code, err) == (0, "")
    assert "-    assert 1 == 1" in out.splitlines() and "+    assert 2 == 2" in out.splitlines()


@pytest.mark.parametrize("cause", ["report-missing", "step-add-refused", "replaces-report-failed", "reconcile-failed",
                                   "criterion-unreadable"])
def test_5596_a_cause_with_no_route_and_no_retry_ends_its_prompt_offering_only_bail(
    run_cli, build_adjudicate_prompt, tmp_path, cause
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "leaf.err"
    stderr_file.write_text("develop-diff left no SUITE: line\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", cause, "2", str(stderr_file), "some-script.sh", "42"], cwd=tmp_path
    )
    assert (code, err) == (0, "")
    assert out.rstrip("\n").splitlines()[-1] == "End with one final line: ADJUDICATION: bail — <reason>"


@pytest.mark.parametrize("cause", ["ci-timeout", "pr-ready-failed"])
def test_5596_a_retry_cause_with_no_route_ends_its_prompt_offering_retry_or_bail(
    run_cli, build_adjudicate_prompt, tmp_path, cause
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "leaf.err"
    stderr_file.write_text("it timed out\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", cause, "2", str(stderr_file), "some-script.sh", "42"], cwd=tmp_path
    )
    assert (code, err) == (0, "")
    assert out.rstrip("\n").splitlines()[-1] == "End with one final line: ADJUDICATION: retry|bail — <reason>"


def test_5596_ci_conflict_ends_its_prompt_offering_retry_bail_or_route_rebase(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "leaf.err"
    stderr_file.write_text("the PR conflicts with its base branch\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", "ci-conflict", "2", str(stderr_file), "some-script.sh", "42"], cwd=tmp_path
    )
    assert (code, err) == (0, "")
    assert out.rstrip("\n").splitlines()[-1] == "End with one final line: ADJUDICATION: retry|bail|route rebase — <reason>"


def test_5596_unreplaced_cases_ends_its_prompt_offering_bail_or_route_replaces_report(
    run_cli, build_adjudicate_prompt, tmp_path
):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-7.md").write_text("# Plan for #7\n\n- [ ] the current step\n")
    stderr_file = tmp_path / "leaf.err"
    stderr_file.write_text("cases left unreplaced\n")
    code, out, err = run_cli(
        build_adjudicate_prompt, ["7", "unreplaced-cases", "2", str(stderr_file), "some-script.sh", "42"], cwd=tmp_path
    )
    assert (code, err) == (0, "")
    assert out.rstrip("\n").splitlines()[-1] == "End with one final line: ADJUDICATION: bail|route replaces-report — <reason>"
