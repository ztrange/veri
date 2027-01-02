"""In-process rerecord-refactored cases on a record's helpers line and its digest, on a history committed through fed_commits (PRD 017.12)."""
import importlib

import pytest
from tests_frozen_rerecord_refactored_helpers_support import (
    CHECK_X,
    GO_SUITE,
    PLAN_LEDGER,
    STEPS,
    THREE,
    _plan_repo,
    _record_of,
    _refactored,
    _skip_lines,
    case_identity,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def _append_helpers_line(tmp_path, tests_frozen):
    """As the process cases did after `record`: append TestX's helpers line, its digest over the suite as it reads."""
    suite = tmp_path / GO_SUITE
    with _record_of(tmp_path).open("a") as handle:
        handle.write("helpers: suite_test.go\tTestX\t%s\n" % case_identity.helper_digest(
            suite.read_text(), case_identity.bodies_of(suite.read_text(), "TestX")[0]))


def test_rerecord_refactored_skips_a_go_case_at_heads_body_whose_refactor_lost_a_helper_assertion_line_2973(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    recorded = ("func checkX(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n"
                "\tif x < 0 {\n\t\tt.Error(\"negative\")\n\t}\n}\n\n"
                "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n\tif x > 1 {\n\t\tt.Fatal(\"big\")\n\t}\n}\n")
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, recorded,
                        recorded.replace("\tif x < 0 {\n\t\tt.Error(\"negative\")\n\t}\n", ""),
                        edit_record=lambda: _append_helpers_line(tmp_path, tests_frozen))
    record = _record_of(tmp_path)
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (b"body: suite_test.go\tTestX\td3354d8e746c7e77dfa4825bd1bbf69069b22ead3ac8bd0ed4592ef68c20f344\n" in before,
            b"\nhelpers: " in before, code, _skip_lines(err, "suite_test.go TestX"),
            record.read_bytes() == before) == (True, True, 1, 1, True)


def test_rerecord_refactored_refreshes_the_helpers_line_of_a_go_case_already_recorded_at_heads_body_so_check_earlier_exits_0_2973(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    recorded = CHECK_X + "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n\tif x > 1 {\n\t\tt.Fatal(\"big\")\n\t}\n}\n"
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, recorded,
                        recorded.replace("x := 1", "x := 1 // one").replace('"bad"', '"bad value"'),
                        edit_record=lambda: _append_helpers_line(tmp_path, tests_frozen))
    record = _record_of(tmp_path)
    record.write_text(record.read_text().replace(
        "body: suite_test.go\tTestX\td3354d8e746c7e77dfa4825bd1bbf69069b22ead3ac8bd0ed4592ef68c20f344",
        "body: suite_test.go\tTestX\tf1124462ead4b1d53093478c75f63ba8cddea25aef1d48dddb9e482a5f18001d"))
    held = "993b02d4865e4d2ac41c0b24c0767ce021f28c042dcbb8d341013e7bbb54ae33"

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, _skip_lines(err, "suite_test.go TestX") > 0,
            "helpers: suite_test.go\tTestX\t%s\n" % held in record.read_text(), checked) == (
        0, False, True, (0, ""))


TWO = "".join("\tif x != %d {\n\t\tt.Fatal(\"bad %d\")\n\t}\n" % (n, n) for n in (1, 2))


REQUIRE_ALL = ("func requireAll(t *testing.T, x int) {\n" + THREE + "}\n\n"
               "func TestX(t *testing.T) {\n\tx := 1\n\trequireAll(t, x)\n}\n")


def test_rerecord_refactored_re_records_a_go_case_at_heads_body_whose_helpers_digest_is_neither_greens_nor_heads_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, "func TestX(t *testing.T) {\n\tx := 1\n" + THREE + "}\n",
                        REQUIRE_ALL, edit_record=lambda: _append_helpers_line(tmp_path, tests_frozen),
                        message="A refactor moves the assertions into a helper")
    record = _record_of(tmp_path)
    head_body = case_identity.bodies_of(suite.read_text(), "TestX")[0]
    older = "helpers: suite_test.go\tTestX\t%s\n" % ("6" * 64)
    record.write_text("".join(
        tests_frozen.body_line("suite_test.go", "TestX", head_body) + "\n"
        if line.startswith("body: ") else older if line.startswith("helpers: ") else line
        for line in record.read_text().splitlines(keepends=True)))
    held = "89c6098cd66d9e23a99b94b50087662a42583a955cea3d9c9824516183c31467"

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, _skip_lines(err, "suite_test.go TestX") > 0,
            "helpers: suite_test.go\tTestX\t%s\n" % held in record.read_text(), checked) == (
        0, False, True, (0, ""))


