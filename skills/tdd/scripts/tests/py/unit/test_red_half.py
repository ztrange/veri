"""In-process cases for veri/red_half.py, the module red-half.sh is a shim over (PRD 027.4, #4026)."""
import importlib
import json
import os

import pytest
from red_half_support import (
    BRANCH_BASE,
    DEVELOP_ONLY,
    LEDGER,  # noqa: F401
    REPLACES,
    REPORT,
    STEP,
    Fake,
    _pid,
    make_red,
)


@pytest.fixture
def red(monkeypatch, run_cli, tmp_path):
    """The shared red runner (red_half_support.make_red) for this file's cases."""
    return make_red(monkeypatch, run_cli, tmp_path)


def test_4026_no_argument_prints_the_usage_and_exits_2_with_no_inner_call(red):
    code, out, err, fake = red(argv=())

    assert (code, "red-half.sh <n>" in err, fake.calls) == (2, True, [])
    here = os.path.dirname(importlib.import_module("veri.red_half").__file__)
    assert os.path.exists(os.path.join(here, "..", "red-half.sh"))


@pytest.mark.parametrize("missing, named", [("preflight", ".tdd/issue-12-preflight"), ("ledger", ".tdd/issue-12.md"),
                                            ("spec", ".tdd/issue-12-spec.md")])
def test_4026_a_missing_input_is_exit_2_before_any_inner_call_named_on_stderr(red, missing, named):
    code, out, err, fake = red(missing=(missing,))

    assert (code, fake.calls) == (2, [])
    assert named in err


@pytest.mark.parametrize("step", ["re-pin it ⟦diff-checked⟧ ⟦criterion 1⟧", "phased ⟦phases: expand, migrate⟧",
                                  "⟦skill-edit⟧ `skills/tdd/SKILL.md` ⟦criterion 1⟧",
                                  "fix: repairs the fixture 'f' in tests/test_a.py, x ⟦fixture-repair⟧"])
def test_4026_a_step_of_a_kind_it_leaves_to_the_prose_is_exit_2_before_any_inner_call(red, step):
    code, out, err, fake = red(step=step)

    assert (code, fake.calls) == (2, [])
    assert "red-half.sh" in err


def test_4026_no_open_step_is_exit_2_before_any_inner_call(red):
    (red.wt / ".tdd").mkdir(parents=True, exist_ok=True)
    (red.wt / ".tdd" / "issue-12.md").write_text("# Plan\n\n- [x] done ⟦criterion 1⟧\n")
    code, out, err, fake = red()

    assert (code, fake.calls) == (2, [])


def _seq(fake):
    return [(c[0], c[1][:1]) for c in fake.calls]


def test_4026_it_refreshes_the_spec_builds_the_red_prompt_checks_for_a_stop_and_launches_develop_red(red):
    for name in ("develop-red.exit", "develop-red.pid", "red-prediction.md", "red-run-output.txt"):
        (red.wt / ".tdd" / name).write_text("old\n")
    code, out, err, fake = red(fake=Fake(answers=DEVELOP_ONLY, porcelain="?? tests/test_a.py\n M .tdd/x\n"))
    calls = [c for c in fake.calls if c[:2] != ("git", ("status", "--porcelain", "--untracked-files=all"))]

    assert out.splitlines()[-1] != "stopped at 1 tree-check"
    assert [c[0] for c in calls[:6]] == ["refresh-spec.sh", "build-develop-prompt.sh", "git", "stop-requested.sh",
                                              "detach-leaf.sh", "wait-leaf.sh"]
    assert calls[0][1] == ("12", ".tdd/issue-12-spec.md")
    assert calls[1][1] == ("red", ".tdd/issue-12-spec.md", STEP, "make unit")
    assert calls[1][4]["out"] == ".tdd/develop-red.prompt"
    assert calls[2][1] == ("rev-parse", "HEAD")
    assert calls[5][1] == ("develop-red",)
    launch = calls[4]
    assert tuple(os.path.basename(a) if a.endswith(".sh") else a for a in launch[1]) == (
        "supervise.sh", "develop-red", "run-leaf.sh", ".tdd/develop-red.prompt", "--permission-mode",
        "bypassPermissions")
    assert all(os.path.isabs(a) for a in launch[1] if a.endswith(".sh"))
    assert (launch[3]["VERI_TEST_CMD"], launch[3]["VERI_ISSUE"], launch[3]["VERI_STEP"]) == ("make unit", "12", STEP)
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/develop-red.out", ".tdd/develop-red.err")
    assert not [n for n in ("develop-red.exit", "develop-red.pid", "red-prediction.md", "red-run-output.txt")
                if (red.wt / ".tdd" / n).exists()]
    assert {c[2] for c in fake.calls} == {str(red.wt)}


