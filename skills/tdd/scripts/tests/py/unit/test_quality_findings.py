"""test-quality.sh record (veri/quality_findings.py): the develop-test-quality leaf's FINDING: lines, recorded (#4119)."""
import fnmatch
import importlib
import re

import pytest

ALPHA = "def test_adds():\n    assert 1 + 1 == 2\n\n\nclass TestGroup:\n    def test_inner(self):\n        assert True\n"


@pytest.fixture
def test_quality():
    return importlib.import_module("veri.quality_findings")


@pytest.fixture
def worktree(tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_alpha.py").write_text(ALPHA)
    return tmp_path


def record(run_cli, test_quality, worktree, report):
    code, out, err = run_cli(test_quality, ["record", "7"], stdin=report, cwd=str(worktree))
    path = worktree / ".tdd" / "issue-7-test-quality"
    return code, err, path.read_text() if path.exists() else None


def test_record_writes_each_finding_in_report_order_and_exits_0(run_cli, test_quality, worktree):
    report = ("I read both cases.\n"
              "FINDING: weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic, not the adder\n"
              "  FINDING: redundant | tests/test_alpha.py::TestGroup::test_inner | asserts nothing at all\n")

    assert record(run_cli, test_quality, worktree, report) == (0, "", (
        "weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic, not the adder\n"
        "redundant | tests/test_alpha.py::TestGroup::test_inner | asserts nothing at all\n"))


def test_record_writes_the_findings_ordered_by_kind_keeping_report_order_within_a_kind_6100(
        run_cli, test_quality, worktree):
    wait = "fixed-wait | tests/test_alpha.py::test_adds | sleeps 2 s\n"
    redundant = "redundant | tests/test_alpha.py::test_adds | repeats another case\n"
    weak_first = "weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n"
    coupled = "implementation-coupled | tests/test_alpha.py::test_adds | counts calls\n"
    weak_second = "weak-assertion | tests/test_alpha.py::TestGroup::test_inner | asserts nothing at all\n"
    report = "".join("FINDING: " + line for line in (wait, redundant, weak_first, coupled, weak_second))

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", weak_first + weak_second + coupled + redundant + wait)


def test_record_writes_a_fixed_wait_finding_and_exits_0_4578(run_cli, test_quality, worktree):
    report = "FINDING: fixed-wait | tests/test_alpha.py::test_adds | sleeps 2 s instead of polling\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "fixed-wait | tests/test_alpha.py::test_adds | sleeps 2 s instead of polling\n")


def test_the_record_is_named_so_the_installed_ignore_rule_never_readmits_it(run_cli, test_quality, worktree):
    record(run_cli, test_quality, worktree, "FINDING: none\n")

    assert [p.name for p in (worktree / ".tdd").iterdir() if fnmatch.fnmatch(p.name, "issue-*.md")] == []


def test_record_exits_3_on_finding_none_writing_the_file_with_no_finding(run_cli, test_quality, worktree):
    assert record(run_cli, test_quality, worktree, "all good\nFINDING: none\n") == (3, "", "")


@pytest.mark.parametrize("report, reason", [
    ("FINDING: weak-assertion | tests/test_alpha.py | no case named\n", "names no <file>::<case>"),
    ("FINDING: redundant | tests/test_alpha.py::test_gone | gone\n", "does not define"),
    ("FINDING: redundant | tests/test_missing.py::test_adds | gone\n", "does not define"),
    ("FINDING: flaky | tests/test_alpha.py::test_adds | an unknown kind\n", "not one of"),
    ("FINDING: weak-assertion | tests/test_alpha.py::test_adds\n", "names no <file>::<case>"),
    ("I found nothing to say.\n", "no FINDING: line"),
])
def test_record_exits_2_writing_nothing_on_a_line_it_cannot_record(run_cli, test_quality, worktree, report, reason):
    previous = worktree / ".tdd" / "issue-7-test-quality"
    previous.write_text("an earlier record\n")

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, reason in err, written) == (2, True, "an earlier record\n")


def test_record_writes_the_valid_findings_and_names_one_naming_a_non_test_helper_on_stderr_4534(
        run_cli, test_quality, worktree):
    (worktree / "tests" / "test_alpha.py").write_text(ALPHA + "\n\ndef first_stages():\n    return []\n")
    report = ("FINDING: weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n"
              "FINDING: redundant | tests/test_alpha.py::first_stages | a helper, not a case\n")

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, "tests/test_alpha.py::first_stages" in err, written) == (
        0, True, "weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n")


