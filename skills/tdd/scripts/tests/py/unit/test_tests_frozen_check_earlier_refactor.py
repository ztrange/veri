"""In-process `check-earlier` cases for veri/tests_frozen.py: a case changed in or after a refactor commit, and Go records."""
import hashlib
import importlib

import pytest


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


# The plan repository of the rerecord-refactored cases: ledger .tdd/issue-9.md (VERI_ISSUE=9) over STEPS.
STEPS = ["step Z adds an early case", "step A adds the cases", "step B adds a later case"]


CASE = "def test_%s():\n    assert %d\n"


BODY = "def test_%s():\n    x = %d\n    assert x\n"


ROOT_SUITE = "test_suite.py"


GO_SUITE = "suite_test.go"


PLAN_LEDGER = ".tdd/issue-9.md"


def _skip_lines(err, what):
    return sum(1 for line in err.splitlines() if line == "skipped: " + what or line.startswith("skipped: " + what + " ("))


def _ledger(root, **state):
    """The ledger in its real shapes: open, pending (ticked, ledger.PENDING_MARK appended) and done."""
    marks = {"open": "- [ ] %s", "pending": "- [x] %s ⟂ refactor pending", "done": "- [x] %s"}
    (root / PLAN_LEDGER).write_text("".join(
        marks[state.get(name, "open")] % text + "\n" for name, text in zip("ZAB", STEPS, strict=True)))


def _plan_repo(root, monkeypatch, fed_commits):
    """root holding test_suite.py and the ledgers of issues 9 and 8, committed as "plan"; returns the fed_commits log."""
    monkeypatch.setenv("VERI_ISSUE", "9")
    (root / ".tdd").mkdir()
    (root / ROOT_SUITE).write_text(CASE % ("base", 0))
    _ledger(root)
    (root / ".tdd/issue-8.md").write_text("- [x] %s\n" % STEPS[1])
    repo = fed_commits(root=root)
    repo.add(ROOT_SUITE, PLAN_LEDGER, ".tdd/issue-8.md")
    repo.commit("plan")
    return repo


def test_check_earlier_exits_1_for_a_go_case_after_a_refactor_deletes_a_call_line_to_an_assert_named_library_function_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    inline = ('func TestOne(t *testing.T) {\n\tx := 1\n\tassertEqual(t, x, 1)\n'
              '\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n}\n')
    dropped = 'func TestOne(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n}\n'
    suite.write_text(inline)
    repo.add(GO_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, GO_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)
    green = repo.head
    suite.write_text(dropped)
    repo.commit("A refactor", all=True)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")

    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert checked == 1


def test_check_earlier_exits_0_for_a_format_2_go_record_cut_with_the_body_running_past_the_closing_brace_2863(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    text = ('func TestOne(t *testing.T) {\n\tx := 1\n\tcheck(t, x)\n}\n\n'
            'func check(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal("a")\n\t}\n}\n')
    suite.write_text(text)
    repo.add(GO_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, GO_SUITE], cwd=tmp_path)
    record = tmp_path / run_cli(tests_frozen, ["path", step], cwd=tmp_path)[1].strip()
    old_digest = hashlib.sha256(text.rstrip().encode()).hexdigest()
    record.write_text("".join(
        "body: %s\tTestOne\t%s\n" % (GO_SUITE, old_digest) if line.startswith("body: ") else line
        for line in record.read_text().splitlines(keepends=True)))
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)

    assert (code, out) == (0, "")


def test_check_earlier_names_a_case_changed_in_a_refactor_commit_as_stale_against_a_verified_refactor_not_as_edited_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("refactor: tidy the cases of step A", all=True)

    code, out, _ = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)

    assert (code, out.startswith("test_one (%s)" % step), "stale" in out, "edited" in out) == (1, True, True, False)


def test_check_earlier_names_a_case_deleted_from_the_tree_after_a_refactor_commit_as_removed_not_as_stale_2626(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("refactor: tidy the cases of step A", all=True)
    suite.write_text(CASE % ("base", 0))

    code, out, _ = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)

    assert (code, out) == (1, "test_one (%s)\n" % step)


def test_check_earlier_exits_1_when_the_case_body_is_edited_after_a_successful_re_record_into_assert_refused_with_no_second_re_record_2898(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    step = STEPS[1]
    suite = tmp_path / GO_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    def chk(m):
        return '\tif v != "x" {\n\t\tt.Fatal("%s")\n\t}\n' % m
    inline = 'func TestOne(t *testing.T) {\n\tv := "x"\n' + chk("a") + chk("b") + '}\n'
    helper = 'func assertRefused(t *testing.T, v string) {\n' + chk("a") + chk("b") + '}\n\n'
    suite.write_text(inline)
    repo.add(GO_SUITE)
    run_cli(tests_frozen, ["record", "--step", step, GO_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    repo.commit("A green", all=True)
    green = repo.head
    suite.write_text(helper + 'func TestOne(t *testing.T) {\n\tv := "x"\n\tassertRefused(t, "x")\n}\n')
    repo.commit("A refactor", all=True)
    (tmp_path / ".tdd/verdict-refactor.exit").write_text("0")
    first = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    suite.write_text(helper + 'func TestOne(t *testing.T) {\n\tv := "y"\n\tassertRefused(t, "x")\n}\n')
    repo.commit("A later edit to the case body", all=True)

    checked = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", STEPS[2]], cwd=tmp_path)[0]

    assert (first[0], _skip_lines(first[2], "suite_test.go TestOne"), checked) == (0, 0, 1)