@pytest.mark.parametrize("refresh", [0, 2, 3])
def test_4026_refresh_spec_exits_0_2_and_3_go_on(red, refresh):
    code, out, err, fake = red(answers={**DEVELOP_ONLY, ("refresh-spec.sh", None): (refresh, "")})

    assert "develop-red" in fake.launched()


def test_4026_refresh_spec_exit_1_stops_it_before_any_launch(red):
    code, out, err, fake = red(answers={("refresh-spec.sh", None): (1, "")})

    assert (code, fake.names()) == (1, ["refresh-spec.sh"])
    assert out.splitlines()[-1] == "stopped at 1 refresh-spec.sh 12 .tdd/issue-12-spec.md exit 1"


@pytest.mark.parametrize("code, mode, launches", [(3, "", True), (0, "at-ledger\n", True), (0, "at-leaf\n", False),
                                                  (0, "now\n", False), (2, "", False)])
def test_4026_the_stop_check_before_develop_red(red, code, mode, launches):
    got, out, err, fake = red(answers={**DEVELOP_ONLY, ("stop-requested.sh", None): (code, mode)})

    assert ("develop-red" in fake.launched()) == launches
    if not launches:
        assert (got, fake.names()[-1]) == (2 if code == 2 else 1, "stop-requested.sh")
        assert out.splitlines()[-1].startswith("stopped at 1 stop-requested.sh")


@pytest.mark.parametrize("leaf", [1, 2])
def test_4026_a_develop_red_wait_exit_1_or_2_stops_it(red, leaf):
    code, out, err, fake = red(answers={("wait-leaf.sh", "develop-red"): (leaf, "")})

    assert (code, fake.names()[-1], out.splitlines()[-1]) == (
        leaf, "wait-leaf.sh", "stopped at 1 wait-leaf.sh develop-red exit %d" % leaf)


def test_4026_after_the_wait_it_checks_the_steps_cost_then_prints_the_reports_three_lines(red):
    code, out, err, fake = red(answers=DEVELOP_ONLY)

    names = fake.names()
    at = names.index("wait-leaf.sh")
    assert names[at + 1:at + 4] == ["step-cost.sh", "step-budget.sh", "extract-result.sh"]
    assert fake.call("step-cost.sh")[1] == (STEP,)
    assert fake.call("extract-result.sh")[4]["stdin"] == "{}\n"
    lines = out.splitlines()
    shown = lines.index("extract-result.sh < .tdd/develop-red.out exit 0")
    assert lines[shown + 1:shown + 4] == ["test_path=tests/test_a.py", "target_test=tests/test_a.py::test_one",
                                          "against_unmodified=FAILS"]
    assert "WHY: because" not in out and "{}" not in out


def test_4026_a_cost_over_the_step_budget_stops_it_at_the_cost_check_with_both_figures(red):
    code, out, err, fake = red(fake=Fake(cost="12.50\n"))

    assert (code, fake.names()[-1]) == (1, "step-budget.sh")
    assert out.splitlines()[-1] == "stopped at cost-check spent 12.50 over the step budget 12"


def test_4026_a_step_that_already_crossed_its_budget_goes_on_past_an_over_budget_figure(red):
    (red.wt / ".tdd" / "events.jsonl").write_text(
        json.dumps({"event": "step-over-budget", "step": STEP, "spent": "13", "budget": "12"}) + "\n")
    code, out, err, fake = red(fake=Fake(DEVELOP_ONLY, cost="12.50\n"))

    assert "extract-result.sh" in fake.names()


@pytest.mark.parametrize("cost, goes_on", [(3, True), (2, False)])
def test_4026_step_cost_exit_3_goes_on_and_exit_2_stops_it(red, cost, goes_on):
    code, out, err, fake = red(answers={**DEVELOP_ONLY, ("step-cost.sh", None): (cost, "")})

    assert ("extract-result.sh" in fake.names()) == goes_on
    if not goes_on:
        assert (code, out.splitlines()[-1].startswith("stopped at cost-check step-cost.sh")) == (2, True)