@pytest.mark.parametrize("bad, named", [
    ("FINDING: redundant | tests/test_alpha.py | no case named\n", "names no <file>::<case>"),
    ("FINDING: flaky | tests/test_alpha.py::test_inner | an unknown kind\n", "not one of"),
])
def test_record_writes_the_valid_finding_and_skips_a_malformed_or_unknown_kind_line_beside_it_4534(
        run_cli, test_quality, worktree, bad, named):
    report = ("FINDING: weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n" + bad)

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, "finding skipped" in err, named in err, written) == (
        0, True, True, "weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n")


def test_record_exits_2_writing_nothing_when_every_finding_of_the_report_is_refused_4534(
        run_cli, test_quality, worktree):
    previous = worktree / ".tdd" / "issue-7-test-quality"
    previous.write_text("an earlier record\n")
    report = ("FINDING: weak-assertion | tests/test_alpha.py::first_stages | a helper, not a case\n"
              "FINDING: redundant | tests/test_alpha.py::test_gone | gone\n")

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, "nothing recorded" in err, written) == (2, True, "an earlier record\n")


def test_record_writes_a_package_relative_finding_under_the_one_listed_file_it_matches_4624(
        run_cli, test_quality, worktree):
    package = worktree / "cmd" / "spend-app"
    package.mkdir(parents=True)
    (package / "spend_test.go").write_text("package main\n\nfunc TestSpend(t *testing.T) {\n}\n")
    (worktree / ".tdd" / "test-quality-files").write_text("tests/test_alpha.py\ncmd/spend-app/spend_test.go\n")
    report = "FINDING: weak-assertion | spend_test.go::TestSpend | asserts nothing\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | cmd/spend-app/spend_test.go::TestSpend | asserts nothing\n")


def test_record_matches_a_package_relative_finding_on_a_whole_file_name_not_a_listed_name_ending_in_it_4624(
        run_cli, test_quality, worktree):
    for listed in ("cmd/a/spend_test.go", "cmd/b/old_spend_test.go"):
        (worktree / listed).parent.mkdir(parents=True)
        (worktree / listed).write_text("package main\n\nfunc TestSpend(t *testing.T) {\n}\n")
    (worktree / ".tdd" / "test-quality-files").write_text("cmd/a/spend_test.go\ncmd/b/old_spend_test.go\n")
    report = "FINDING: weak-assertion | spend_test.go::TestSpend | asserts nothing\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | cmd/a/spend_test.go::TestSpend | asserts nothing\n")


def test_record_writes_the_valid_finding_and_skips_a_pipe_less_line_beside_it_4624(run_cli, test_quality, worktree):
    report = ("FINDING: weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n"
              "FINDING: garbage\n")

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, "names no <file>::<case>" in err, written) == (
        0, True, "weak-assertion | tests/test_alpha.py::test_adds | asserts arithmetic only\n")


@pytest.mark.parametrize("listing", [
    "cmd/a/spend_test.go\ncmd/b/spend_test.go\n",
    "tests/test_alpha.py\n",
])
def test_record_exits_2_on_a_package_relative_finding_matching_no_listed_file_or_several_4624(
        run_cli, test_quality, worktree, listing):
    for package in ("a", "b"):
        (worktree / "cmd" / package).mkdir(parents=True)
        (worktree / "cmd" / package / "spend_test.go").write_text(
            "package main\n\nfunc TestSpend(t *testing.T) {\n}\n")
    (worktree / ".tdd" / "test-quality-files").write_text(listing)
    (worktree / ".tdd" / "issue-7-test-quality").write_text("an earlier record\n")
    report = "FINDING: weak-assertion | spend_test.go::TestSpend | asserts nothing\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, "spend_test.go" in err, written) == (2, True, "an earlier record\n")


def test_record_keeps_a_finding_whose_file_exists_as_given_though_a_listed_file_ends_in_it_4624(
        run_cli, test_quality, worktree):
    go_test = "package main\n\nfunc TestSpend(t *testing.T) {\n}\n"
    (worktree / "spend_test.go").write_text(go_test)
    (worktree / "cmd" / "x").mkdir(parents=True)
    (worktree / "cmd" / "x" / "spend_test.go").write_text(go_test)
    (worktree / ".tdd" / "test-quality-files").write_text("cmd/x/spend_test.go\n")
    report = "FINDING: weak-assertion | spend_test.go::TestSpend | asserts nothing\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | spend_test.go::TestSpend | asserts nothing\n")


def test_record_refuses_a_missing_verb_or_issue_number_with_exit_2(run_cli, test_quality, worktree):
    answers = [run_cli(test_quality, argv, stdin="FINDING: none\n", cwd=str(worktree))[0]
               for argv in ([], ["record"], ["record", "x"], ["list", "7"])]

    assert (answers, (worktree / ".tdd" / "issue-7-test-quality").exists()) == ([2, 2, 2, 2], False)


LEDGER = ("# Plan\n\n"
          "- [x] the adder adds ⟦criterion 1⟧\n"
          "- [x] the adder carries ⟦criterion 2⟧ ⟂ refactor pending\n"
          "- [ ] the adder overflows ⟦criterion 3⟧\n")


