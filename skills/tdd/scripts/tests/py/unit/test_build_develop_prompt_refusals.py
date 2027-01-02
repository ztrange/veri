"""In-process cases for veri/build_develop_prompt.py: the calls it refuses, and the phases it accepts."""
import importlib
import importlib.util
import re

import pytest
from build_develop_prompt_support import (
    _spec,
    revisable_phases,
    runs_issue_number,  # noqa: F401
    want_revise,
)

from conftest import SCRIPTS

PHASES = b"red|green|refactor|cover|seam|break|surround|transform|diff|structural|predicate|revise|reconcile|exhausted|over-budget|rebase|replaces-report|red-contradicted|red-repair|red-supersede|test-quality|migrate|contract-a|contract-b"


_MODULE = importlib.import_module("veri.build_develop_prompt")


WANT_PHASES = _MODULE.WANT_PHASES.encode()


USAGE = _MODULE.USAGE.encode() + b"\n"


@pytest.fixture
def build_develop_prompt():
    return importlib.import_module("veri.build_develop_prompt")


def test_main_refuses_no_argument_an_unknown_phase_a_short_count_an_unknown_revise_phase_and_a_missing_fast_cmd_with_exit_2_and_its_message_then_the_usage_line(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    s, r = str(spec), str(reason)
    want_phases = (
        b"red|green|refactor|cover|seam|break|breaks|surround|transform|diff|structural|predicate|revise|reconcile|"
        b"exhausted|over-budget|rebase|replaces-report|red-contradicted|red-repair|red-supersede|test-quality|legacy|"
        b"migrate|contract-a|contract-b|dual-stub")
    revisable = b"red|green|refactor|transform|diff|migrate|contract-a|contract-b|dual-stub|rebase|surround|break"
    results = {}
    for argv in ([], ["bogus", s, "s", "c"], ["green", s, "s", "c"],
                 ["revise", "bogus", s, "s", "c", r], ["diff", s, "s", "c"],
                 ["revise", "diff", s, "s", "c", r]):
        code = build_develop_prompt.main(argv)
        results[tuple(argv)] = (code, *capsysbinary.readouterr())

    def refusals(phases):
        usage = b"usage: build-develop-prompt.sh " + phases + b" <issue-spec-file> <step-text> <test-cmd> ...\n"
        return {
            (): (2, b"", usage),
            ("bogus", s, "s", "c"): (
                2, b"", b"build-develop-prompt.sh: unknown phase 'bogus' (want " + phases + b")\n" + usage),
            ("green", s, "s", "c"): (2, b"", b"build-develop-prompt: green needs 7 arguments, got 4\n" + usage),
            ("revise", "bogus", s, "s", "c", r): (
                2, b"", b"build-develop-prompt.sh: unknown phase to revise 'bogus' (want "
                + revisable + b")\n" + usage),
            ("diff", s, "s", "c"): (2, b"", b"build-develop-prompt: diff needs 5 arguments, got 4\n" + usage),
            ("revise", "diff", s, "s", "c", r): (2, b"", b"build-develop-prompt: missing <fast-cmd>\n" + usage),
        }

    assert results == refusals(want_phases)


def test_main_builds_a_revise_prompt_naming_transform_as_the_phase_redone_instead_of_refusing_it_2137(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    code = build_develop_prompt.main(["revise", "transform", str(spec), "s", "make test", str(reason)])

    out, err = capsysbinary.readouterr()
    assert (code, err, b"(redoing transform)" in out, b"(redoing refactor)" in out) == (0, b"", True, False)


def test_main_refuses_in_the_check_order_each_missing_argument_by_its_own_name_and_ignores_arguments_past_the_count(
        tmp_path, capsysbinary, build_develop_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")
    s, r = str(spec), str(reason)

    want = (b"red|green|refactor|cover|seam|break|breaks|surround|transform|diff|structural|predicate|revise|reconcile"
            b"|exhausted|over-budget|rebase|replaces-report|red-contradicted|red-repair|red-supersede|test-quality"
            b"|legacy|migrate|contract-a|contract-b|dual-stub")
    usage = b"usage: build-develop-prompt.sh " + want + b" <issue-spec-file> <step-text> <test-cmd> ...\n"

    def refused(message):
        return (2, b"", b"build-develop-prompt" + message + b"\n" + usage)

    expected = {
        ("", s, "s", "c"): refused(b".sh: unknown phase '' (want " + want + b")"),
        ("revise", "bogus", "a", "b", "c"): refused(b": revise needs 6 arguments, got 5"),
        ("red", s, "s"): refused(b": red needs 4 arguments, got 3"),
        ("cover", s, "s"): refused(b": cover needs 4 arguments, got 3"),
        ("transform", s, "s"): refused(b": transform needs 4 arguments, got 3"),
        ("diff", s, "s", "c"): refused(b": diff needs 5 arguments, got 4"),
        ("refactor", s, "s", "c"): refused(b": refactor needs 5 arguments, got 4"),
        ("structural", s, "s", "c"): refused(b": structural needs 5 arguments, got 4"),
        ("predicate", s, "s", "c"): refused(b": predicate needs 5 arguments, got 4"),
        ("exhausted", s, "s", "c"): refused(b": exhausted needs 5 arguments, got 4"),
        ("revise", "red", s, "s", "c"): refused(b": revise needs 6 arguments, got 5"),
        ("reconcile", s, "s", "c", "b"): refused(b": reconcile needs 6 arguments, got 5"),
        ("over-budget", s, "s", "c", "1"): refused(b": over-budget needs 6 arguments, got 5"),
        ("green", s, "s", "c", "tp", "tt"): refused(b": green needs 7 arguments, got 6"),
        ("rebase", s, "s", "c", "a", "b"): refused(b": rebase needs 7 arguments, got 6"),
        ("revise", "", s, "s", "c", r): refused(b": missing <phase> being revised"),
        ("red", "", "", ""): refused(b": missing <issue-spec-file>"),
        ("red", s, "", ""): refused(b": missing <step-text>"),
        ("red", s, "s", ""): refused(b": missing <test-cmd>"),
        ("revise", "red", "", "s", "c", r): refused(b": missing <issue-spec-file>"),
        ("revise", "diff", s, "s", "", "", ""): refused(b": missing <test-cmd>"),
        ("green", s, "s", "c", "", "", ""): refused(b": missing <test-path>"),
        ("green", s, "s", "c", "tp", "", ""): refused(b": missing <target-test>"),
        ("green", s, "s", "c", "tp", "tt", ""): refused(b": missing <fast-cmd>"),
        ("diff", s, "s", "c", ""): refused(b": missing <fast-cmd>"),
        ("structural", s, "s", "c", ""): refused(b": missing <issue-touched-files>"),
        ("predicate", s, "s", "c", ""): refused(b": missing <issue-touched-files>"),
        ("refactor", s, "s", "c", ""): refused(b": missing <touched-files>"),
        ("revise", "red", s, "s", "c", ""): refused(b": missing <reason-file>"),
        ("exhausted", s, "s", "c", ""): refused(b": missing <reason-file>"),
        ("revise", "diff", s, "s", "c", "", ""): refused(b": missing <reason-file>"),
        ("revise", "diff", s, "s", "c", r, ""): refused(b": missing <fast-cmd>"),
        ("reconcile", s, "s", "c", "", ""): refused(b": missing <branch>"),
        ("reconcile", s, "s", "c", "b", ""): refused(b": missing <remote-sha>"),
        ("rebase", s, "s", "c", "", "", ""): refused(b": missing <onto-sha>"),
        ("rebase", s, "s", "c", "a", "", ""): refused(b": missing <pre-rebase-sha>"),
        ("rebase", s, "s", "c", "a", "b", ""): refused(b": missing <conflicting-files>"),
        ("over-budget", s, "s", "c", "", ""): refused(b": missing <spent>"),
        ("over-budget", s, "s", "c", "1", ""): refused(b": missing <budget>"),
    }
    results = {}
    for argv in expected:
        code = build_develop_prompt.main(list(argv))
        results[argv] = (code, *capsysbinary.readouterr())

    complete = [("red", s, "s", "c"), ("cover", s, "s", "c"), ("transform", s, "s", "c"),
                ("diff", s, "s", "c", "f"), ("refactor", s, "s", "c", "t", r), ("structural", s, "s", "c", "t"),
                ("predicate", s, "s", "c", "t"), ("exhausted", s, "s", "c", r),
                ("revise", "red", s, "s", "c", r), ("revise", "green", s, "s", "c", r),
                ("revise", "refactor", s, "s", "c", r), ("revise", "transform", s, "s", "c", r),
                ("revise", "diff", s, "s", "c", r, "f"), ("reconcile", s, "s", "c", "b", "sha"), ("over-budget", s, "s", "c", "1", "2"),
                ("green", s, "s", "c", "tp", "tt", "f"), ("rebase", s, "s", "c", "a", "b", "x")]
    ignored = {}
    for argv in complete:
        answers = []
        for extra in ((), ("",), ("past", "the", "count")):
            code = build_develop_prompt.main(list(argv + extra))
            answers.append((code, *capsysbinary.readouterr()))
        ignored[argv] = (answers[0][0], answers[1] == answers[0], answers[2] == answers[0])

    assert results == expected
    assert ignored == {argv: (0, True, True) for argv in complete}
    assert type(build_develop_prompt.PHASES) is tuple
    literal = PHASES.decode().split("|")
    assert [phase for phase in build_develop_prompt.PHASES if phase in literal] == literal
    assert {"red", "green", "refactor", "transform", "diff"} <= set(revisable_phases(build_develop_prompt, capsysbinary))


def test_main_refuses_a_spent_then_a_budget_that_is_not_a_whole_string_non_negative_decimal_before_any_file_is_read_and_a_revised_phase_with_a_trailing_newline(
        tmp_path, capsysbinary):
    module = tmp_path / "scripts" / "veri" / "build_develop_prompt.py"
    module.parent.mkdir(parents=True)
    module.write_bytes((SCRIPTS / "veri" / "build_develop_prompt.py").read_bytes())
    loader = importlib.util.spec_from_file_location("build_develop_prompt_without_prompts", module)
    no_prompts = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(no_prompts)
    s = str(tmp_path / "no-such-spec.md")
    r = str(tmp_path / "no-such-reason.md")

    def refused(message):
        return (2, b"", message.encode() + b"\n" + USAGE)

    def not_decimal(name, value):
        return refused(f"build-develop-prompt: <{name}> '{value}' is not a non-negative decimal number")

    expected = {}
    for bad in ("-1", "3,", "qwixnum", "1e3", ".5", "3.47 because", "3\n", "3.47\n", "٣", "3.٤"):
        expected[("over-budget", s, "s", "c", bad, "2.50")] = not_decimal("spent", bad)
        expected[("over-budget", s, "s", "c", "3.47", bad)] = not_decimal("budget", bad)
    expected[("over-budget", s, "s", "c", "qwixnum", "zork")] = not_decimal("spent", "qwixnum")
    expected[("revise", "red\n", s, "s", "c", r)] = refused(
        "build-develop-prompt.sh: unknown phase to revise 'red\n' (want " + want_revise(no_prompts, capsysbinary) + ")")
    results = {}
    for argv in expected:
        code = no_prompts.main(list(argv))
        results[argv] = (code, *capsysbinary.readouterr())

    assert results == expected


def test_cli_unknown_phase_with_no_further_arguments_exits_2_names_the_phase_on_stderr_and_prints_no_prompt(
        run_cli, build_develop_prompt):
    code, out, err = run_cli(build_develop_prompt, ["bogus"])

    assert (code, out, err) == (
        2, "", "build-develop-prompt.sh: unknown phase 'bogus' (want " + WANT_PHASES.decode() + ")\n" + USAGE.decode())


def test_cli_red_missing_with_every_argument_exits_2_as_an_unknown_phase_printing_nothing_on_stdout_and_the_unknown_phase_line_on_stderr_5344(
        tmp_path, run_cli, build_develop_prompt):
    step = "QWIXTLE: a seed ending in a newline gains the block and reports added"
    reason = tmp_path / "verify-green.reason"
    reason.write_text("MISSING_TEST: zorblat refuses a frob with no nitz\n")

    code, out, err = run_cli(build_develop_prompt, ["red-missing", _spec(tmp_path), step, "make test", str(reason)])

    assert (code, out, err.splitlines()[:1]) == (
        2, "", ["build-develop-prompt.sh: unknown phase 'red-missing' (want " + WANT_PHASES.decode() + ")"])


def test_cli_over_budget_refuses_a_spent_or_budget_that_is_not_a_non_negative_decimal_number_with_exit_2_a_diagnostic_and_no_prompt_before_any_template_is_read(
        tmp_path, run_cli, build_develop_prompt):
    module = tmp_path / "scripts" / "veri" / "build_develop_prompt.py"
    module.parent.mkdir(parents=True)
    module.write_bytes((SCRIPTS / "veri" / "build_develop_prompt.py").read_bytes())
    loader = importlib.util.spec_from_file_location("build_develop_prompt_cli_without_prompts", module)
    no_prompts = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(no_prompts)
    spec = _spec(tmp_path)
    step, test_cmd = "QWIXTLE: a seed ending in a newline gains the block", "make test"
    results = {}
    for bad in ("-1", "3,", "qwixnum", "1e3", ".5", "3.47 because"):
        for module_, label, argv in (
                (build_develop_prompt, "spent", ["over-budget", spec, step, test_cmd, bad, "2.50"]),
                (build_develop_prompt, "budget", ["over-budget", spec, step, test_cmd, "3.47", bad]),
                (no_prompts, "spent without a template", ["over-budget", spec, step, test_cmd, bad, "2.50"])):
            code, out, err = run_cli(module_, argv)
            results[(bad, label)] = (code, out, bad in err and "cannot read" not in err)

    assert results == {key: (2, "", True) for key in results} and len(results) == 18


def test_cli_red_given_a_directory_as_the_issue_spec_file_exits_2_with_nothing_on_stdout_and_a_non_empty_stderr(
        tmp_path, run_cli, build_develop_prompt):
    spec_dir = tmp_path / "spec-dir"
    spec_dir.mkdir()

    code, out, err = run_cli(build_develop_prompt, ["red", str(spec_dir), "QWIXTLE: a seed gains the block", "make test"])

    assert (code, out, err != "") == (2, "", True)


def test_main_accepts_exactly_the_phases_in_phases_and_want_has_exactly_their_keys_1890(capsysbinary, build_develop_prompt):
    unknown = {}
    counts = {}
    for phase in (*build_develop_prompt.PHASES, "bogus"):
        build_develop_prompt.main([phase])
        err = capsysbinary.readouterr().err
        unknown[phase] = b"unknown phase" in err
        counted = re.search(rb"%s needs (\d+) arguments" % phase.encode(), err)
        counts[phase] = counted is not None

    assert unknown == {**dict.fromkeys(build_develop_prompt.PHASES, False), "bogus": True}
    assert counts == {**dict.fromkeys(build_develop_prompt.PHASES, True), "bogus": False}
    assert len(build_develop_prompt.PHASES) == len(set(build_develop_prompt.PHASES))


def test_every_phase_revise_md_sends_to_build_develop_prompt_revise_passes_the_scripts_argument_check_with_no_exit_2_2127(
        tmp_path, capsysbinary, build_develop_prompt):
    text = (SCRIPTS.parent / "REVISE.md").read_text()
    listed = re.search(r"phases sent to `build-develop-prompt\.sh revise <phase>` are ([^;]+);", text)
    assert listed, "REVISE.md names no list of the phases it sends to build-develop-prompt.sh revise"
    phases = set(re.findall(r"[a-z][a-z-]*", listed.group(1).replace(" and the interface phases", ",")))
    phases -= {"and", "the", "interface", "phases"}
    phases |= set(re.findall(r"build-develop-prompt\.sh revise ([a-z][a-z-]*) ", text))
    phases |= set(re.findall(r"`revise ([a-z][a-z-]*)`", text))
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"
    reason.write_bytes(b"rejected\n")

    codes = {}
    for phase in sorted(phases):
        codes[phase] = build_develop_prompt.main(
            ["revise", phase, str(spec), "s", "make test", str(reason), "make unit"])
        capsysbinary.readouterr()

    assert "rebase" in codes
    assert {p: c for p, c in codes.items() if c == 2} == {}