@pytest.mark.parametrize("step, against", [
    (STEP, "UNTESTABLE"),
    ("repair it ⟦ci-repair⟧", "PASSES"),
    ("port it: replaces 'case one' in tests/py/test_x.py ⟦replaces-case⟧ ⟦criterion 1⟧", "PASSES"),
])
def test_4026_passes_or_untestable_stops_it_with_exit_1(red, step, against):
    code, out, err, fake = red(step=step, fake=Fake(report=REPORT.replace("FAILS", against)))

    assert (code, fake.names()[-1]) == (1, "extract-result.sh")
    assert out.splitlines()[-1] == "stopped at 2 AGAINST_UNMODIFIED: " + against


HOLDS_TRACKED = "tests/test_b.py\ntests/test_c.py\ntests/b.test.ts\nveri/thing.py\n"


@pytest.mark.parametrize("covering", ["tests/test_b.py::test_two",
                                      "tests/b.test.ts::GET /x > answers a page | tests/test_c.py::test_three"])
def test_4770_holds_stops_it_with_exit_1_naming_the_covering_ids_git_tracks_and_no_verdict(red, covering):
    """PRD 044.2, #4907: a Red report saying HOLDS stops red-half with exit 1 naming its COVERING_TESTS: ids, checked
    against `git ls-files`, joined with ` | ` so an id holding spaces reaches the conductor whole (one no-space id comes
    out byte-identical), and launches no verdict-red: the conductor's holds-step.sh gate goes next."""
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\n" % covering
    (red.wt / "tests").mkdir()
    (red.wt / "tests" / "test_b.py").write_text("def test_two():\n    pass\n")
    (red.wt / "tests" / "test_c.py").write_text("def test_three():\n    pass\n")
    (red.wt / "tests" / "b.test.ts").write_text("describe('GET /x', () => {\n  it('answers a page', () => {});\n});\n")
    code, out, err, fake = red(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=report))

    assert code == 1, (out, err)
    assert out.splitlines()[-1] == "stopped at 2 COVERING_TESTS: " + covering
    assert "verdict-red" not in fake.launched()


@pytest.mark.parametrize("covering, refusal", [
    ("", "holds no id"),
    ("tests/test_z.py::test_nine", "tests/test_z.py is not tracked"),
    (" | ".join("tests/test_b.py::t%d" % i for i in range(6)), "holds 6 ids, at most 5"),
])
def test_4770_holds_whose_covering_ids_covering_tests_refuses_stops_it_with_exit_2(red, covering, refusal):
    """PRD 044.2: no id, an id whose path git does not track, or more than five, is no answer: exit 2, no verdict,
    the stop naming the refusal, the count first for more than five."""
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\n" % covering
    code, out, err, fake = red(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=report))

    assert code == 2, (out, err)
    assert out.splitlines()[-1] == "stopped at 2 COVERING_TESTS: " + refusal
    assert "verdict-red" not in fake.launched()


@pytest.mark.parametrize("line", ["TEST_PATH:", "TARGET_TEST:", "AGAINST_UNMODIFIED:"])
def test_4026_a_missing_report_line_stops_it_with_exit_2(red, line):
    report = "".join(part + "\n" for part in REPORT.splitlines() if not part.startswith(line))
    code, out, err, fake = red(fake=Fake(report=report))

    assert (code, fake.names()[-1]) == (2, "extract-result.sh")
    assert out.splitlines()[-1] == "stopped at 1 no %s line" % line


def test_6441_an_unrecognised_against_unmodified_value_stops_it_with_exit_2_and_launches_no_verdict(red):
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("FAILS", "MAYBE")))

    assert (code, fake.launched()) == (2, ["develop-red"]), (out, err)


def _after(fake, name, first=None):
    at = fake.calls.index(fake.call(name, first))
    return fake.calls[at + 1:]


def test_4026_the_prediction_gate_runs_on_the_report_into_the_verify_red_reason(red):
    code, out, err, fake = red()

    gate = fake.call("red-divergence.sh")
    assert gate[1] == (".tdd/red-prediction.md", ".tdd/red-run-output.txt")
    assert (gate[4]["stdin"], gate[4]["out"]) == ("{}\n", ".tdd/verify-red.reason")


