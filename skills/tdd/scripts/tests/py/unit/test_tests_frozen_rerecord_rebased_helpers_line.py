"""In-process rerecord-rebased cases on a record's helpers line whose digest drifted (PRD 017.10)."""
import importlib
import json

import pytest
from tests_frozen_rerecord_rebased_support import (
    CURRENT,
    EARLIER,
    LEDGER,
    OTHER_5365,
    SUITE,
    _commit,
    _kept,
    _origin,
    _rebase,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


HELPED_5365 = "def check_5365(x):\n    assert x == %d\n\n\ndef test_config_5365():\n    check_5365(1)\n    assert f() == 1\n"


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_the_helpers_digest_drift_comes_from_an_edit_the_branch_made_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: "def test_other_5365():\n    assert f() == 0\n"})
    (repo / SUITE).write_text(HELPED_5365 % 1)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    body = "def test_config_5365():\n    check_5365(1)\n    assert f() == 1"
    digest = importlib.import_module("veri.case_identity").helper_digest(HELPED_5365 % 1, body)
    lines = record.read_text().splitlines(keepends=True)
    at = next(i for i, line in enumerate(lines) if line.startswith("case: test_config_5365")) + 1
    record.write_text("".join(lines[:at + 1] + ["helpers: %s\ttest_config_5365\t%s\n" % (SUITE, digest)] + lines[at + 1:]))
    _commit(repo, fed, "step one", {SUITE: HELPED_5365 % 1})
    _commit(repo, fed, "step two weakens the helper", {SUITE: HELPED_5365 % 2})
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: HELPED_5365 % 1}), ("step two weakens the helper", {SUITE: HELPED_5365 % 2})])
    old = record.read_bytes()
    ledger = repo / LEDGER

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (code, after, record.read_bytes()) == (3, 1, old)


def test_rerecord_rebased_re_records_the_helpers_line_and_exits_0_when_the_helpers_digest_drift_comes_only_from_upstream_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: (HELPED_5365 % 1).replace("f() == 1", "f() == 0")})
    (repo / SUITE).write_text(HELPED_5365 % 1)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    body = "def test_config_5365():\n    check_5365(1)\n    assert f() == 1"
    digest = importlib.import_module("veri.case_identity").helper_digest(HELPED_5365 % 1, body)
    lines = record.read_text().splitlines(keepends=True)
    at = next(i for i, line in enumerate(lines) if line.startswith("case: test_config_5365")) + 1
    record.write_text("".join(lines[:at + 1] + ["helpers: %s\ttest_config_5365\t%s\n" % (SUITE, digest)] + lines[at + 1:]))
    _commit(repo, fed, "step one", {SUITE: HELPED_5365 % 1})
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream weakens the helper", {SUITE: (HELPED_5365 % 2).replace("f() == 1", "f() == 0")})],
                     [("step one", {SUITE: HELPED_5365 % 2})])
    ledger = repo / LEDGER
    fresh = "a4337d50492cb3f0c0e87bde93d562e409d0b830f585a9e8ec3e1a2d207758de"

    stale = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]
    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (stale, code, after, "\t%s\n" % fresh in record.read_text()) == (1, 0, 0, True)


HOLLOWED_5365 = (HELPED_5365 % 1).replace("    assert x == 1\n", "    print(x)\n")


NESTED_5365 = ("def inner_5365(x):\n    assert x == %d\n\n\ndef check_5365(x):\n    inner_5365(x)\n\n\n"
               "def test_config_5365():\n    check_5365(1)\n    assert f() == 1\n")


