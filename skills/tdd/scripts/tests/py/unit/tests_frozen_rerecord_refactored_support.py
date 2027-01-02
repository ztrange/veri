"""The plan repository and its helpers, shared by the in-process rerecord-refactored cases (PRD 017.11)."""
# The plan repository: ledger .tdd/issue-9.md (VERI_ISSUE=9) over STEPS. Names, not literals, in calls: a literal
# suite path reads as a nested run.
STEPS = ["step Z adds an early case", "step A adds the cases", "step B adds a later case"]


CASE = "def test_%s():\n    assert %d\n"


BODY = "def test_%s():\n    x = %d\n    assert x\n"


ROOT_SUITE = "test_suite.py"


GO_SUITE = "suite_test.go"


JS_SUITE = "suite.test.js"


PLAN_LEDGER = ".tdd/issue-9.md"


VERDICT = ".tdd/verdict-refactor.exit"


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


def _records(tmp_path):
    return sorted((tmp_path / ".tdd").glob("tests-frozen-*.record"))


def _go_refactored(tmp_path, run_cli, tests_frozen, repo, recorded, refactored, edit_record=None):
    """Step A records `recorded` in suite_test.go (red, green; `edit_record` then rewrites its record), a verified
    refactor rewrites it to `refactored`; returns the green revision."""
    suite = tmp_path / GO_SUITE
    suite.write_text(recorded)
    repo.add(GO_SUITE)
    run_cli(tests_frozen, ["record", "--step", STEPS[1], GO_SUITE], cwd=tmp_path)
    if edit_record:
        edit_record()
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(refactored)
    repo.commit("A refactor", all=True)
    (tmp_path / VERDICT).write_text("0")
    return green


GO_X = "func TestX(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n"


def _step_a_red(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    """The plan repository with step A's red recorded over BODY % ("one", 1), not committed yet; returns the log."""
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", step, ROOT_SUITE], cwd=tmp_path)
    return repo