@pytest.mark.parametrize("gate, stop", [(0, 1), (1, 1), (2, 2)])
def test_4026_a_prediction_gate_exit_0_1_or_2_stops_it_with_no_verifier(red, gate, stop):
    code, out, err, fake = red(answers={("red-divergence.sh", None): (gate, "")})

    assert (code, fake.names()[-1], "verdict-red" in fake.launched()) == (stop, "red-divergence.sh", False)
    assert out.splitlines()[-1].startswith("stopped at 2 red-divergence.sh")


def test_4026_an_ordinary_step_runs_no_unreplaced_check_and_no_except(red):
    code, out, err, fake = red()

    assert "unreplaced-cases.sh" not in fake.names()
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == ("check-earlier", ".tdd/issue-12.md", "--step", STEP)


def test_4026_a_replaces_case_step_checks_its_replaced_cases_and_excepts_each_from_the_earlier_check(red):
    code, out, err, fake = red(step=REPLACES)

    assert fake.call("unreplaced-cases.sh")[1] == (REPLACES, ".tdd/develop-red.out")
    assert fake.call("tests-frozen.sh", "check-earlier")[1] == (
        "check-earlier", ".tdd/issue-12.md", "--step", REPLACES, "--except", "case one", "--except", "case two")
    assert code == 0


@pytest.mark.parametrize("check", [1, 2])
def test_4026_an_unreplaced_cases_exit_1_or_2_stops_it_with_no_verifier(red, check):
    code, out, err, fake = red(step=REPLACES, answers={("unreplaced-cases.sh", None): (check, "")})

    assert (code, fake.names()[-1], "verdict-red" in fake.launched()) == (check, "unreplaced-cases.sh", False)


@pytest.mark.parametrize("check", [1, 2])
def test_4026_an_earlier_steps_check_exit_1_or_2_stops_it_with_no_verifier(red, check):
    code, out, err, fake = red(answers={("tests-frozen.sh", "check-earlier"): (check, "")})

    assert (code, fake.names()[-1], "verdict-red" in fake.launched()) == (check, "tests-frozen.sh", False)
    assert out.splitlines()[-1].startswith("stopped at 2 tests-frozen.sh check-earlier")


def test_4026_it_launches_verdict_red_with_red_2s_arguments_only(red):
    code, out, err, fake = red()

    launch = [c for c in fake.calls if c[0] == "detach-leaf.sh"][1]
    assert tuple(os.path.basename(a) if a.endswith(".sh") else a for a in launch[1]) == (
        "supervise.sh", "verdict-red", "run-verdict.sh", "--step", STEP, "--fast-cmd", "make unit",
        "--branch-base", BRANCH_BASE, "red",
        ".tdd/issue-12-spec.md", "tests/test_a.py", "tests/test_a.py::test_one")
    assert (launch[3]["VERI_TEST_CMD"], launch[3]["VERI_STEP"]) == ("make unit", STEP)
    assert (launch[4]["out"], launch[4]["err"]) == (".tdd/verify-red.reason", ".tdd/verify-red.err")
    assert [c[0] for c in _after(fake, "tests-frozen.sh", "check-earlier")[:4]] == [
        "stop-requested.sh", "detach-leaf.sh", "wait-leaf.sh", "step-cost.sh"]


def test_4375_a_missing_branch_base_record_stops_it_with_exit_2_naming_the_record_and_launches_no_verdict(red):
    code, out, err, fake = red(missing=("branch_base",))

    assert (code, out.splitlines()[-1], fake.launched()) == (
        2, "stopped at 2 branch-base record of issue 12", ["develop-red"])


@pytest.mark.parametrize("verdict", [1, 2])
def test_4026_a_verdict_of_1_or_2_stops_it_before_any_record_or_comment(red, verdict):
    code, out, err, fake = red(answers={("wait-leaf.sh", "verdict-red"): (verdict, "")})

    assert (code, out.splitlines()[-1]) == (verdict, "stopped at 2 wait-leaf.sh verdict-red exit %d" % verdict)
    assert not {"comment.sh", "red-setup.sh"} & set(fake.names())
    assert ("tests-frozen.sh", ("record",)) not in [(c[0], c[1][:1]) for c in fake.calls]


