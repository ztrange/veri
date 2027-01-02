"""The fed plan repository and refactor helpers the rerecord-refactored helper cases share (PRD 017.12)."""
import importlib

case_identity = importlib.import_module("veri.case_identity")


# The plan repository: ledger .tdd/issue-9.md (VERI_ISSUE=9) over STEPS. Names, not literals, in calls: a literal
# suite path reads as a nested run.
STEPS = ["step Z adds an early case", "step A adds the cases", "step B adds a later case"]


CASE = "def test_%s():\n    assert %d\n"


ROOT_SUITE = "test_suite.py"


GO_SUITE = "suite_test.go"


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


def _refactored(tmp_path, run_cli, tests_frozen, repo, path, recorded, refactored, edit_record=None,
                message="A refactor"):
    """Step A records `recorded` in `path` (red, green; `edit_record` then rewrites its record before the red
    commit), a verified refactor (`message`) rewrites it to `refactored`; returns the green revision."""
    suite = tmp_path / path
    suite.write_text(recorded)
    repo.add(path)
    run_cli(tests_frozen, ["record", "--step", STEPS[1], path], cwd=tmp_path)
    if edit_record:
        edit_record()
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    green = repo.commit("A green", all=True)
    suite.write_text(refactored)
    repo.commit(message, all=True)
    (tmp_path / VERDICT).write_text("0")
    return green


def _record_of(tmp_path):
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    return record


CHECK_X = "func checkX(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n\n"


THREE = "".join("\tif x != %d {\n\t\tt.Fatal(\"bad %d\")\n\t}\n" % (n, n) for n in (1, 2, 3))