@pytest.mark.parametrize("ledger, answer", [
    (LEDGER, (0, "the adder carries ⟦criterion 2⟧\n")),
    (LEDGER.replace("- [x] the adder carries", "- [ ] the adder carries"), (0, "the adder adds ⟦criterion 1⟧\n")),
    (LEDGER.replace("⟦criterion 2⟧", "⟦criterion 2⟧ ⟦criterion 3⟧"), (3, "")),
    (LEDGER.replace("[x]", "[ ]"), (3, "")),
])
def test_anchor_prints_the_last_done_step_add_ledger_step_accepts_or_exits_3(run_cli, test_quality, worktree,
                                                                            ledger, answer):
    (worktree / ".tdd" / "issue-7.md").write_text(ledger)

    assert run_cli(test_quality, ["anchor", ".tdd/issue-7.md"], cwd=str(worktree))[:2] == answer


def test_anchor_exits_2_on_an_unreadable_ledger(run_cli, test_quality, worktree):
    assert run_cli(test_quality, ["anchor", ".tdd/issue-8.md"], cwd=str(worktree))[0] == 2


def test_files_prints_the_test_files_the_range_names_that_still_exist_and_exits_0(run_cli, test_quality, worktree,
                                                                                  fake_processes):
    (worktree / "src").mkdir()
    (worktree / "src" / "adder.py").write_text("def add(a, b):\n    return a + b\n")
    fake = fake_processes.answers(
        {"git diff --name-only": (0, "src/adder.py\ntests/test_alpha.py\ntests/test_gone.py\n", "")})

    code, out, err = run_cli(test_quality, ["files", "abc1234"], cwd=str(worktree))

    assert (code, out, err, fake.calls) == (0, "tests/test_alpha.py\n", "", ["git diff --name-only abc1234..HEAD"])


def test_files_exits_3_when_the_range_names_no_test_file_and_2_when_git_cannot_answer(run_cli, test_quality, worktree,
                                                                                      fake_processes):
    fake_processes.answers({"git diff --name-only": [(0, "src/adder.py\n", ""), (128, "", "fatal: bad revision\n")]})

    answers = [run_cli(test_quality, ["files", "abc1234"], cwd=str(worktree))[:2] for _ in range(2)]

    assert answers == [(3, ""), (2, "")]


def test_record_accepts_a_vitest_finding_naming_describe_and_it_space_joined_4909(run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text('describe("A", () => {\n  it("b", () => {});\n});\n')
    report = "FINDING: weak-assertion | x.test.ts::A b | asserts nothing\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | x.test.ts::A b | asserts nothing\n")