def test_4026_a_pass_records_the_frozen_tests_with_the_red_case_into_the_verify_red_reason(red):
    code, out, err, fake = red()

    record = fake.call("tests-frozen.sh", "record")
    assert record[1] == ("record", "--step", STEP, "--red-case", "tests/test_a.py::test_one", "tests/test_a.py")
    assert record[4]["out"] == ".tdd/verify-red.reason"
    assert fake.call("red-setup.sh")[1] == ("record", "12")


def test_4026_a_bare_target_test_is_joined_to_its_path_for_the_red_case(red):
    code, out, err, fake = red(fake=Fake(report=REPORT.replace("TARGET_TEST: tests/test_a.py::", "TARGET_TEST: ")))

    assert fake.call("tests-frozen.sh", "record")[1][4] == "tests/test_a.py::test_one"


@pytest.mark.parametrize("recorded", [1, 2])
def test_4026_a_record_exit_1_or_2_stops_it_before_any_comment(red, recorded):
    code, out, err, fake = red(answers={("tests-frozen.sh", "record"): (recorded, "")})

    assert (code, fake.names()[-1]) == (recorded, "tests-frozen.sh")


@pytest.mark.parametrize("porcelain", [" M src/a.py\n", "?? lib/b.py\n?? tests/test_a.py\n"])
def test_4026_a_production_path_in_the_tree_stops_it_at_3_tree_check_before_any_comment(red, porcelain):
    _pid(red, "111\nTue Nov 17 07:00:00 2026\n")
    red(answers={("wait-leaf.sh", "verdict-red"): (3, "")})
    code, out, err, fake = red(fake=Fake(porcelain=porcelain))

    assert (code, out.splitlines()[-1], "comment.sh" in fake.names()) == (1, "stopped at 3 tree-check", False)


def test_5358_a_fresh_red_on_a_tree_holding_a_production_path_stops_it_at_1_tree_check_and_launches_no_leaf(red):
    code, out, err, fake = red(fake=Fake(porcelain=" M skills/app/handler.py\n"))

    assert (code, out.splitlines()[-1], "detach-leaf.sh" in fake.names()) == (1, "stopped at 1 tree-check", False)


def test_4026_on_a_clean_path_it_posts_red_with_a_note_then_verify_red_and_settles_last(red):
    code, out, err, fake = red(answers={("refresh-spec.sh", None): (2, "")})

    comments = [c for c in fake.calls if c[0] == "comment.sh"]
    assert [c[1][:2] for c in comments] == [("12", "red"), ("12", "verify-red")]
    assert comments[0][1][2:] == ("--note-file", ".tdd/red-half-note.md")
    note = (red.wt / ".tdd" / "red-half-note.md").read_text()
    assert "capture" in note and "prediction matched" in note.lower()
    expected = ["step=" + STEP, "test_path=tests/test_a.py", "target_test=tests/test_a.py::test_one",
                "red_test_id=tests/test_a.py::test_one", "against_unmodified=FAILS"]
    assert code == 0
    assert (red.wt / ".tdd" / "issue-12-red-half").read_text().splitlines() == expected
    assert out.splitlines()[-len(expected):] == expected
    assert fake.names()[-1] == "comment.sh"


def test_4026_a_refreshed_spec_is_named_in_the_note(red):
    red()

    assert "refreshed" in (red.wt / ".tdd" / "issue-12-red-half").parent.joinpath("red-half-note.md").read_text()


HEAD_SHA = "5eed5eed5eed5eed5eed5eed5eed5eed5eed5eed"


def test_4779_before_launching_develop_red_it_records_the_head_it_launches_on_as_the_steps_start(red):
    """PRD 044 D9: the step's start, holds-step.sh's <step-start-sha> on a revised HOLDS, is the HEAD the Red leaf
    launched on, recorded with the step's text so a revise gates against it however far later attempts moved HEAD."""
    code, out, err, fake = red(answers={**DEVELOP_ONLY, ("git", "rev-parse"): (0, HEAD_SHA + "\n")})

    assert (red.wt / ".tdd" / "issue-12-step-start").read_text() == "step=%s\nsha=%s\n" % (STEP, HEAD_SHA)
    red_half = importlib.import_module("veri.red_half")
    assert (red_half.step_start(str(red.wt), "12", STEP), red_half.step_start(str(red.wt), "12", "two")) == (
        HEAD_SHA, "")


