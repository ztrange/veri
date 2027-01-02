"""In-process rerecord-earlier cases (PRD 017.9): a case whose helper moved to another file."""
import importlib
import os
import sys

import pytest
from tests_frozen_rerecord_earlier_support import GO_SUITE, LEDGER, STEPS, _based


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_earlier_keeps_the_helpers_digest_of_a_case_whose_helper_moved_unchanged_to_an_imported_file_so_check_earlier_exits_0_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    check, case = "def check(x):\n    assert x == 1\n", "def test_h():\n    check(1)\n"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / calc).write_text(check + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    held = "helpers: tests/test_calc.py\ttest_h\t4956b0839803de815cde5ed0c13a9ea98632a14ac6191cb333213b977c4141b8"
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(check)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + case)
    repo.add("tests")
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    lines = [line for line in record.read_text().splitlines() if line.startswith("helpers: ")]

    assert (rerecorded, lines, code, out) == (0, [held], 0, "")


def test_check_earlier_names_a_case_whose_helper_moved_to_an_imported_file_with_a_changed_non_assertion_line_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    check, case = "def check(x):\n    assert x == 1\n", "def test_h():\n    check(1)\n"
    repo = _based(tmp_path, fed_commits)
    (tmp_path / calc).write_text(check + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(check + "\n\n" + case, case))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(check.replace("    assert", "    x = 1\n    assert"))
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + case)
    repo.add("tests")
    repo.commit("move the helper, changing a line that is no assertion")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, code, "test_h (%s)" % earlier in out) == (0, 1, True)


def test_check_earlier_names_a_case_whose_moved_helper_changed_while_other_files_hold_a_copy_of_the_original_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    copies = "tests/test_other.py", "support/old_checks.py"
    check, case = "def check(x):\n    assert x == 1\n", "def test_h():\n    check(1)\n"
    for copy in copies:
        (tmp_path / copy).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / copy).write_text(check)
    repo = _based(tmp_path, fed_commits, also=copies)
    (tmp_path / calc).write_text(check + "\n\n" + case)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    held = "helpers: tests/test_calc.py\ttest_h\t4956b0839803de815cde5ed0c13a9ea98632a14ac6191cb333213b977c4141b8"
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add("tests")
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(check.replace("assert x == 1", "assert True"))
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + case)
    repo.add("tests")
    repo.commit("move the helper, changing its body")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    (tmp_path / helpers).write_text(check)
    repo.add(helpers)
    repo.commit("give the moved helper its original body")
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]

    assert (rerecorded, code, "test_h (%s)" % earlier in out, unchanged) == (0, 1, True, (0, ""))


PY_CHECK = "def check(x):\n    assert x == 1\n"


PY_CASE = "def test_h():\n    check(1)\n"


JS_CHECK = "function check(x) {\n  expect(x).toBe(1);\n}\n"


JS_CASE = 'test("h", () => {\n  check(1);\n});\n'


GO_CHECK = 'func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("not one")\n\t}\n}\n'


GO_CASE = "func TestH(t *testing.T) {\n\tcheck(t, 1)\n}\n"


GO_HEAD = 'package calc\n\nimport "testing"\n\n'


# (test file, its head, helper, case name, case, new home, the home's text, the test file's head after, assertion edit)
MOVED_HELPERS = {
    "python-import-module": (
        "tests/test_calc.py", "", PY_CHECK, "test_h", PY_CASE, "tests/helpers.py", PY_CHECK,
        "import helpers\n\ncheck = helpers.check\n\n\n", ("== 1", "== 2")),
    "python-other-directory": (
        "tests/test_calc.py", "", PY_CHECK, "test_h", PY_CASE, "support/checks.py", PY_CHECK,
        "from support.checks import check\n\n\n", ("== 1", "== 2")),
    "javascript-alias-export": (
        "tests/calc.test.js", "", JS_CHECK, "h", JS_CASE, "src/testing/check.js", "export " + JS_CHECK,
        'import { check } from "@testing/check";\n\n', ("toBe(1)", "toBe(2)")),
    "go-non-test-file": (
        "calc_test.go", GO_HEAD, GO_CHECK, "TestH", GO_CASE, "checks.go", GO_HEAD + GO_CHECK,
        GO_HEAD, ("x != 1", "x != 2")),
}