def _heads_with_foreign_helpers(tmp_path, tests_frozen):
    """Rewrites each body line of the record to the case's body at HEAD, followed by a helpers line no tree holds;
    returns the TestX lines and TestY's helpers line as HEAD holds it."""
    suite, record = tmp_path / GO_SUITE, _record_of(tmp_path)
    heads = {case: case_identity.bodies_of(suite.read_text(), case)[0] for case in ("TestX", "TestY")}
    record.write_text("".join(
        "%s\nhelpers: suite_test.go\t%s\t%s\n" % (tests_frozen.body_line(
            "suite_test.go", line.split("\t")[1], heads[line.split("\t")[1]]), line.split("\t")[1], "6" * 64)
        if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))
    x_lines = [line for line in record.read_text().splitlines() if "\tTestX\t" in line]
    held = "helpers: suite_test.go\tTestY\t%s" % case_identity.helper_digest(suite.read_text(), heads["TestY"])
    return x_lines, held


def test_rerecord_refactored_skips_a_go_case_at_heads_body_whose_helpers_digest_is_neither_greens_nor_heads_when_the_refactor_lost_an_assertion_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE,
                        "func TestX(t *testing.T) {\n\tx := 1\n" + THREE + "}\n\n"
                        "func TestY(t *testing.T) {\n\tx := 1\n" + THREE + "}\n",
                        "func requireTwo(t *testing.T, x int) {\n" + TWO + "}\n\n"
                        "func requireAll(t *testing.T, x int) {\n" + THREE + "}\n\n"
                        "func TestX(t *testing.T) {\n\tx := 1\n\trequireTwo(t, x)\n}\n\n"
                        "func TestY(t *testing.T) {\n\tx := 1\n\trequireAll(t, x)\n}\n",
                        message="A refactor moves the assertions into helpers; TestX's loses one")
    record = _record_of(tmp_path)
    x_lines, held = _heads_with_foreign_helpers(tmp_path, tests_frozen)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    after = record.read_text().splitlines()

    assert (code, _skip_lines(err, "suite_test.go TestX"),
            _skip_lines(err, "suite_test.go TestY"),
            [line for line in after if "\tTestX\t" in line] == x_lines, held in after) == (
        1, 1, 0, True, False)


def test_rerecord_refactored_skips_a_go_case_at_heads_body_whose_helpers_digest_is_neither_greens_nor_heads_when_the_refactor_added_an_assertion_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE,
                        "func TestX(t *testing.T) {\n\tx := 1\n" + TWO + "}\n\n"
                        "func TestY(t *testing.T) {\n\tx := 1\n" + THREE + "}\n",
                        "func requireAll(t *testing.T, x int) {\n" + THREE + "}\n\n"
                        "func TestX(t *testing.T) {\n\tx := 1\n\trequireAll(t, x)\n}\n\n"
                        "func TestY(t *testing.T) {\n\tx := 1\n\trequireAll(t, x)\n}\n",
                        message="A refactor moves the assertions into a helper; TestX's gains one")
    record = _record_of(tmp_path)
    x_lines, held = _heads_with_foreign_helpers(tmp_path, tests_frozen)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    after = record.read_text().splitlines()

    assert (code, _skip_lines(err, "suite_test.go TestX"),
            _skip_lines(err, "suite_test.go TestY"),
            [line for line in after if "\tTestX\t" in line] == x_lines, held in after) == (
        1, 1, 0, True, False)


def test_rerecord_refactored_skips_a_go_case_whose_body_digest_is_neither_greens_nor_heads_while_its_helpers_digest_is_greens_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    recorded = CHECK_X + "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n\tif x > 1 {\n\t\tt.Fatal(\"big\")\n\t}\n}\n"

    def foreign_body():
        record = _record_of(tmp_path)
        record.write_text("".join(
            "body: suite_test.go\tTestX\t%s\n" % ("f" * 64) if line.startswith("body: ") else line
            for line in record.read_text().splitlines(keepends=True)))
        _append_helpers_line(tmp_path, tests_frozen)

    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, recorded,
                        recorded.replace("x := 1", "x := 1 // one"), edit_record=foreign_body)
    record = _record_of(tmp_path)
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (b"\nhelpers: " in before, code, _skip_lines(err, "suite_test.go TestX"),
            record.read_bytes() == before) == (True, 1, 1, True)


def test_rerecord_refactored_names_the_helpers_digest_guard_in_parentheses_on_the_skipped_line_of_a_record_at_greens_body_whose_helpers_digest_differs_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    recorded = CHECK_X + "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n"

    def foreign_helpers():
        with _record_of(tmp_path).open("a") as handle:
            handle.write("helpers: suite_test.go\tTestX\t%s\n" % ("0" * 64))

    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, recorded, recorded + "\n// tidied\n",
                        edit_record=foreign_helpers)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    lines = [line for line in err.splitlines() if line.startswith("skipped: suite_test.go TestX")]
    assert (code, len(lines), [line.startswith("skipped: suite_test.go TestX (") and line.endswith(")")
                               and len(line) > len("skipped: suite_test.go TestX ()") for line in lines]) == (
        1, 1, [True])


