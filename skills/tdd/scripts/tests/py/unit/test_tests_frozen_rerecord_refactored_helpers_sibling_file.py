"""In-process rerecord-refactored cases on a helper in a sibling test file, on a history committed through fed_commits (PRD 017.12)."""
import importlib

import pytest
from tests_frozen_rerecord_refactored_helpers_support import (
    PLAN_LEDGER,
    STEPS,
    VERDICT,
    _ledger,
    _plan_repo,
    _record_of,
    _refactored,
    _skip_lines,
    case_identity,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_refactored_re_records_a_go_case_a_refactor_moved_byte_identical_with_its_helper_to_a_sibling_file_while_the_recorded_file_stays_4601(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    sibling = "b_test.go"
    moved = ('func checkX(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("bad")\n\t}\n}\n\n'
             'func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n')
    stays = "func TestY(t *testing.T) {\n}\n"
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / sibling).write_text("package a\n")
    repo.add(sibling)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, "a_test.go", moved + "\n" + stays, stays)
    (tmp_path / sibling).write_text(moved)
    repo.commit("the refactor moves TestX and its helper to a sibling file", all=True)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    bodies = [line for line in _record_of(tmp_path).read_text().splitlines() if line.startswith("body: ")]
    assert (code, "skipped:" in err, any(sibling + "\tTestX\t" in line for line in bodies)) == (0, False, True), err


def test_rerecord_refactored_writes_the_helpers_record_of_a_go_case_moved_to_a_sibling_file_naming_it_with_the_digest_of_its_text_4601(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    sibling = "b_test.go"
    moved = ('func checkX(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("bad")\n\t}\n}\n\n'
             'func TestX(t *testing.T) {\n\tx := 1\n\tcheckX(t, x)\n}\n')
    stays = "func TestY(t *testing.T) {\n}\n"
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / sibling).write_text("package a\n")
    repo.add(sibling)
    green = _refactored(tmp_path, run_cli, tests_frozen, repo, "a_test.go", moved + "\n" + stays, stays)
    (tmp_path / sibling).write_text(moved)
    repo.commit("the refactor moves TestX and its helper to a sibling file", all=True)
    expected = "f0780c48381da294935f07291e399ed7dd7ad1cb153e2e4961ce361062e4404b"

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    held = [line.split("\t") for line in _record_of(tmp_path).read_text().splitlines()
            if line.startswith("helpers: " + sibling + "\t") and line.split("\t")[1] == "TestX"]
    assert (code, [h[2] for h in held]) == (0, [expected]), held


SIBLING_CASE, SIBLING_HELPERS = "cmd/x/a_test.go", "cmd/x/b_test.go"


GUARDED_GET = "\tresp, err := http.Get(url)\n\tif err != nil {\n\t\tt.Fatalf(\"GET %s: %v\", url, err)\n\t}\n"


def _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, moved=GUARDED_GET, others=None,
                      with_repo=False):
    """Step A records a Go case holding GUARDED_GET in SIBLING_CASE; a verified refactor moves `moved` into
    getPage in a new SIBLING_HELPERS of the same directory, the case calling it, and adds `others` ({path: text});
    returns the green revision (with `with_repo`, the green and the fed_commits log)."""
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / "cmd/x").mkdir(parents=True)
    case = tmp_path / SIBLING_CASE
    case.write_text("func TestPage(t *testing.T) {\n\turl := \"/x\"\n" + GUARDED_GET + "\tuse(resp)\n}\n")
    repo.add(SIBLING_CASE)
    run_cli(tests_frozen, ["record", "--step", STEPS[1], SIBLING_CASE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    case.write_text("func TestPage(t *testing.T) {\n\turl := \"/x\"\n\tuse(getPage(t, url))\n}\n")
    (tmp_path / SIBLING_HELPERS).write_text(
        "func getPage(t *testing.T, url string) string {\n" + moved + "\treturn read(resp)\n}\n")
    for path, text in (others or {}).items():
        (tmp_path / path).write_text(text)
    repo.add(SIBLING_HELPERS, *(others or {}))
    repo.commit("A refactor moves the GET into a helper in a sibling file", all=True)
    (tmp_path / VERDICT).write_text("0")
    return (green, repo) if with_repo else green


def test_rerecord_refactored_re_records_a_go_case_whose_guarded_http_get_lines_a_refactor_moved_into_a_helper_in_a_new_sibling_test_file_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    green = _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    before = _record_of(tmp_path).read_text()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, SIBLING_CASE + " TestPage"), _record_of(tmp_path).read_text() != before) == (0, 0, True)