def _helped(root, run_cli, tests_frozen, fed_commits, origin, recorded, branch, upstream, resolved=()):
    """origin holds `origin` as the suite; step one commits `recorded` and records test_config_5365 with the helpers
    line its text gives; `branch` is the suite texts of the branch's later commits, `upstream` the suite text the
    default branch then commits (None: a README commit only), `resolved` the commits the rebase adds after the
    branch's own (with a README-only upstream), as a conflict resolution would. Returns the record and the pre-rebase
    head."""
    repo, base = _origin(root, fed_commits, {SUITE: origin})
    (root / SUITE).write_text(recorded)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=root)
    (record,) = (root / ".tdd").glob("tests-frozen-*.record")
    digest = importlib.import_module("veri.case_identity").helper_digest(recorded, "def test_config_5365():\n    check_5365(1)\n    assert f() == 1")
    lines = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers: ")]
    at = next(i for i, line in enumerate(lines) if line.startswith("case: test_config_5365")) + 1
    record.write_text("".join(lines[:at + 1] + ["helpers: %s\ttest_config_5365\t%s\n" % (SUITE, digest)]
                              + lines[at + 1:]))
    commits = [("step one", {SUITE: recorded})] + [("step two", {SUITE: text}) for text in branch]
    for subject, files in commits:
        _commit(root, repo, subject, files)
    (root / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    if upstream is None:
        return record, _rebase(root, repo, base, [("upstream", {"README.md": "upstream\n"})],
                               commits + list(resolved))
    return record, _rebase(root, repo, base, [("upstream", {SUITE: upstream})],
                           [(subject, {SUITE: upstream if subject == "step one" else files[SUITE]})
                            for subject, files in commits])


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_the_branch_added_a_helper_and_then_hollowed_it_out_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    record, before = _helped(repo, run_cli, tests_frozen, fed_commits, OTHER_5365, HELPED_5365 % 1,
                             [HOLLOWED_5365], None)

    assert _kept(repo, run_cli, tests_frozen, record, before) == (3, True, 1)


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_the_branch_weakened_a_helper_the_case_s_helper_calls_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    record, before = _helped(repo, run_cli, tests_frozen, fed_commits, OTHER_5365, NESTED_5365 % 1,
                             [NESTED_5365 % 2], None)

    assert _kept(repo, run_cli, tests_frozen, record, before) == (3, True, 1)


def test_rerecord_rebased_re_records_the_helpers_line_when_only_the_default_branch_changed_a_helper_the_case_s_helper_calls_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    record, before = _helped(repo, run_cli, tests_frozen, fed_commits, (NESTED_5365 % 1).replace("f() == 1", "f() == 0"),
                             NESTED_5365 % 1, [], NESTED_5365 % 2)
    ledger = repo / LEDGER

    stale = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]
    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (stale, code, after) == (1, 0, 0)


def test_rerecord_rebased_exits_3_and_keeps_the_record_when_the_rebased_tip_weakens_a_helper_the_pre_rebase_sha_kept_5365(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    record, before = _helped(repo, run_cli, tests_frozen, fed_commits, OTHER_5365, HELPED_5365 % 1, [], None,
                             resolved=[("resolution", {SUITE: HELPED_5365 % 2})])

    assert _kept(repo, run_cli, tests_frozen, record, before) == (3, True, 1)


@pytest.mark.parametrize("pre", ["0" * 40, "nonsense"])
def test_rerecord_rebased_exits_2_naming_a_pre_rebase_sha_that_names_no_commit_when_only_the_helpers_drifted_5365(
        tmp_path, run_cli, tests_frozen, fed_commits, pre):
    repo = tmp_path / "repo"
    record, _ = _helped(repo, run_cli, tests_frozen, fed_commits, (NESTED_5365 % 1).replace("f() == 1", "f() == 0"),
                        NESTED_5365 % 1, [], NESTED_5365 % 2)
    old = record.read_bytes()

    code, out, err = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), pre], cwd=repo)

    assert (code, out, pre in err, record.read_bytes()) == (2, "", True, old)


HELPED_6383 = "def check_6383(x):\n    assert x == 1\n\n\ndef test_config_6383():\n    check_6383(1)\n    assert f() == %d\n"


def test_rerecord_rebased_does_not_journal_a_case_only_the_default_branch_changed_though_it_has_a_helpers_line_and_verify_rebase_passed_6383(
        tmp_path, run_cli, tests_frozen, fed_commits, monkeypatch):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: HELPED_6383 % 1})
    (repo / SUITE).write_text(HELPED_6383 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    identity = importlib.import_module("veri.case_identity")
    digest = identity.helper_digest(HELPED_6383 % 2, identity.bodies_of(HELPED_6383 % 2, "test_config_6383")[0])
    lines = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers: ")]
    at = next(i for i, line in enumerate(lines) if line.startswith("case: test_config_6383")) + 1
    record.write_text("".join(lines[:at + 1] + ["helpers: %s\ttest_config_6383\t%s\n" % (SUITE, digest)]
                              + lines[at + 1:]))
    _commit(repo, fed, "step one", {SUITE: HELPED_6383 % 2})
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream 2", {SUITE: HELPED_6383 % 2}),
                                       ("upstream 3", {SUITE: HELPED_6383 % 3})], [])
    journal = repo / ".tdd/events.jsonl"
    journal.write_text(json.dumps({"event": "verdict", "phase": "rebase", "verdict": "PASS", "tree": "judged"}) + "\n")
    monkeypatch.setattr(importlib.import_module("case_history"), "same_outside_tdd",
                        lambda tree, rev: (tree, rev) == ("judged", "HEAD"))
    ledger = repo / LEDGER

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]
    logged = [e["case"] for e in map(json.loads, journal.read_text().splitlines())
              if e["event"] == "tests-frozen-rerecorded"]

    assert (code, out, after, logged) == (0, "", 0, [])