@pytest.mark.parametrize("moved", MOVED_HELPERS.values(), ids=MOVED_HELPERS.keys())
def test_check_earlier_accepts_a_case_whose_helper_moved_unchanged_to_any_file_of_the_repository_6813(
        tmp_path, run_cli, tests_frozen, fed_commits, moved):
    source, head, check, name, case, home, home_text, new_head, edit_assertion = moved
    earlier, edit, later = STEPS
    (tmp_path / "jsconfig.json").write_text('{"compilerOptions": {"paths": {"@testing/*": ["./src/testing/*"]}}}\n')
    repo = _based(tmp_path, fed_commits, also=("jsconfig.json",))
    text = head + check + "\n" + case
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\t%s\t%s" % (source, name, identity.helper_digest(text, identity.bodies_of(text, name)[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(source)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / home).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / home).write_text(home_text)
    (tmp_path / source).write_text(new_head + case)
    repo.add(source, home)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    (tmp_path / home).write_text(home_text.replace(*edit_assertion))
    repo.add(home)
    repo.commit("change the moved helper's assertion")
    code, out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, unchanged, code, "%s (%s)" % (name, earlier) in out) == (0, (0, ""), 1, True)


def test_check_earlier_recognises_a_const_let_or_var_arrow_function_as_the_definition_of_a_moved_helper_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    source, home, other = "tests/calc.test.js", "tests/helpers.js", "tests/other.js"
    check = "const check = (x) => {\n  expect(x).toBe(1);\n};\n"
    repo = _based(tmp_path, fed_commits)
    text = check + "\n" + JS_CASE
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\th\t%s" % (source, identity.helper_digest(text, identity.bodies_of(text, "h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(source)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / home).write_text("export " + check)
    (tmp_path / source).write_text('import { check } from "./helpers";\n\n' + JS_CASE)
    repo.add(source, home)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    beside = {}
    for keyword in ("let", "var"):
        (tmp_path / other).write_text(check.replace("const", keyword).replace("toBe(1)", "toBe(2)"))
        repo.add(other)
        repo.commit("define check differently with %s" % keyword)
        beside[keyword] = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (rerecorded, unchanged, beside) == (0, (0, ""), {"let": 1, "var": 1})


def test_check_earlier_accepts_a_moved_helper_beside_a_different_definition_that_existed_when_the_case_was_frozen_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers, other = "tests/test_calc.py", "tests/helpers.py", "tests/test_other.py"
    (tmp_path / "tests").mkdir()
    (tmp_path / other).write_text(PY_CHECK.replace("== 1", "== 2"))
    repo = _based(tmp_path, fed_commits, also=(other,))
    text = PY_CHECK + "\n\n" + PY_CASE
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(calc)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + PY_CASE)
    repo.add(calc, helpers)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    (tmp_path / other).write_text(PY_CHECK.replace("== 1", "== 3"))
    repo.add(other)
    repo.commit("define check differently again")
    code = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (rerecorded, unchanged, code) == (0, (0, ""), 1)


def test_check_earlier_writes_nothing_on_stderr_accepting_a_helper_moved_to_a_file_new_since_the_freeze_6813(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    repo = _based(tmp_path, fed_commits)
    text = PY_CHECK + "\n\n" + PY_CASE
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(calc)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + PY_CASE)
    repo.add(calc, helpers)
    repo.commit("move the helper, unchanged")
    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    history = importlib.import_module("case_history")
    shown = history.text_at

    def text_at_as_git_show(rev, path, quiet=False):
        if not quiet and path not in history.paths_at(rev, os.path.dirname(path)):
            sys.stderr.write("fatal: path '%s' exists on disk, but not in '%s'\n" % (path, rev))
        return shown(rev, path, quiet)

    monkeypatch.setattr(history, "text_at", text_at_as_git_show)

    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)

    assert (rerecorded, checked) == (0, (0, "", ""))