def test_check_earlier_exits_0_for_a_go_case_re_recorded_after_a_refactor_moved_its_guarded_get_into_a_sibling_test_file_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    green = _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert checked == (0, "")


def test_rerecord_refactored_still_skips_a_sibling_move_that_dropped_the_t_fatalf_another_siblings_uncalled_helper_holds_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    dropped = GUARDED_GET.replace("\t\tt.Fatalf(\"GET %s: %v\", url, err)\n", "")
    uncalled = "func mustGet(t *testing.T, url string) {\n" + GUARDED_GET + "}\n"
    green = _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, moved=dropped,
                              others={"cmd/x/c_test.go": uncalled})
    before = _record_of(tmp_path).read_text()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, SIBLING_CASE + " TestPage"), _record_of(tmp_path).read_text()) == (1, 1, before)


def test_rerecord_refactored_never_counts_a_function_of_a_production_file_beside_the_case_as_a_helper_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    dropped = GUARDED_GET.replace("\t\tt.Fatalf(\"GET %s: %v\", url, err)\n", "")
    production = "func use(t *testing.T, url string) {\n" + GUARDED_GET + "}\n"
    green = _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, moved=dropped,
                              others={"cmd/x/use.go": production})
    before = _record_of(tmp_path).read_text()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, SIBLING_CASE + " TestPage"), _record_of(tmp_path).read_text()) == (1, 1, before)


SAME_DIR_A, SAME_DIR_B = "t/test_a.py", "t/test_b.py"


OWN_CHECK = "def check(x):\n    assert x\n\n\n"


def test_rerecord_refactored_reads_a_python_case_s_helper_from_its_own_file_when_a_sibling_test_file_defines_one_of_the_same_name_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / "t").mkdir()
    a, b = tmp_path / SAME_DIR_A, tmp_path / SAME_DIR_B
    a.write_text(OWN_CHECK + "def test_a():\n    x = 1\n    assert 1\n    check(x)\n")
    b.write_text(OWN_CHECK + "def test_b():\n    check(2)\n")
    repo.add(SAME_DIR_A, SAME_DIR_B)
    run_cli(tests_frozen, ["record", "--step", STEPS[1], SAME_DIR_A, SAME_DIR_B], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    a.write_text(OWN_CHECK + "def test_a():\n    y = 1\n    assert 1\n    check(y)\n")
    b.write_text(OWN_CHECK.replace("    assert x\n", "    assert x\n    assert x > 0\n") + "def test_b():\n    check(2)\n")
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, SAME_DIR_A + " test_a")) == (0, 0), err


def test_check_earlier_fails_a_go_case_re_recorded_with_its_helper_in_a_sibling_test_file_once_that_helper_drops_its_t_fatalf_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    green = _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    helpers = tmp_path / SIBLING_HELPERS
    helpers.write_text(helpers.read_text().replace("\t\tt.Fatalf(\"GET %s: %v\", url, err)\n", ""))

    code, out = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[:2]

    assert (code, "TestPage" in out) == (1, True), out


def test_rerecord_refactored_never_reads_a_python_case_s_imported_helper_from_a_sibling_test_file_defining_the_same_name_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / "t").mkdir()
    a, b, imported = tmp_path / SAME_DIR_A, tmp_path / SAME_DIR_B, tmp_path / "t/helpers.py"
    imported.write_text(OWN_CHECK)
    a.write_text("from helpers import check\n\n\ndef test_a():\n    x = 1\n    assert 1\n    check(x)\n")
    b.write_text(OWN_CHECK + "def test_b():\n    assert 2\n")
    repo.add(SAME_DIR_A, SAME_DIR_B, "t/helpers.py")
    run_cli(tests_frozen, ["record", "--step", STEPS[1], SAME_DIR_A], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    a.write_text("from helpers import check\n\n\ndef test_a():\n    y = 1\n    assert 1\n    check(y)\n")
    b.write_text(OWN_CHECK.replace("    assert x\n", "    assert x\n    assert x > 0\n") + "def test_b():\n    assert 2\n")
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, SAME_DIR_A + " test_a")) == (0, 0), err