def test_record_refuses_a_space_joined_name_no_live_title_of_the_file_ends_in_4909(run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text('describe("A", () => {\n  it("b", () => {});\n});\n')
    report = "FINDING: weak-assertion | x.test.ts::A c | asserts nothing\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (2, None)
    assert "does not define x.test.ts::A c" in err


def test_record_refuses_a_space_joined_name_two_live_titles_of_the_file_end_in_4909(run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text(
        'describe("A", () => {\n  it("b c", () => {});\n  it("c", () => {});\n});\n')
    report = "FINDING: weak-assertion | x.test.ts::A b c | asserts nothing\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (2, None)
    assert "does not define x.test.ts::A b c" in err


def test_record_accepts_a_space_joined_name_carrying_a_parameter_suffix_4909(run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text('describe("A", () => {\n  it("b", () => {});\n});\n')
    report = "FINDING: weak-assertion | x.test.ts::A b[1] | asserts nothing\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | x.test.ts::A b[1] | asserts nothing\n")


def test_record_refuses_a_space_joined_name_whose_live_title_is_outside_the_named_class_4909(
        run_cli, test_quality, worktree):
    (worktree / "tests").mkdir(exist_ok=True)
    (worktree / "tests" / "test_alpha.py").write_text(
        "def test_adds():\n    pass\n\n\nclass TestX:\n    def test_other(self):\n        pass\n")
    report = "FINDING: weak-assertion | tests/test_alpha.py::TestX::foo test_adds | asserts nothing\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (2, None)
    assert "does not define tests/test_alpha.py::TestX::foo test_adds" in err


def test_record_accepts_a_finding_naming_a_js_case_whose_single_quoted_title_escapes_an_apostrophe_5425(
        run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text(
        "describe('A', () => {\n  it('shows x while the list\\'s first load has not answered', () => {});\n});\n")
    report = "FINDING: weak-assertion | x.test.ts::shows x while the list's first load has not answered | weak\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | x.test.ts::shows x while the list's first load has not answered | weak\n")


def test_record_accepts_a_finding_naming_a_js_case_whose_double_quoted_title_escapes_a_double_quote_5425(
        run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text(
        'describe("A", () => {\n  it("shows \\"x\\" while the list loads", () => {});\n});\n')
    report = 'FINDING: weak-assertion | x.test.ts::shows "x" while the list loads | weak\n'

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", 'weak-assertion | x.test.ts::shows "x" while the list loads | weak\n')


def test_record_accepts_a_finding_naming_a_js_case_whose_title_escapes_a_backslash_5425(
        run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text(
        "describe('A', () => {\n  it('joins a\\\\b paths on windows', () => {});\n});\n")
    report = "FINDING: weak-assertion | x.test.ts::joins a\\b paths on windows | weak\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | x.test.ts::joins a\\b paths on windows | weak\n")


def test_record_accepts_a_finding_naming_a_case_as_its_source_spells_an_escaped_apostrophe_5425(
        run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text("describe('A', () => {\n  it('list\\'s x', () => {});\n});\n")
    report = "FINDING: weak-assertion | x.test.ts::list\\'s x | weak\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | x.test.ts::list\\'s x | weak\n")


def test_record_accepts_a_finding_naming_a_case_as_its_source_spells_an_escaped_backslash_5425(
        run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text("describe('A', () => {\n  it('a\\\\b', () => {});\n});\n")
    report = "FINDING: weak-assertion | x.test.ts::a\\\\b | weak\n"

    assert record(run_cli, test_quality, worktree, report) == (
        0, "", "weak-assertion | x.test.ts::a\\\\b | weak\n")


def test_record_records_a_finding_whose_case_is_a_prefix_of_one_case_under_its_full_name_naming_the_resolution(
        run_cli, test_quality, worktree):
    (worktree / "tests" / "test_alpha.py").write_text("def test_adds_two_numbers_together():\n    assert True\n")
    report = "FINDING: weak-assertion | tests/test_alpha.py::test_adds_two | asserts nothing\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (
        0, "weak-assertion | tests/test_alpha.py::test_adds_two_numbers_together | asserts nothing\n")
    assert "test_adds_two_numbers_together" in err


def test_record_refuses_a_finding_whose_case_is_a_prefix_of_two_cases_its_file_defines(
        run_cli, test_quality, worktree):
    (worktree / "tests" / "test_alpha.py").write_text(
        "def test_adds_two_numbers():\n    assert True\n\n\ndef test_adds_two_strings():\n    assert True\n")
    report = "FINDING: weak-assertion | tests/test_alpha.py::test_adds_two | asserts nothing\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (2, None)
    assert "does not define tests/test_alpha.py::test_adds_two" in err


def test_record_writes_a_redundant_findings_kept_case_completed_as_its_own_field_6104(
        run_cli, test_quality, worktree):
    (worktree / "tests" / "test_beta.py").write_text("def test_sums_two_numbers():\n    assert 1 + 1 == 2\n")
    (worktree / ".tdd" / "test-quality-files").write_text("tests/test_alpha.py\ntests/test_beta.py\n")
    report = "FINDING: redundant | tests/test_alpha.py::test_adds | test_beta.py::test_sums asserts the same sum\n"

    code, _, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (0, (
        "redundant | tests/test_alpha.py::test_adds | tests/test_beta.py::test_sums_two_numbers | "
        "asserts the same sum\n"))


def test_record_writes_a_redundant_findings_kept_case_name_containing_spaces_whole_6104(
        run_cli, test_quality, worktree):
    (worktree / "x.test.ts").write_text('it("adds two numbers", () => {});\nit("sums two numbers", () => {});\n')
    report = "FINDING: redundant | x.test.ts::adds two numbers | x.test.ts::sums two numbers asserts the same sum\n"

    code, _, written = record(run_cli, test_quality, worktree, report)

    assert (code, written) == (
        0, "redundant | x.test.ts::adds two numbers | x.test.ts::sums two numbers | asserts the same sum\n")


@pytest.mark.parametrize("why", [
    "same as another | see above",
    "tests/test_alpha.py::test_adds repeats itself",
    "tests/test_alpha.py::test_gone covers it | twice",
], ids=["missing", "itself", "undefined"])
def test_record_writes_three_fields_for_a_redundant_finding_with_no_usable_kept_case_6104(
        run_cli, test_quality, worktree, why):
    report = f"FINDING: redundant | tests/test_alpha.py::test_adds | {why}\n"

    code, err, written = record(run_cli, test_quality, worktree, report)

    fields = [field.strip() for field in written.rstrip("\n").split("|")]
    assert (code, err, len(fields), fields[:2]) == (0, "", 3, ["redundant", "tests/test_alpha.py::test_adds"])
    assert re.findall(r"[A-Za-z_]+", fields[2]) == re.findall(r"[A-Za-z_]+", why)
