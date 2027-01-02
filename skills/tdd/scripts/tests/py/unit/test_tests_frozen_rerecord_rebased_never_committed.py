"""In-process rerecord-rebased cases on a recorded case the branch never committed (PRD 017.10)."""
import importlib

import pytest
from tests_frozen_rerecord_rebased_support import CURRENT, EARLIER, GO_SUITE, LEDGER, SUITE, _commit, _origin, _rebase


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


KEPT_2994 = "def test_kept_2994():\n    a = 1\n    b = 0\n    c = 0\n    d = 0\n    assert f() == 1\n"


GHOST_2994 = "\n\ndef test_ghost_2994():\n    assert f() == 2\n"


def _ghost(root, run_cli, tests_frozen, fed_commits, suite, base_text, kept, ghost, step, edit_record=None):
    """Step one records `kept` and `ghost` in `suite` but commits `kept` only; upstream adds README.md, which the
    rebased step one sits on. Returns the pre-rebase head."""
    repo, base = _origin(root, fed_commits, {suite: base_text})
    (root / suite).write_text(kept + ghost)
    run_cli(tests_frozen, ["record", "--step", step, suite], cwd=root)
    if edit_record:
        edit_record()
    _commit(root, repo, "step one", {suite: kept})
    (root / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (step, CURRENT))
    return _rebase(root, repo, base, [("upstream", {"README.md": "upstream\n"})], [("step one", {suite: kept})])


def test_rerecord_rebased_drops_a_recorded_case_never_committed_on_the_branch_instead_of_exiting_2_2994(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    before = _ghost(repo, run_cli, tests_frozen, fed_commits, SUITE, "", KEPT_2994, GHOST_2994,
                    "step one pins the kept case")
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    text = record.read_text()
    assert (code in (0, 3), "case: test_kept_2994" in text, "test_ghost_2994" in text) == (True, True, False)


def test_rerecord_rebased_drops_the_helpers_line_of_a_recorded_go_case_never_committed_on_the_branch_2994(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    kept = "func TestKept(t *testing.T) {\n\tx := 1\n\tif x != 1 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n"
    ghost = "\nfunc TestGhost(t *testing.T) {\n\tx := 2\n\tif x != 2 {\n\t\tt.Fatal(\"bad\")\n\t}\n}\n"

    def stale_helpers_line():
        (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
        lines = record.read_text().splitlines(keepends=True)
        at = next(i for i, line in enumerate(lines) if line.startswith("case: TestGhost")) + 1
        record.write_text("".join(lines[:at + 1] + ["helpers: tests/suite_test.go\tTestGhost\t%s\n" % ("a" * 64)]
                                  + lines[at + 1:]))

    before = _ghost(repo, run_cli, tests_frozen, fed_commits, GO_SUITE, "", kept, ghost,
                    "step one pins the kept case", edit_record=stale_helpers_line)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    text = record.read_text()
    assert (code in (0, 3), "case: TestKept" in text, "TestGhost" in text, "a" * 64 in text) == (
        True, True, False, False)


def test_rerecord_rebased_drops_only_the_never_committed_case_and_still_re_records_the_upstream_only_changed_one_2994(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    case = "def test_config_2994():\n    assert f() == %d\n"
    fed, base = _origin(repo, fed_commits, {SUITE: case % 1})
    (repo / SUITE).write_text(case % 2 + "\n\ndef test_ghost_2994():\n    assert f() == 9\n")
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: case % 2})
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    # Upstream 2 holds step one's patch, so the rebase leaves no commit of the branch.
    before = _rebase(repo, fed, base, [("upstream 2", {SUITE: case % 2}), ("upstream 3", {SUITE: case % 3})], [])
    ledger = repo / LEDGER
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    text = record.read_text()
    assert (code, "test_config_2994" in text, "test_ghost_2994" in text, after) == (0, True, False, 0)


def test_rerecord_rebased_still_exits_2_for_a_recorded_case_committed_at_the_pre_rebase_sha_and_gone_at_head_2994(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: KEPT_2994})
    step = "step one pins the kept case"
    (repo / SUITE).write_text(KEPT_2994 + GHOST_2994)
    run_cli(tests_frozen, ["record", "--step", step, SUITE], cwd=repo)
    with_ghost = fed.commit("step one adds the ghost", all=True)
    (repo / SUITE).write_text(KEPT_2994)
    fed.commit("a later commit removes the ghost", all=True)
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (step, CURRENT))
    _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
            [("step one adds the ghost", {SUITE: KEPT_2994 + GHOST_2994}),
             ("a later commit removes the ghost", {SUITE: KEPT_2994})])

    code, _, err = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), with_ghost], cwd=repo)

    assert (code, "names case test_ghost_2994, which tests/test_suite.py does not hold at HEAD" in err) == (2, True)