def test_rerecord_refactored_re_records_a_go_case_a_later_steps_refactor_edits_again_after_its_sibling_helper_record_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    green, repo = _moved_to_sibling(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, with_repo=True)
    first = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    _ledger(tmp_path, A="done", B="pending")
    later = repo.commit("B green", all=True)
    case = tmp_path / SIBLING_CASE
    case.write_text(case.read_text().replace("url := \"/x\"\n", "url := \"/x\"\n\n"))
    repo.commit("B refactor spaces the case out", all=True)
    (tmp_path / VERDICT).write_text("0")

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, later], cwd=tmp_path)

    assert (first, code, _skip_lines(err, SIBLING_CASE + " TestPage")) == (0, 0, 0), err


def test_check_earlier_passes_silently_a_go_case_whose_helpers_record_covers_its_own_file_only_while_it_also_calls_a_sibling_helper_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / "cmd/x").mkdir(parents=True)
    case, helpers = tmp_path / SIBLING_CASE, tmp_path / SIBLING_HELPERS
    case.write_text("func TestPage(t *testing.T) {\n\tready(t)\n\tuse(getPage(t, \"/x\"))\n}\n\n"
                    "func ready(t *testing.T) {\n\tif !up {\n\t\tt.Fatal(\"down\")\n\t}\n}\n")
    helpers.write_text("func getPage(t *testing.T, url string) string {\n" + GUARDED_GET + "\treturn read(resp)\n}\n")
    repo.add(SIBLING_CASE, SIBLING_HELPERS)
    run_cli(tests_frozen, ["record", "--step", STEPS[1], SIBLING_CASE], cwd=tmp_path)
    own = case_identity.helper_digest(case.read_text(), case_identity.bodies_of(case.read_text(), "TestPage")[0])
    with _record_of(tmp_path).open("a") as handle:
        handle.write("helpers: %s\tTestPage\t%s\n" % (SIBLING_CASE, own))
    before = _record_of(tmp_path).read_text()
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)

    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)

    assert (checked, _record_of(tmp_path).read_text()) == ((0, "", ""), before)


def test_rerecord_refactored_re_records_a_go_case_calling_a_sibling_helper_whose_helpers_record_covers_its_own_file_only_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / "cmd/x").mkdir(parents=True)
    case, helpers = tmp_path / SIBLING_CASE, tmp_path / SIBLING_HELPERS
    case.write_text("func TestPage(t *testing.T) {\n\turl := \"/x\"\n\tuse(getPage(t, url))\n}\n")
    helpers.write_text("func getPage(t *testing.T, url string) string {\n" + GUARDED_GET + "\treturn read(resp)\n}\n")
    repo.add(SIBLING_CASE, SIBLING_HELPERS)
    run_cli(tests_frozen, ["record", "--step", STEPS[1], SIBLING_CASE], cwd=tmp_path)
    own = case_identity.helper_digest(case.read_text(), case_identity.bodies_of(case.read_text(), "TestPage")[0])
    with _record_of(tmp_path).open("a") as handle:
        handle.write("helpers: %s\tTestPage\t%s\n" % (SIBLING_CASE, own))
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    case.write_text(case.read_text().replace("url := \"/x\"\n", "url := \"/x\"\n\n"))
    repo.commit("A refactor spaces the case out", all=True)
    (tmp_path / VERDICT).write_text("0")
    before = _record_of(tmp_path).read_text()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)

    assert (code, _skip_lines(err, SIBLING_CASE + " TestPage"), _record_of(tmp_path).read_text() != before) == (0, 0, True), err


def test_rerecord_refactored_writes_the_empty_helpers_digest_for_a_python_case_whose_called_function_only_a_go_test_file_beside_it_defines_4606(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    (tmp_path / "t").mkdir()
    a, go = tmp_path / SAME_DIR_A, tmp_path / "t/z_test.go"
    go.write_text("func check(t *testing.T) {\n\tif !ok {\n\t\tt.Fatal(\"no\")\n\t}\n}\n")
    a.write_text("from helpers import check\n\n\ndef test_a():\n    x = 1\n    assert 1\n    check(x)\n")
    repo.add(SAME_DIR_A, "t/z_test.go")
    run_cli(tests_frozen, ["record", "--step", STEPS[1], SAME_DIR_A], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    a.write_text(a.read_text().replace("x = 1", "y = 1").replace("check(x)", "check(y)"))
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    nothing = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    held = [line.split("\t")[2] for line in _record_of(tmp_path).read_text().splitlines()
            if line.startswith("helpers: " + SAME_DIR_A + "\t") and line.split("\t")[1] == "test_a"]
    assert (code, held[-1:]) == (0, [nothing]), held