def test_4026_it_commits_and_ticks_nothing(red):
    code, out, err, fake = red()

    assert code == 0
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] not in (("status",), ("rev-parse",))]
    assert not {"tick-ledger.sh", "push-branch.sh"} & set(fake.names())
    assert "- [ ] " + STEP in (red.wt / ".tdd" / "issue-12.md").read_text()


def test_4026_with_red_switched_off_it_marks_the_skip_and_launches_no_verdict_red(red):
    (red.wt / ".tdd" / "issue-12-skip-verify").write_text("red\n")
    code, out, err, fake = red()

    assert (code, fake.launched()) == (0, ["develop-red"])
    mark = fake.call("event.sh")
    assert mark[1] == ("verify-red-skipped", "reason=switched-off")
    assert (mark[3]["VERI_ACTOR"], mark[3]["VERI_STEP"], mark[3]["VERI_ISSUE"]) == ("conductor", STEP, "12")
    assert (red.wt / ".tdd" / "verdict-red.exit").read_text().strip() == "skipped"
    assert [c[0] for c in _after(fake, "event.sh")][:2] == ["tests-frozen.sh", "red-setup.sh"]


def test_4026_it_launches_no_leaf_but_through_supervise(red):
    code, out, err, fake = red()

    assert not {"run-leaf.sh", "run-verdict.sh", "claude", "supervise.sh"} & set(fake.names())
    assert fake.launched() == ["develop-red", "verdict-red"]


def test_4026_it_writes_no_bail_and_resets_nothing_on_a_stop(red):
    code, out, err, fake = red(answers={("wait-leaf.sh", "verdict-red"): (1, "")})

    assert not {"classify-bail.sh", "preflight-refused.sh", "event.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("reset",), ("clean",))]


# Inner calls the Red section does not name, each by name with its reason.
NAMED_ELSEWHERE = {
    "stop-requested.sh": "FC8: the stop check *Launching a leaf* states before every leaf, which Red defers to",
    "step-budget.sh": "RH4: the budget *The step's cost check* weighs step-cost.sh's figure against",
    "extract-result.sh": "FC2: *Launching a leaf* reads a leaf's report only through it",
    "discard-passing.sh": "RD15: a plain step's PASSES continues at PIN.md, which RED.md leaves it to",
}


def test_4026_every_inner_call_in_the_ordered_list_is_a_script_the_red_section_names():
    from pathlib import Path
    red_half = importlib.import_module("veri.red_half")
    red_md = (Path(red_half.__file__).resolve().parents[2] / "RED.md").read_text()
    section = red_md[red_md.index("## Red — one failing test"):]

    assert [name for name in red_half.CALLS if "$S/" + name not in section and name not in NAMED_ELSEWHERE] == []


def test_4443_a_go_red_step_is_exit_2_before_any_inner_call(red):
    code, out, err, fake = red(step="Go-red guard: probe `a.py` `x` → `y` on `t.py::c` ⟦go-red⟧ ⟦criterion 1⟧")

    assert (code, fake.calls) == (2, [])
    assert "a step its prose runs" in err


def test_6735_a_needs_value_report_stops_it_naming_the_value_and_why_with_no_verifier(red):
    line = "NEEDS_VALUE: the release date of v2 | the repository does not hold it"

    code, out, err, fake = red(fake=Fake(report=line + "\n"))

    assert (code, out.splitlines()[-1]) == (1, "stopped at 2 " + line), err
    assert fake.launched() == ["develop-red"]


def test_6735_a_needs_value_line_wins_over_a_holds_or_passes_answer_in_the_same_report(red):
    line = "NEEDS_VALUE: the release date of v2 | the repository does not hold it"
    (red.wt / "tests").mkdir()
    (red.wt / "tests" / "test_b.py").write_text("def test_two():\n    pass\n")
    answers = ("AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: tests/test_b.py::test_two\n",
               "TEST_PATH: tests/test_a.py\nTARGET_TEST: test_x\nAGAINST_UNMODIFIED: PASSES\n")

    stops = []
    for answer in answers:
        code, out, err, fake = red(fake=Fake({("git", "ls-files"): (0, HOLDS_TRACKED)}, report=answer + line + "\n"))
        stops.append((code, out.splitlines()[-1], fake.launched()))

    assert stops == [(1, "stopped at 2 " + line, ["develop-red"])] * 2
