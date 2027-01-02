"""In-process cases for the later phases of veri/build_develop_prompt.py."""
import importlib
import os
import re

import pytest

from conftest import SCRIPTS

NAMED_REVISABLE = {"migrate", "contract-a", "contract-b", "rebase"}


def want_revise(module, capsysbinary):
    capsysbinary.readouterr()
    assert module.main(["revise", "<unknown>", "spec", "s", "c", "reason"]) == 2
    err = capsysbinary.readouterr().err
    want = re.search(rb"\(want ([^)]*)\)", err).group(1).decode()
    assert NAMED_REVISABLE <= set(want.split("|"))
    return want


def revisable_phases(module, capsysbinary):
    return want_revise(module, capsysbinary).split("|")


@pytest.fixture(autouse=True)
def runs_issue_number(monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "3123")


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def _spec(tmp_path, extra=""):
    spec = tmp_path / "spec.md"
    spec.write_text('zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux" — see {ref}\\n done.\n' + extra)
    return str(spec)


def test_4118_develop_green_names_every_catalogue_smell_and_refactoring_and_carries_none_of_their_thresholds(
        tmp_path, run_cli, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_text("the spec\n")
    rows = [line.split("|")[1:4] for line in (SCRIPTS.parent / "SMELLS.md").read_text().splitlines()
            if line.startswith("| ")][1:]
    smells = [cells[0].strip() for cells in rows if cells[0].strip() != "---"]
    refactorings = {name.strip() for cells in rows for name in cells[2].split(",") if name.strip() and "-" not in name}
    thresholds = [cells[1].strip() for cells in rows if cells[0].strip() != "---"]

    code, out, err = run_cli(build_develop_prompt, ["green", str(spec), "a step ⟦criterion 1⟧", "make test",
                                                    "t.sh", "case", "make unit"])

    assert (code, err) == (0, "")
    assert [name for name in smells if name not in out] == [] and len(smells) >= 15
    assert sorted(name for name in refactorings if name not in out) == []
    assert [text for text in thresholds if text in out] == []
    assert ("Met when" in out, "{{" in out) == (False, False)


def test_4111_renders_develop_break_md_for_the_break_phase_and_a_revise_of_break_that_leaves_the_tests_as_they_are(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n\n## Legacy\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REASON: the sprout also renamed a parameter the callers pass by keyword\n")
    step = "wrap parse() in src/parse.py:10-80 through the `parse` CLI \u27e6phases: seam,surround\u27e7 \u27e6criterion 1\u27e7"
    none = (SCRIPTS / "prompts" / "_develop-test-rewrite-none.md").read_bytes().rstrip(b"\n")

    code = build_develop_prompt.main(["break", str(spec), step, "make test"])
    out, err = capsysbinary.readouterr()
    short = build_develop_prompt.main(["break", str(spec), step])
    short_err = capsysbinary.readouterr().err
    build_develop_prompt.main(["break"])
    wanted = int(re.search(rb"break needs (\d+) arguments", capsysbinary.readouterr().err).group(1))
    revised = build_develop_prompt.main(["revise", "break", str(spec), step, "make test", str(reason)])
    revise_out, revise_err = capsysbinary.readouterr()

    assert (code, err, b"## Phase: develop-break" in out, step.encode() in out) == (0, b"", True, True)
    assert (short, b"break needs 4 arguments" in short_err) == (2, True)
    assert (revised, revise_err, b"(redoing break)" in revise_out, b"renamed a parameter" in revise_out,
            none in revise_out) == (0, b"", True, True, True)
    assert ("break" in build_develop_prompt.PHASES, wanted,
            "break" in revisable_phases(build_develop_prompt, capsysbinary)) == (True, 4, True)



def test_4577_cli_refactor_given_an_unreadable_pairs_file_is_refused_naming_it_with_no_stdout(
        tmp_path, run_cli, build_develop_prompt):
    pairs = str(tmp_path / "absent-pairs.txt")

    code, out, err = run_cli(build_develop_prompt, ["refactor", _spec(tmp_path), "s", "make test", "a.py", pairs])

    assert (code, out, err) == (2, "", f"build-develop-prompt: cannot read '{pairs}'\n")


def test_main_asks_for_test_path_and_target_test_lines_in_a_revise_prompt_only_when_redoing_red_4779(
        tmp_path, capsysbinary, build_develop_prompt):
    """A HOLDS step's develop-red.out names no test, so a red revise that writes one names it in its own report."""
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    seen = {}
    for revised in ("red", "green", "refactor"):
        code = build_develop_prompt.main(["revise", revised, str(spec), "s", "make test", str(reason)])
        lines = capsysbinary.readouterr().out.splitlines()
        format_line = next(line for line in lines if line.startswith(b"REPORT-FORMAT revise |"))
        seen[revised] = (code, [line.split(b":")[0] for line in lines if line.startswith((b"TEST_PATH:", b"TARGET_TEST:"))],
                         b" TEST_PATH:? TARGET_TEST:?" in format_line)

    assert seen == {"red": (0, [b"TEST_PATH", b"TARGET_TEST"], True),
                    "green": (0, [], False), "refactor": (0, [], False)}


def test_main_renders_the_rebase_prompt_naming_the_pre_existing_rerun_of_each_red_file_on_the_pre_rebase_sha_5127(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    code = build_develop_prompt.main(["rebase", str(spec), "step", "make test", "89abcde", "fedcba9", "a.sh"])
    out, _ = capsysbinary.readouterr()
    rerun = os.fsencode(str(SCRIPTS / "suite-red-resume.sh")) + b" pre-existing fedcba9 "
    assert (code, rerun in out, b"{{" in out) == (0, True, False)


def test_main_renders_affected_suites_as_the_absolute_path_of_the_scripts_dir_script_issue_5259(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    scripts_dir = os.path.dirname(os.path.dirname(os.path.abspath(build_develop_prompt.__file__)))
    absolute = os.fsencode(os.path.join(scripts_dir, "affected-suites.sh"))
    step = 'QWIXTLE: zorblat quuxes ⟦criterion 1⟧'

    code = build_develop_prompt.main(["red", str(spec), step, "make test"])
    out, _ = capsysbinary.readouterr()
    bare = re.findall(rb"(?<!/)affected-suites\.sh", out)

    assert (code, bare, absolute in out, os.access(absolute, os.X_OK)) == (0, [], True, True)


def test_main_renders_tests_frozen_as_the_absolute_path_of_the_scripts_dir_script_issue_5259(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    scripts_dir = os.path.dirname(os.path.dirname(os.path.abspath(build_develop_prompt.__file__)))
    absolute = os.fsencode(os.path.join(scripts_dir, "tests-frozen.sh"))

    code = build_develop_prompt.main(["revise", "red", str(spec), "step", "make test", str(reason)])
    out, _ = capsysbinary.readouterr()
    bare = re.findall(rb"(?<!/)tests-frozen\.sh", out)

    assert (code, bare, absolute in out, os.access(absolute, os.X_OK)) == (0, [], True, True)


def test_main_5593_a_revise_green_prompt_does_not_hand_over_a_test_text_finding_as_a_fix_but_names_it_frozen_test_text(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REJECT\nTEST_TEXT: tests/e2e/step.spec.ts:7\nveri/prod.py:12 a value is untested\n"
                       b"VERDICT: REJECT\n")

    code = build_develop_prompt.main(["revise", "green", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    lines = out.decode().splitlines()
    cited = [line for line in lines if "tests/e2e/step.spec.ts:7" in line]
    assert (code, err, "veri/prod.py:12 a value is untested" in lines, "TEST_TEXT: tests/e2e/step.spec.ts:7" in lines,
            bool(cited) and all("frozen" in line.lower() for line in cited)) == (0, b"", True, False, True)


def test_main_5593_an_exhausted_prompt_does_not_hand_over_a_test_text_finding_as_a_fix_but_names_it_frozen_test_text(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"REJECT\nTEST_TEXT: tests/e2e/step.spec.ts:7\nveri/prod.py:12 a value is untested\n"
                       b"VERDICT: REJECT\n")

    code = build_develop_prompt.main(["exhausted", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    lines = out.decode().splitlines()
    cited = [line for line in lines if "tests/e2e/step.spec.ts:7" in line]
    assert (code, err, "veri/prod.py:12 a value is untested" in lines, "TEST_TEXT: tests/e2e/step.spec.ts:7" in lines,
            bool(cited) and all("frozen" in line.lower() for line in cited)) == (0, b"", True, False, True)


def test_main_builds_a_rebase_revise_prompt_non_empty_with_no_unfilled_placeholder_5946(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"zorblat kept only one side of a.sh\n")

    code = build_develop_prompt.main(["revise", "rebase", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    headings = [line for line in out.splitlines() if line.startswith(b"## Phase: ")]
    handed = out.partition(b"\n### The verifier's rejection reason (address exactly this)\n\n")[2].split(b"\n\n### ")[0]
    assert (code, err, headings, handed, re.findall(rb"\{\{[^}]*\}\}", out)) == (
        0, b"", [b"## Phase: develop-revise (redoing rebase)"], b"zorblat kept only one side of a.sh", [])


def test_main_5943_renders_a_cover_prompt_naming_the_test_command_inside_the_numbered_steps(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")

    code = build_develop_prompt.main(["cover", str(spec), "zorblat frobs a nitz", "zorblat-suite --all-tiers"])

    out, _ = capsysbinary.readouterr()
    steps = out.split(b"\n### What to do\n", 1)[1].split(b"\n### Report", 1)[0]
    assert (code, b"zorblat-suite --all-tiers" in steps) == (0, True)


def test_main_6324_renders_a_breaks_prompt_with_the_shared_rules_the_step_and_the_component_files_declaring_mutant_lines_and_no_suite(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    report_formats = importlib.import_module("veri.report_formats")
    build_develop_prompt.main(["seam", str(spec), "s", "make test"])
    shared = capsysbinary.readouterr().out.split(b"## Phase:", 1)[0]

    code = build_develop_prompt.main(["breaks", str(spec), "zorblat frobs a nitz", "make test",
                                      "src/zorblat.py\nsrc/nitz.py"])

    out, err = capsysbinary.readouterr()
    assert (code, err) == (0, b"")
    declared = [(found["name"], found["keys"], found["suite"]) for found in report_formats.parse(out.decode())]
    assert (out.startswith(shared), b"zorblat frobs a nitz" in out, b"src/zorblat.py\nsrc/nitz.py" in out,
            declared, re.findall(rb"\{\{[^}]*\}\}", out)) == (
        True, True, True, [("breaks", ["MUTANT:"], "exempt")], [])


def test_main_6326_renders_a_legacy_prompt_with_the_shared_rules_the_spec_the_whole_ledger_and_the_test_command_and_no_step_declaring_function_and_mutation_lines_and_no_suite(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\nfrob the quux\n")
    plan = b"- [ ] zorblat frobs a nitz\n- [ ] nitz drops a quux"
    ledger = tmp_path / "ledger.md"
    ledger.write_bytes(plan + b"\n")
    report_formats = importlib.import_module("veri.report_formats")
    build_develop_prompt.main(["seam", str(spec), "s", "make test"])
    shared = capsysbinary.readouterr().out.split(b"## Phase:", 1)[0]

    code = build_develop_prompt.main(["legacy", str(spec), "zorblat-suite --all-tiers", str(ledger)])

    out, err = capsysbinary.readouterr()
    assert (code, err) == (0, b"")
    declared = [(found["keys"], found["suite"]) for found in report_formats.parse(out.decode())]
    build_develop_prompt.main(["bogus"])
    refused = capsysbinary.readouterr().err
    listed = (SCRIPTS / "prompts" / "REQUIREMENTS.md").read_bytes().splitlines()
    assert (out.startswith(shared), b"frob the quux" in out, plan in out, b"zorblat-suite --all-tiers" in out,
            declared, re.findall(rb"\{\{[^}]*\}\}", out), b"|test-quality|legacy|" in refused,
            b"## skills/tdd/scripts/prompts/develop-legacy.md" in listed) == (
        True, True, True, True, [(["FUNCTION:", "MUTATION:", "PROOF:"], "exempt")], [], True, True)


def test_6326_cli_legacy_given_an_unreadable_ledger_exits_2_with_no_stdout(tmp_path, run_cli, build_develop_prompt):
    ledger = str(tmp_path / "absent-ledger.md")

    code, out, err = run_cli(build_develop_prompt, ["legacy", _spec(tmp_path), "make test", ledger])

    assert (code, out, ledger in err) == (2, "", True)


def test_6326_cli_legacy_short_of_its_ledger_file_exits_2_saying_legacy_needs_4_arguments_got_3(
        tmp_path, run_cli, build_develop_prompt):
    code, out, err = run_cli(build_develop_prompt, ["legacy", _spec(tmp_path), "make test"])

    assert (code, out, err.splitlines()[:1]) == (2, "", ["build-develop-prompt: legacy needs 4 arguments, got 3"])
