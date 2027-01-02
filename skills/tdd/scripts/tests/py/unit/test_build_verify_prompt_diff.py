"""In-process cases for veri/build_verify_prompt.py: the diff prompt, its refusals and its per-mark fragments."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import (
    USAGE,
    make_spec,
    tracked_tree,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


@pytest.fixture
def spec(tmp_path):
    return make_spec(tmp_path)


DIFF_STEP = "the dead counted line in the status suite is gone ⟦diff-checked⟧ ⟦criterion 5⟧"


DIFF_BASE = "0123abcdef"


STEP_BASE = "4567abcdef"


def hex_message(label, value):
    return f"build-verify-prompt: diff needs {label} as 7-40 lowercase hex characters, got '{value}'"


def diff_refusal_problems(run_cli, module, label, want, argv):
    code, out, err = run_cli(module, argv)
    first = err.split("\n")[0]
    problems = []
    if code != 2:
        problems.append(f"{label} exited {code}, want 2")
    if out != "":
        problems.append(f"{label} printed {len(out.encode('utf-8', 'surrogateescape'))} bytes, want none")
    if first != want:
        problems.append(f"{label}'s first stderr line is '{first}', want '{want}'")
    return problems


def test_995_diff_with_fast_cmd_refuses_a_non_hex_base_a_missing_step_and_a_bad_step_base_each_with_exit_2_and_its_own_message(
        tmp_path, spec, run_cli, build_verify_prompt):
    fc = ["--fast-cmd", "make unit"]
    step = ["--step", DIFF_STEP]
    problems = []
    for label, want, argv in (
            ("diff with a non-hex base",
             "build-verify-prompt: --branch-base needs 7-40 lowercase hex characters, got 'tidied the helper'",
             [*step, *fc, "--branch-base", "tidied the helper", "diff", spec, STEP_BASE]),
            ("diff with no --step", "build-verify-prompt: diff needs --step '<STEP>'",
             [*fc, "--branch-base", DIFF_BASE, "diff", spec, DIFF_BASE]),
            ("diff with no step base", USAGE.decode().split("\n")[0],
             [*step, *fc, "--branch-base", DIFF_BASE, "diff", spec]),
            ("diff with a non-hex step base", hex_message("<step-base-sha>", "tidied the helper"),
             [*step, *fc, "--branch-base", DIFF_BASE, "diff", spec, "tidied the helper"]),
            ("diff with an uppercase step base", hex_message("<step-base-sha>", "4567ABCDEF"),
             [*step, *fc, "--branch-base", DIFF_BASE, "diff", spec, "4567ABCDEF"]),
            ("diff with a 6-character step base", hex_message("<step-base-sha>", "4567ab"),
             [*step, *fc, "--branch-base", DIFF_BASE, "diff", spec, "4567ab"])):
        problems += diff_refusal_problems(run_cli, build_verify_prompt, label, want, argv)

    assert problems == []


def test_1041_diff_with_fast_cmd_refuses_an_extra_positional_argument_with_exit_2_and_the_extra_argument_message(
        tmp_path, spec, run_cli, build_verify_prompt):

    problems = diff_refusal_problems(
        run_cli, build_verify_prompt, "diff with an extra positional", "build-verify-prompt: too many arguments",
        ["--step", DIFF_STEP, "--fast-cmd", "make unit", "--branch-base", DIFF_BASE, "diff", spec, DIFF_BASE, DIFF_BASE,
         "extra"])

    assert problems == []


def test_3104_supersede_base_that_is_not_lowercase_hex_exits_2_and_prints_no_prompt(
        tmp_path, run_cli, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")

    for value in ("zz", "0123ABC", "012345", "0123abc\nrationale", "0123abc" + "0" * 34):
        code, out, err = run_cli(build_verify_prompt, [
            "--step", "s", "--fast-cmd", "m", "--supersede-base", value,
            "--branch-base", "0123abc", "diff", str(spec), "0123abd"])

        assert (code, out) == (2, "")
        assert "--supersede-base" in err
        assert "7-40 lowercase hex characters" in err


def test_frozen_edit_diff_prompt_judges_the_snapshot_pair_against_what_verify_red_judged_not_the_supersede_fragment_4730(
        tmp_path, run_cli, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    sha = "abcdef1234567"

    code, out, _ = run_cli(build_verify_prompt, [
        "--step", "s", "--fast-cmd", "m", "--frozen-edit", sha,
        "--branch-base", "0123abc", "diff", str(spec), "0123abd"])
    flat = " ".join(out.split())

    assert code == 0
    assert f"git diff {sha}~1 {sha}" in flat
    assert "keeps or strengthens what each edited case asserted when verify-red judged it" in flat
    assert "an assertion loosened, removed or narrowed, an expected value changed" in flat
    assert "no reason to REJECT" in flat
    assert "recorded Red case are outside the diff under judgement and are no reason to REJECT" not in flat
    assert "{{" not in flat


def test_frozen_edit_exits_2_off_the_diff_phase_beside_supersede_base_or_when_not_lowercase_hex_4730(
        tmp_path, run_cli, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    tail = ["--branch-base", "0123abc", "diff", str(spec), "0123abd"]

    for value in ("zz", "0123ABC", "0123abc\nrationale"):
        code, out, err = run_cli(build_verify_prompt, ["--step", "s", "--fast-cmd", "m", "--frozen-edit", value, *tail])
        assert (code, out) == (2, "")
        assert "--frozen-edit needs 7-40 lowercase hex characters" in err
    code, out, err = run_cli(build_verify_prompt, ["--step", "s", "--fast-cmd", "m", "--frozen-edit", "abcdef1",
                                                   "--supersede-base", "abcdef2", *tail])
    assert (code, out) == (2, "")
    assert "pass one" in err
    code, out, err = run_cli(build_verify_prompt, ["--step", "s", "--fast-cmd", "m", "--frozen-edit", "abcdef1",
                                                   "--branch-base", "0123abc", "green", str(spec), "t.py"])
    assert (code, out) == (2, "")
    assert "--frozen-edit is the diff phase's alone, not green's" in err


def test_main_renders_a_diff_prompt_naming_a_unit_whose_skill_edit_step_ran_author_less_as_already_present_3404(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1, "awake": 1, "issue": "3404", "actor": "", "phase": "", "step": "", '
        '"event": "skill-edit-no-author", "attempt": "", "skill_commit": "", "unit": "skills/tdd/SCRIPTS.md"}\n')
    spec = tmp_path / "spec.md"
    spec.write_text("spec\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "3404")

    code = build_verify_prompt.main(["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", str(spec), "4567def"])
    out, _ = capsysbinary.readouterr()
    prompt = re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    assert (code, "skills/tdd/SCRIPTS.md" in prompt, "already present" in prompt) == (0, True, True)


def test_main_lists_only_this_issues_named_author_less_units_sorted_past_an_unreadable_log_line_and_only_in_a_diff_prompt_3404(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    def event(issue, unit):
        unit_field = f', "unit": "{unit}"' if unit is not None else ""
        return ('{"ts": 1, "awake": 1, "issue": "%s", "actor": "", "phase": "", "step": "", '
                '"event": "skill-edit-no-author", "attempt": "", "skill_commit": ""%s}\n' % (issue, unit_field))

    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        event("3404", "skills/tdd/b-unit.md") + "not json at all\n" + event("9999", "skills/tdd/foreign-unit.md")
        + event("3404", None) + event("3404", "skills/tdd/a-unit.md"))
    spec = tmp_path / "spec.md"
    spec.write_text("spec\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "3404")

    def rendered(*phase_args):
        code = build_verify_prompt.main(["--step", "s", "--fast-cmd", "make unit", *phase_args])
        out, _ = capsysbinary.readouterr()
        return code, re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    code, diff = rendered("--branch-base", "0123abc", "diff", str(spec), "4567def")
    green_code, green = rendered("green", str(spec), "tests/py/test_x.py", "test_x")

    assert (code, green_code) == (0, 0)
    assert (
        "- skills/tdd/a-unit.md - skills/tdd/b-unit.md" in diff,
        "foreign-unit" in diff,
        "already present" in green,
        "a-unit" in green,
    ) == (True, False, False, False)


def test_main_renders_a_diff_prompt_without_the_author_less_block_when_the_log_holds_no_event_for_this_issue_3404(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text(
        '{"ts": 1, "awake": 1, "issue": "9999", "actor": "", "phase": "", "step": "", '
        '"event": "skill-edit-no-author", "attempt": "", "skill_commit": "", "unit": "skills/tdd/SCRIPTS.md"}\n')
    spec = tmp_path / "spec.md"
    spec.write_text("spec\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "3404")

    code = build_verify_prompt.main(["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", str(spec), "4567def"])
    out, _ = capsysbinary.readouterr()
    prompt = re.sub(r"\s+", " ", out.decode("utf-8", "surrogateescape"))

    assert (code, "already present" in prompt, "skills/tdd/SCRIPTS.md" in prompt) == (0, False, False)


def test_main_keeps_leaf_output_and_reason_files_out_of_a_diff_prompt_that_carries_the_author_less_block_3404(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    tdd = tmp_path / ".tdd"
    tdd.mkdir()
    (tdd / "events.jsonl").write_text(
        '{"ts": 1, "awake": 1, "issue": "3404", "actor": "", "phase": "", "step": "", '
        '"event": "skill-edit-no-author", "attempt": "", "skill_commit": "", "unit": "skills/tdd/SCRIPTS.md"}\n')
    (tdd / "issue-3404-step3-develop.out").write_text("ZEBRA-RATIONALE-OUT the developer reasoned thus\n")
    (tdd / "issue-3404-step3-develop.reason").write_text("ZEBRA-RATIONALE-REASON because it was upstream\n")
    spec = tmp_path / "spec.md"
    spec.write_text("spec\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_ISSUE", "3404")

    code = build_verify_prompt.main(["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", str(spec), "4567def"])
    out, _ = capsysbinary.readouterr()
    prompt = out.decode("utf-8", "surrogateescape")

    assert (code, "already present" in " ".join(prompt.split()), "ZEBRA-RATIONALE" in prompt) == (0, True, False)


LINT_STEP = "make `ruff check .` pass: E501 line too long ⟦diff-checked⟧ ⟦lint-repair⟧ ⟦added⟧ ⟦criterion 2⟧"


def lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, step, claude_md=b"veri: lint: `ruff check --quiet .`\n", env=None):
    repo = tmp_path / "repo"
    repo.mkdir(exist_ok=True)
    if claude_md is not None:
        (repo / "CLAUDE.md").write_bytes(claude_md)
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"the spec\n")
    monkeypatch.chdir(repo)
    return run_cli(build_verify_prompt, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", str(spec), "4567def"],
                   env=env)


def test_4123_a_lint_repair_diff_prompt_names_the_declared_lint_command_and_tells_the_verifier_to_run_it(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    code, out, err = lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, LINT_STEP)

    words = " ".join(out.split())
    assert (code, err) == (0, "")
    assert "Run the repo's declared lint command, `ruff check --quiet .`," in words
    assert "REJECT, naming its first finding, while it exits non-zero" in words
    assert "{{" not in out


def test_4123_a_diff_prompt_for_a_step_without_the_lint_repair_mark_names_no_lint_command(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    for step in ("the dead line is gone ⟦diff-checked⟧ ⟦criterion 2⟧",
                 "explain why ⟦lint-repair⟧ ends a lint repair step ⟦diff-checked⟧ ⟦criterion 2⟧"):
        code, out, err = lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, step)

        assert (code, err, "ruff check --quiet ." in out, "declared lint command" in out, "{{" in out) == (
            0, "", False, False, False), step


def test_4123_a_lint_repair_diff_prompt_with_no_declared_lint_command_exits_2_printing_nothing(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    for claude_md in (None, b"veri: all tests: make test\n"):
        code, out, err = lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, LINT_STEP, claude_md=claude_md)

        assert (code, out) == (2, ""), claude_md
        assert err == ("build-verify-prompt: a lint-repair step needs the repo's declared lint command, and its CLAUDE.md"
                       " declares no `veri: lint:` line\n")


def test_6483_a_lint_repair_step_outside_the_diff_phase_renders_with_no_declared_lint_command(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    repo = tmp_path / "repo"
    repo.mkdir()
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"the spec\n")
    monkeypatch.chdir(repo)
    suite = "tests/test_a.py"

    code, out, err = run_cli(build_verify_prompt, ["--step", LINT_STEP, "--fast-cmd", "make unit", "green", str(spec),
                                                   suite, "test_a"])

    assert (code, err, "## Phase: verify-green" in out) == (0, "", True)


def test_4123_build_verify_prompt_keeps_its_usage_line_and_options_and_reads_the_lint_command_from_no_environment(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    assert build_verify_prompt.USAGE.encode() + b"\n" == USAGE
    _, plain, _ = lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, LINT_STEP)
    ambient = {name: "echo injected" for name in ("VERI_LINT", "VERI_LINT_CMD", "LINT", "LINT_CMD", "VERI_LINT_COMMAND")}
    _, with_env, _ = lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, LINT_STEP, env=ambient)
    code, out, err = run_cli(build_verify_prompt, ["--lint", "echo injected", "--step", LINT_STEP, "--fast-cmd", "m",
                                                   "--branch-base", "0123abc", "diff", str(tmp_path / "spec.md"), "4567def"])

    assert (with_env == plain, "injected" in with_env, code, out) == (True, False, 2, "")


def test_diff_prompt_of_a_retire_pins_step_judged_against_a_supersede_base_keeps_the_supersede_paragraph_6574(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    case_deletions = importlib.import_module("veri.case_deletions")
    monkeypatch.setattr(case_deletions, "surround_added", set)
    monkeypatch.setattr(case_deletions, "cases_at_commit", lambda sha: set())
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")
    supersede = (SCRIPTS / "prompts" / "_verify-diff-supersede.md").read_text()

    code, out, err = run_cli(build_verify_prompt, ["--step", "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧",
                                                   "--fast-cmd", "make unit", "--supersede-base", "abcdef1",
                                                   "--branch-base", "0123abc", "diff", str(spec), "4567def"],
                             cwd=tmp_path)

    assert (code, supersede.replace("{{SUPERSEDE_BASE}}", "abcdef1").strip("\n") in out) == (0, True), err


def test_6660_the_diff_prompt_carries_the_extra_code_fragment_for_an_extra_code_step_only(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    path = SCRIPTS / "prompts" / "_verify-diff-extra-code.md"
    fragment = path.read_text().rstrip("\n") if path.exists() else None
    extra = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    reasoned = "fix what verify-branch rejected: a cam sticks ⟦diff-checked⟧ ⟦branch-repair⟧"
    unmarked = extra.replace(" ⟦branch-repair⟧", "")
    plain = "the dead line is gone ⟦diff-checked⟧ ⟦criterion 2⟧"

    renders = [lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, step)
               for step in (extra, reasoned, unmarked, plain)]

    assert [(code, fragment is not None and fragment in out) for code, out, _ in renders] == [
        (0, True), (0, False), (0, False), (0, False)]


def test_6741_the_diff_prompt_carries_the_early_code_fragment_for_an_early_code_step_only(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    path = SCRIPTS / "prompts" / "_verify-diff-early-code.md"
    fragment = path.read_text().rstrip("\n") if path.exists() else None
    made = importlib.import_module("veri.early_code").step("a cam lifts ⟦criterion 2⟧") + " ⟦added⟧ ⟦criterion 2⟧"
    worded = "the spring's unused branch is gone ⟦early-code⟧ ⟦diff-checked⟧ ⟦criterion 2⟧"
    quoting = "drop the ⟦early-code⟧ sentence from the notes ⟦diff-checked⟧ ⟦criterion 2⟧"
    plain = "the dead line is gone ⟦diff-checked⟧ ⟦criterion 2⟧"

    renders = [lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, step)
               for step in (made, worded, quoting, plain)]

    assert [(code, fragment is not None and fragment in out) for code, out, _ in renders] == [
        (0, True), (0, True), (0, False), (0, False)]


def test_6661_the_diff_prompt_of_a_retire_pins_step_is_a_plain_diff_checked_steps_and_reads_no_pin_from_git(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    case_deletions = importlib.import_module("veri.case_deletions")
    pin, reads = ("tests/test_pins.py", "test_pins_reader"), []
    monkeypatch.setattr(case_deletions, "surround_added", lambda: reads.append("surround_added") or {pin})
    monkeypatch.setattr(case_deletions, "cases_at_commit", lambda sha: reads.append("cases_at_commit") or {pin})
    codes, prompts = [], []

    for step in ("delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧", "delete the pins ⟦diff-checked⟧"):
        code, out, _ = lint_render(tmp_path, monkeypatch, run_cli, build_verify_prompt, step)
        codes.append(code)
        prompts.append(out.replace(step, "STEP"))

    assert (codes, prompts[0] == prompts[1], reads) == ([0, 0], True, [])


def test_6715_the_extra_code_verify_prompt_lists_the_ledgers_removed_behaviours_without_their_reasons(
        tmp_path, monkeypatch, run_cli, build_verify_prompt):
    fragment = (SCRIPTS / "prompts" / "_verify-diff-extra-code.md").read_text().rstrip("\n")
    extra_code = importlib.import_module("veri.extra_code")
    removed = ["a cam lifts", "the gauge reads psi | bar"]
    needed = "a sluice opens"
    elsewhere = "a lever locks"
    plan = "# Plan for #12\n\n- [x] %s\n\n## Extra code this run removed\n\n%s"
    beside = tmp_path / "run"
    beside.mkdir()
    spec = beside / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    (beside / "issue-12.md").write_text(plan % (
        extra_code.step([*removed, needed]),
        "- %s | QUOIN asks for it nowhere\n- %s | TENON is unnamed | MORTISE too\n" % tuple(removed)))
    (tmp_path / "issue-12.md").write_text(plan % (
        extra_code.step([elsewhere]), "- %s | nothing asks for it\n" % elsewhere))
    monkeypatch.chdir(tmp_path)

    code, out, err = run_cli(build_verify_prompt, [
        "--step", extra_code.step(["a spring recoils"]), "--fast-cmd", "make unit", "--branch-base", "0123abc",
        "diff", str(spec), "4567def"])

    after = out.partition(fragment)[2]
    assert (code, [behaviour in after for behaviour in [*removed, needed]],
            [word for word in ("QUOIN", "TENON", "MORTISE", elsewhere) if word in out]) == (
                0, [True, True, False], []), err


@pytest.mark.parametrize(("behaviours", "closed", "section"), [
    (["a spring recoils"], None, ""),
    (["a spring recoils"], ["a cam lifts"], ""),
    (None, ["a cam lifts"], "\n## Extra code this run removed\n\n- a cam lifts | nothing asks for it\n"),
], ids=["extra-code-no-section", "extra-code-all-needed", "other-step-with-section"])
def test_6715_the_diff_verify_prompt_lists_no_removed_behaviour_and_is_the_same_as_with_no_ledger(
        tmp_path, monkeypatch, run_cli, build_verify_prompt, behaviours, closed, section):
    extra_code = importlib.import_module("veri.extra_code")
    step = extra_code.step(behaviours) if behaviours else "a lever locks ⟦diff-checked⟧"
    spec = tmp_path / "issue-12-spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    ledger = tmp_path / "issue-12.md"
    done = "- [x] %s\n" % extra_code.step(closed) if closed else ""
    ledger.write_text("# Plan for #12\n\n%s- [ ] %s\n%s" % (done, step, section))
    monkeypatch.chdir(tmp_path)

    def prompt():
        return run_cli(build_verify_prompt, ["--step", step, "--fast-cmd", "make unit", "--branch-base", "0123abc",
                                             "diff", str(spec), "4567def"])

    code, with_ledger, err = prompt()
    ledger.unlink()
    bare_code, without_ledger, _ = prompt()

    assert (code, bare_code) == (0, 0), err
    assert with_ledger == without_ledger
