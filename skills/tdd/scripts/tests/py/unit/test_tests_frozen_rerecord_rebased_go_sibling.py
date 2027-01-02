"""In-process rerecord-rebased cases on a Go case's sibling helper (PRD 017.10)."""
import importlib

import pytest
from tests_frozen_rerecord_rebased_support import CURRENT, EARLIER, GO_SUITE, LEDGER, _commit, _kept, _origin, _rebase


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


GO_HELPERS = "tests/helpers_test.go"


GO_HELPER_5365 = "func checkPage(t *testing.T, x int) {\n\tif x != 1 {\n\t\tt.Fatalf(\"page %d\", x)\n\t}\n}\n"


GO_OTHER_5365 = "func TestOther(t *testing.T) {\n}\n"


GO_PAGE_5365 = GO_OTHER_5365 + "\nfunc TestPage(t *testing.T) {\n\tx := 1\n\tcheckPage(t, x)\n}\n"


# The helpers digests of TestPage: checkPage as written, its message reworded upstream, its t.Fatalf weakened to t.Logf.
GO_RECORDED = "08bf9e66b6602eb322c3e9f7efc6d1254bc6b14ca7cd3f6c2c4bf34b5d1ca316"


GO_REWORDED = "f8e00df14113f5b5cbaaab01bf6acb051114a90bfeeb37d7a036e0bd91bcfa62"


def _go_sibling(root, run_cli, tests_frozen, fed_commits, branch, upstream):
    """checkPage lives in the sibling helpers_test.go from the base on; step one adds TestPage, which calls it, and
    records it with its helpers line; `branch` is the files of the branch's later commits, `upstream` the files the
    default branch then commits. Returns the record and the pre-rebase head."""
    repo, base = _origin(root, fed_commits, {GO_SUITE: GO_OTHER_5365, GO_HELPERS: GO_HELPER_5365})
    (root / GO_SUITE).write_text(GO_PAGE_5365)
    run_cli(tests_frozen, ["record", "--step", EARLIER, GO_SUITE], cwd=root)
    (record,) = (root / ".tdd").glob("tests-frozen-*.record")
    lines = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers: ")]
    at = next(i for i, line in enumerate(lines) if line.startswith("case: TestPage")) + 1
    record.write_text("".join(lines[:at + 1] + ["helpers: %s\tTestPage\t%s\n" % (GO_SUITE, GO_RECORDED)]
                              + lines[at + 1:]))
    commits = [("step one", {GO_SUITE: GO_PAGE_5365})] + [("step two", files) for files in branch]
    for subject, files in commits:
        _commit(root, repo, subject, files)
    (root / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    return record, _rebase(root, repo, base, [("upstream", upstream)], commits)


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_the_go_case_s_sibling_helper_was_weakened_by_the_branch_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    weakened = GO_HELPER_5365.replace("t.Fatalf", "t.Logf")
    record, before = _go_sibling(repo, run_cli, tests_frozen, fed_commits, [{GO_HELPERS: weakened}],
                                 {"README.md": "upstream\n"})
    old = record.read_bytes()
    ledger = repo / LEDGER

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (code, record.read_bytes(), after) == (3, old, 1)


def test_rerecord_rebased_re_records_the_helpers_line_when_only_the_default_branch_changed_the_go_case_s_sibling_helper_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    record, before = _go_sibling(repo, run_cli, tests_frozen, fed_commits, [],
                                 {GO_HELPERS: GO_HELPER_5365.replace("\"page", "\"bad page")})
    ledger = repo / LEDGER

    stale = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]
    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (stale, code, after, "helpers: %s\tTestPage\t%s\n" % (GO_SUITE, GO_REWORDED) in record.read_text()) == (
        1, 0, 0, True)


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_neither_the_go_case_nor_its_sibling_helper_drifted_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    record, before = _go_sibling(repo, run_cli, tests_frozen, fed_commits, [], {"README.md": "upstream\n"})
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes()) == (3, "", old)


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_the_branch_added_a_go_sibling_helper_and_then_weakened_it_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {GO_SUITE: GO_OTHER_5365})
    (repo / GO_SUITE).write_text(GO_PAGE_5365)
    (repo / GO_HELPERS).write_text(GO_HELPER_5365)
    run_cli(tests_frozen, ["record", "--step", EARLIER, GO_SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    lines = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers: ")]
    at = next(i for i, line in enumerate(lines) if line.startswith("case: TestPage")) + 1
    record.write_text("".join(lines[:at + 1] + ["helpers: %s\tTestPage\t%s\n" % (GO_SUITE, GO_RECORDED)]
                              + lines[at + 1:]))
    commits = [("step one", {GO_SUITE: GO_PAGE_5365, GO_HELPERS: GO_HELPER_5365}),
               ("step two", {GO_HELPERS: GO_HELPER_5365.replace("t.Fatalf", "t.Logf")})]
    for subject, files in commits:
        _commit(repo, fed, subject, files)
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})], commits)

    assert _kept(repo, run_cli, tests_frozen, record, before) == (3, True, 1)
