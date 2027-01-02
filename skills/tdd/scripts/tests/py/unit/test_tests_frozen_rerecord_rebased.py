"""In-process rerecord-rebased cases on a history committed through fed_commits (PRD 017.10).

A process case cloned origin, branched, committed upstream, pushed and ran `git rebase origin/main`. Here the branch
is committed, `checkout` returns to the fork point (the branch's commits stay readable, as the pre-rebase sha does),
upstream is committed and `ref("origin/main")` names it, and the branch's commits are committed again as the rebase
left them: a commit whose patch upstream already holds is gone, the others carry upstream's lines they did not touch.
"""
import importlib

import pytest
from tests_frozen_rerecord_rebased_support import (
    CURRENT,
    EARLIER,
    LEDGER,
    SUITE,
    _commit,
    _origin,
    _rebase,
    _upstream_only,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


WIDE = "def test_config_2552():\n    a = %d\n    b = 0\n    c = 0\n    d = 0\n    assert f() == %d\n"


def test_rerecord_rebased_re_records_an_earlier_case_changed_only_upstream_so_check_earlier_exits_0_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    _, before = _upstream_only(repo, run_cli, tests_frozen, fed_commits)
    ledger = repo / LEDGER
    stale = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]
    usage = run_cli(tests_frozen, [], cwd=repo)[2]

    assert (stale, code, after) == (1, 0, 0)
    assert "rerecord-rebased" in usage


def test_rerecord_rebased_run_from_a_subdirectory_re_records_the_same_upstream_only_case_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    _, before = _upstream_only(repo, run_cli, tests_frozen, fed_commits)
    ledger = repo / LEDGER
    stale = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    code, _, _ = run_cli(tests_frozen, ["rerecord-rebased", "../" + LEDGER, before], cwd=repo / "tests")
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (stale, code, after) == (1, 0, 0)


def _refused(root, run_cli, tests_frozen, fed_commits, step_two, rebased):
    """Step one pins WIDE % (5, 1); `step_two` is the second branch commit's files; upstream sets WIDE % (1, 3)."""
    repo, base = _origin(root, fed_commits, {SUITE: WIDE % (1, 1)})
    (root / SUITE).write_text(WIDE % (5, 1))
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=root)
    _commit(root, repo, "step one", {SUITE: WIDE % (5, 1)})
    _commit(root, repo, "step two", step_two)
    (root / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    return _rebase(root, repo, base, [("upstream", {SUITE: WIDE % (1, 3)})], rebased)


def test_rerecord_rebased_refuses_a_stale_case_the_branch_and_origin_both_edited_identically_since_its_record_because_its_pre_rebase_body_no_longer_matches_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    before = _refused(repo, run_cli, tests_frozen, fed_commits, {SUITE: WIDE % (1, 3), "lib.py": "one\n"},
                      [("step one", {SUITE: WIDE % (5, 3)}),
                       ("step two edits the frozen case as origin will", {SUITE: WIDE % (1, 3), "lib.py": "one\n"})])
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, record.read_bytes()) == (1, old)
    assert out.splitlines() == ["test_config_2552 (%s)" % EARLIER]


def test_rerecord_rebased_refuses_a_stale_case_whose_head_body_differs_from_origins_though_the_record_matched_before_the_rebase_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    before = _refused(repo, run_cli, tests_frozen, fed_commits, {"lib.py": "one\n"},
                      [("step one", {SUITE: WIDE % (5, 3)}), ("step two", {"lib.py": "one\n"})])
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, record.read_bytes()) == (1, old)
    assert out.splitlines() == ["test_config_2552 (%s)" % EARLIER]


def test_rerecord_rebased_exits_1_naming_only_the_refused_case_while_re_recording_the_other_stale_one_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    case = "def test_%s_2552():\n    a = %d\n    b = 0\n    c = 0\n    d = 0\n    assert f() == %d\n"
    suites = {name: "tests/test_%s.py" % name for name in ("kept", "refused")}
    fed, base = _origin(repo, fed_commits, {suite: case % (name, 1, 1) for name, suite in suites.items()})
    steps = {"kept": "step one pins the kept case", "refused": "step two pins the refused case"}
    current = "step three adds another"
    for name, suite in suites.items():
        (repo / suite).write_text(case % (name, 5 if name == "refused" else 1, 2 if name == "kept" else 1))
        run_cli(tests_frozen, ["record", "--step", steps[name], suite], cwd=repo)
        fed.add("tests")
        fed.commit("step " + name)
    _commit(repo, fed, "step three edits the refused case", {suites["refused"]: case % ("refused", 9, 1)})
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (steps["kept"], steps["refused"], current))
    before = _rebase(repo, fed, base, [
        ("upstream 2", {suites["kept"]: case % ("kept", 1, 2)}),
        ("upstream 3", {suite: case % (name, 1, 3) for name, suite in suites.items()})], [
        ("step refused", {suites["refused"]: case % ("refused", 5, 3)}),
        ("step three edits the refused case", {suites["refused"]: case % ("refused", 9, 3)})])
    records = sorted((repo / ".tdd").glob("tests-frozen-*.record"))
    old = {path: path.read_bytes() for path in records}

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    changed = [path for path in records if path.read_bytes() != old[path]]
    kept_check = run_cli(tests_frozen, ["check-earlier", str(repo / LEDGER), "--step", current], cwd=repo)[1]
    assert (code, len(changed)) == (1, 1)
    assert out.splitlines() == ["test_refused_2552 (%s)" % steps["refused"]]
    assert "test_kept_2552" not in kept_check


def test_rerecord_rebased_exits_3_and_rewrites_no_record_when_no_earlier_recorded_case_is_stale_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    case = "def test_config_2552():\n    a = 1\n    b = 0\n    c = 0\n    d = 0\n    assert f() == %d\n"
    fed, base = _origin(repo, fed_commits, {SUITE: case % 1})
    (repo / SUITE).write_text(case % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: case % 2})
    (repo / LEDGER).write_text("- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})], [("step one", {SUITE: case % 2})])
    (record,) = (repo / ".tdd").glob("tests-frozen-*.record")
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes()) == (3, "", old)


def test_rerecord_rebased_skips_a_ticked_earlier_step_with_no_record_file_and_still_re_records_the_stale_one_2552(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    _, before = _upstream_only(repo, run_cli, tests_frozen, fed_commits,
                               steps=("step zero recorded nothing", EARLIER, CURRENT), lib=False)
    ledger = repo / LEDGER

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", CURRENT], cwd=repo)[0]

    assert (code, out, after) == (0, "", 0)
