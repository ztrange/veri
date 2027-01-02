"""In-process rerecord-rebased cases on a case two steps own: only the latest owner's record counts (PRD 017.10)."""
import importlib

import pytest
from tests_frozen_rerecord_rebased_support import LEDGER, SUITE, _commit, _origin, _rebase


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


CASE_3150 = "def test_config_3150():\n    a = 1\n    b = 0\n    c = 0\n    d = 0\n    assert f() == %d\n"


OLDER, LATER, CURRENT_3150 = "step one pins the config", "step two repins the config", "step three adds another"


def _two_owners(root, run_cli, tests_frozen, fed_commits):
    """Step one records CASE_3150 % 2 and step two % 3, committed together at % 3; returns (fed log, base, the
    older step's record, the later step's record)."""
    repo, base = _origin(root, fed_commits, {SUITE: CASE_3150 % 1})
    (root / SUITE).write_text(CASE_3150 % 2)
    run_cli(tests_frozen, ["record", "--step", OLDER, SUITE], cwd=root)
    (older_record,) = (root / ".tdd").glob("tests-frozen-*.record")
    (root / SUITE).write_text(CASE_3150 % 3)
    run_cli(tests_frozen, ["record", "--step", LATER, SUITE], cwd=root)
    (later_record,) = set((root / ".tdd").glob("tests-frozen-*.record")) - {older_record}
    _commit(root, repo, "steps one and two", {SUITE: CASE_3150 % 3})
    (root / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (OLDER, LATER, CURRENT_3150))
    return repo, base, older_record, later_record


def test_rerecord_rebased_exits_3_printing_nothing_for_a_case_whose_older_owners_superseded_record_is_stale_and_check_earlier_passes_3150(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base, _, _ = _two_owners(repo, run_cli, tests_frozen, fed_commits)
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("steps one and two", {SUITE: CASE_3150 % 3})])
    ledger = repo / LEDGER

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    earlier_code, earlier_out, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT_3150],
                                           cwd=repo)

    assert (code, out, earlier_code, earlier_out) == (3, "", 0, "")


def test_rerecord_rebased_exits_1_naming_the_latest_owning_step_and_not_the_older_one_when_the_branch_changed_the_body_3150(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base, _, _ = _two_owners(repo, run_cli, tests_frozen, fed_commits)
    _commit(repo, fed, "step three edits the case", {SUITE: CASE_3150 % 4})
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("steps one and two", {SUITE: CASE_3150 % 3}), ("step three edits the case", {SUITE: CASE_3150 % 4})])
    ledger = repo / LEDGER

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)

    assert (code, out.splitlines()) == (1, ["test_config_3150 (%s)" % LATER])


def test_rerecord_rebased_re_records_the_latest_owners_record_and_leaves_the_older_steps_record_untouched_when_the_default_branch_changed_the_body_3150(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base, older_record, later_record = _two_owners(repo, run_cli, tests_frozen, fed_commits)
    # Upstream already holds the branch's one change, so the rebase leaves no commit of the branch.
    before = _rebase(repo, fed, base, [("upstream changes the body", {SUITE: (CASE_3150 % 3).replace("a = 1", "a = 9")})],
                     [])
    ledger = repo / LEDGER
    older_bytes, later_bytes = older_record.read_bytes(), later_record.read_bytes()

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    earlier_code, _, _ = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT_3150], cwd=repo)

    assert (code, older_record.read_bytes() == older_bytes, later_record.read_bytes() != later_bytes,
            earlier_code) == (0, True, True, 0)