def test_rerecord_refactored_names_the_assertion_lines_guard_in_parentheses_on_the_skipped_line_of_a_head_body_record_whose_case_and_helpers_lost_an_assertion_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, "func TestX(t *testing.T) {\n\tx := 1\n" + THREE + "}\n",
                        "func requireTwo(t *testing.T, x int) {\n" + TWO + "}\n\n"
                        "func TestX(t *testing.T) {\n\tx := 1\n\trequireTwo(t, x)\n}\n",
                        message="A refactor moves the assertions into a helper and loses one")
    record = _record_of(tmp_path)
    head = case_identity.bodies_of(suite.read_text(), "TestX")[0]
    record.write_text("".join(
        "%s\nhelpers: suite_test.go\tTestX\t%s\n" % (tests_frozen.body_line("suite_test.go", "TestX", head), "6" * 64)
        if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    lines = [line for line in err.splitlines() if line.startswith("skipped: suite_test.go TestX")]
    assert (code, len(lines), [line.startswith("skipped: suite_test.go TestX (") and line.endswith(")")
                               and len(line) > len("skipped: suite_test.go TestX ()") for line in lines]) == (
        1, 1, [True])


def test_rerecord_refactored_names_the_helper_assertion_count_guard_in_parentheses_on_the_skipped_line_of_a_record_whose_case_body_is_unchanged_but_whose_helper_gained_an_assertion_2985(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    one = "\tif x != 1 {\n\t\tt.Fatal(\"bad 1\")\n\t}\n"
    two = one + "\tif x != 2 {\n\t\tt.Fatal(\"bad 2\")\n\t}\n"
    case = "func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n"
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE,
                        "func checkX(t *testing.T, x int) {\n" + one + "}\n\n" + case,
                        "func checkX(t *testing.T, x int) {\n" + two + "}\n\n" + case,
                        message="A refactor adds an assertion to the helper")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    lines = [line for line in err.splitlines() if line.startswith("skipped: suite_test.go TestX")]
    assert (code, len(lines), [line.startswith("skipped: suite_test.go TestX (") and line.endswith(")")
                               and len(line) > len("skipped: suite_test.go TestX ()") for line in lines]) == (
        0, 1, [True])


def test_rerecord_refactored_leaves_one_helpers_line_from_head_for_a_go_case_whose_record_held_two_stale_ones_so_check_earlier_exits_0_2998(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, "func TestX(t *testing.T) {\n\tx := 1\n" + THREE + "}\n",
                        REQUIRE_ALL, message="A refactor moves the assertions into a helper")
    record = _record_of(tmp_path)
    head_body = case_identity.bodies_of(suite.read_text(), "TestX")[0]
    stale = "".join("helpers: suite_test.go\tTestX\t%s\n" % (digit * 64) for digit in "67")
    record.write_text("".join(
        line for line in record.read_text().splitlines(keepends=True) if not line.startswith("body: ")
    ).replace("case: TestX\n", "case: TestX\n" + tests_frozen.body_line("suite_test.go", "TestX", head_body)
              + "\n" + stale))
    held: str = "89c6098cd66d9e23a99b94b50087662a42583a955cea3d9c9824516183c31467"

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert ([line for line in record.read_text().splitlines() if line.startswith("helpers: ")], checked) == (
        ["helpers: suite_test.go\tTestX\t%s" % held], (0, ""))


def test_rerecord_refactored_leaves_a_record_with_two_helpers_lines_byte_identical_for_a_case_it_skips_2998(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, "func TestX(t *testing.T) {\n\tx := 1\n}\n",
                        "func TestX(t *testing.T) {\n\tx := 2\n}\n")
    record = _record_of(tmp_path)
    stale = "".join("helpers: suite_test.go\tTestX\t%s\n" % (digit * 64) for digit in "67")
    record.write_text("".join(
        line + stale if line.startswith("body: ") else line for line in record.read_text().splitlines(keepends=True)))
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, "skipped: suite_test.go TestX" in err, record.read_bytes()) == (1, True, before)


def test_rerecord_refactored_keeps_a_helpers_line_of_a_later_case_that_does_not_follow_a_rewritten_body_2998(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, GO_SUITE, "func TestX(t *testing.T) {\n\tx := 1\n" + THREE + "}\n",
                        REQUIRE_ALL, message="A refactor moves the assertions into a helper")
    record = _record_of(tmp_path)
    later = "case: TestY\nhelpers: suite_test.go\tTestY\t%s\n" % ("8" * 64)
    record.write_text(record.read_text() + later)
    header = record.read_text().split("case: TestX\n")[0]
    rewritten = ("case: TestX\n"
                 "body: suite_test.go\tTestX\t21b4c1e5c72520d858800f64f7f7464cd80b974b5c18771845668c41e75be3e8\n"
                 "helpers: suite_test.go\tTestX\t89c6098cd66d9e23a99b94b50087662a42583a955cea3d9c9824516183c31467\n")

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, record.read_text()) == (0, header + rewritten + later)