def test_check_earlier_accepts_a_moved_helper_beside_a_different_definition_in_a_file_renamed_since_the_freeze_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    other, renamed = "tests/test_other.py", "tests/test_renamed.py"
    (tmp_path / "tests").mkdir()
    (tmp_path / other).write_text(PY_CHECK.replace("== 1", "== 2"))
    repo = _based(tmp_path, fed_commits, also=(other,))
    text = PY_CHECK + "\n\n" + PY_CASE
    (tmp_path / calc).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(calc)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text(PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check\n\n\n" + PY_CASE)
    repo.add(calc, helpers)
    repo.mv(other, renamed)
    repo.commit("move the helper, unchanged, and rename the other definition's file")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    unchanged = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]
    (tmp_path / renamed).write_text(PY_CHECK.replace("== 1", "== 3"))
    repo.add(renamed)
    repo.commit("define check differently in the renamed file")
    code = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0]

    assert (rerecorded, unchanged, code) == (0, (0, ""), 1)


def test_check_earlier_reads_revisions_back_to_the_oldest_one_whose_helpers_match_the_recorded_digest_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    calc, helpers = "tests/test_calc.py", "tests/helpers.py"
    other, other_helpers = "tests/test_other.py", "tests/other_helpers.py"
    prepare = "def prepare(x):\n    assert x > 0\n    return x\n"
    build = "def build(x):\n    return x\n"
    verify = "def verify(x):\n    assert x == 2\n"
    case, other_case = "def test_h():\n    check(prepare(1))\n", "def test_g():\n    verify(build(2))\n"
    repo = _based(tmp_path, fed_commits)
    text, other_text = (PY_CHECK + "\n\n" + prepare + "\n\n" + case,
                        verify + "\n\n" + build + "\n\n" + other_case)
    (tmp_path / calc).write_text(text)
    (tmp_path / other).write_text(other_text)
    run_cli(tests_frozen, ["record", "--step", earlier, calc, other], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held, other_held = ("helpers: %s\t%s\t%s" % (name, test, identity.helper_digest(
        source, identity.bodies_of(source, test)[0]))
        for name, test, source in ((calc, "test_h", text), (other, "test_g", other_text)))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    lines = record.read_text()
    record.write_text(lines + held + "\n" + other_held + "\n")
    repo.add(calc, other)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / helpers).write_text("def prepare(x):\n    return x\n")
    text = "from helpers import prepare\n\n\n" + PY_CHECK + "\n\n" + case
    (tmp_path / calc).write_text(text)
    (tmp_path / other_helpers).write_text(build.replace("return x", "return x + 1"))
    (tmp_path / other).write_text("from other_helpers import build\n\n\n" + verify + "\n\n" + other_case)
    rerecord = "helpers: %s\ttest_h\t%s" % (calc, identity.helper_digest(text, identity.bodies_of(text, "test_h")[0]))
    record.write_text(lines + rerecord + "\n" + other_held + "\n")
    repo.add(calc, helpers, other, other_helpers)
    repo.commit("change the other helpers, re-recording the digest that changes")
    (tmp_path / helpers).write_text("def prepare(x):\n    return x\n\n\n" + PY_CHECK)
    (tmp_path / calc).write_text("from helpers import check, prepare\n\n\n" + case)
    (tmp_path / other_helpers).write_text(build.replace("return x", "return x + 1") + "\n\n" + verify)
    (tmp_path / other).write_text("from other_helpers import build, verify\n\n\n" + other_case)
    repo.add(calc, helpers, other, other_helpers)
    repo.commit("move the remaining helpers, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    checked = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[:2]

    assert (rerecorded, checked) == (0, (1, "test_g (%s)\n" % earlier))


def test_check_earlier_counts_a_const_let_or_var_line_as_a_helper_definition_only_when_it_assigns_a_function_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    source, home, other = "tests/calc.test.js", "tests/check.js", "tests/other.js"
    repo = _based(tmp_path, fed_commits)
    text = JS_CHECK + "\n" + JS_CASE
    (tmp_path / source).write_text(text)
    run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=tmp_path)
    identity = importlib.import_module("case_identity")
    held = "helpers: %s\th\t%s" % (source, identity.helper_digest(text, identity.bodies_of(text, "h")[0]))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    record.write_text(record.read_text() + held + "\n")
    repo.add(source)
    repo.commit("red")
    ledger = tmp_path / LEDGER
    ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
    repo.add(LEDGER)
    repo.commit("ledger")
    (tmp_path / home).write_text(JS_CHECK + "module.exports = check;\n")
    (tmp_path / source).write_text('const check = require("./check");\n\n' + JS_CASE)
    repo.add(source, home)
    repo.commit("move the helper, unchanged")

    rerecorded = run_cli(tests_frozen, ["rerecord-earlier", str(ledger), "--step", edit], cwd=tmp_path)[0]
    required = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)
    beside = []
    for line in ('const check = (1 + 2) * 3;', "var check = function (x) {};",
                 "let check = async (x) => {};", "const check = async function (x) {};",
                 "const check = async x => x;"):
        (tmp_path / other).write_text(line + "\n")
        repo.add(other)
        repo.commit(line)
        beside.append(run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=tmp_path)[0])

    assert (rerecorded, required, beside) == (0, (0, "", ""), [0, 1, 1, 1, 1])


def test_check_earlier_refuses_a_case_as_unheld_only_when_every_candidate_caller_body_finds_the_helper_unheld_6813(
        tmp_path, run_cli, tests_frozen, fed_commits):
    earlier, edit, later = STEPS
    reader, identity = (importlib.import_module(name) for name in ("case_reader", "case_identity"))
    record_format = importlib.import_module("frozen_record")
    go_tail = "func tail(t *testing.T, x int) {\n\t_ = x + 2\n}\n"
    go_case = "func TestH(t *testing.T) {\n\tcheck(t, 1)\n\t_ = `\n}\n`\n\ttail(t, 2)\n}\n"
    py_tail = "def tail(x):\n    return x + 2\n"
    py_case = PY_CASE + "\n\nRESULT = tail(2)\n"
    go_both = go_case.replace("\t_ = `", "\ttail(t, 2)\n\t_ = `")
    py_both = py_case.replace("\n\n\nRESULT", "\n    tail(2)\n\n\nRESULT")
    go = (GO_SUITE, "TestH", GO_HEAD, GO_CHECK, go_tail)
    go_move = ("checks.go", GO_HEAD, GO_HEAD, lambda text: reader.brace_cut_go(text[text.index("func TestH("):]))
    py = ("tests/test_calc.py", "test_h", "", PY_CHECK, py_tail)
    py_move = ("tests/helpers.py", "", "from helpers import tail\n\n\n",
               lambda text: dict(reader.old_cut_cases_all(text))["test_h"])
    shapes = {
        "only the whole body calls the moved helper": (*go, go_case, *go_move),
        "only the earlier cut calls the moved helper": (*py, py_case, *py_move),
        "both Go bodies call the moved helper": (*go, go_both, *go_move),
        "both Python bodies call the moved helper": (*py, py_both, *py_move),
    }
    checked = {}
    for shape, (source, name, head, kept, moved, case, home, home_head, new_head, cut) in shapes.items():
        root = tmp_path / str(len(checked))
        root.mkdir()
        repo = _based(root, fed_commits)
        text = head + kept + "\n\n" + moved + "\n\n" + case
        (root / source).write_text(text)
        run_cli(tests_frozen, ["record", "--step", earlier, source], cwd=root)
        recorded = cut(text)
        (record,) = (root / ".tdd").glob("tests-frozen-*.record")
        lines = [record_format.body_line(source, name, recorded) if line.startswith("body: %s\t%s\t" % (source, name))
                 else line for line in record.read_text().splitlines() if line != "format: 2"]
        lines.append("helpers: %s\t%s\t%s" % (source, name, identity.helper_digest(kept, kept)))
        record.write_text("\n".join(lines) + "\n")
        repo.add(source)
        repo.commit("red")
        ledger = root / LEDGER
        ledger.write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % STEPS)
        repo.add(LEDGER)
        repo.commit("ledger")
        (root / home).write_text(home_head + moved.replace("+ 2", "+ 3"))
        (root / source).write_text(new_head + kept + "\n\n" + case)
        repo.add(source, home)
        repo.commit("move one helper, changing it")
        checked[shape] = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", later], cwd=root)[:2]

    assert checked == {
        "only the whole body calls the moved helper": (0, ""),
        "only the earlier cut calls the moved helper": (0, ""),
        "both Go bodies call the moved helper": (1, "TestH (%s)\n" % earlier),
        "both Python bodies call the moved helper": (1, "test_h (%s)\n" % earlier)}
