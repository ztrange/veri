"""In-process rerecord-refactored cases on asserts moved into a helper and on a case an ordinary green rewrote with its diff shown (PRD 017.11)."""
import hashlib
import importlib
import json

import pytest
from tests_frozen_rerecord_refactored_support import (
    BODY,
    CASE,
    PLAN_LEDGER,
    ROOT_SUITE,
    STEPS,
    VERDICT,
    _ledger,
    _plan_repo,
    _records,
    _skip_lines,
    _step_a_red,
)


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


def test_rerecord_refactored_exit_0_leaves_no_check_earlier_pass_marker_it_did_not_find_4296(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), "def test_one():\n    x = 1\n    assert x == 1\n"]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done", B="pending")
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    green = repo.commit("B green", all=True)
    suite.write_text(suite.read_text().replace("assert x == 1\n", "assert x==1\n"))
    repo.commit("B refactor", all=True)
    (tmp_path / VERDICT).write_text("0")

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]

    assert (code, sorted((tmp_path / ".tdd").glob("check-earlier-*.pass"))) == (0, [])


def test_rerecord_refactored_re_records_a_case_whose_asserts_an_earlier_refactor_moved_into_a_helper_when_a_later_refactor_edits_it_5116(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    a_green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("    assert x\n", "    _check(x)\n\n\ndef _check(x):\n    assert x\n"))
    repo.commit("refactor: extract _check", all=True)
    (tmp_path / VERDICT).write_text("0")
    a_code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, a_green], cwd=tmp_path)[0]
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    run_cli(tests_frozen, ["record", "--step", STEPS[2], ROOT_SUITE], cwd=tmp_path)
    repo.commit("B red", all=True)
    _ledger(tmp_path, A="done", B="pending")
    b_green = repo.commit("B green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("refactor: tidy test_one", all=True)

    b_code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, b_green], cwd=tmp_path)[0]
    refactored = "body: test_suite.py\ttest_one\te7840afd28688b45bf8b9f0bff2633f6b51bc7efd37866f1a3278f1b44310265"
    held = any(refactored in record.read_text().splitlines() for record in _records(tmp_path))

    assert (a_code, b_code, held) == (0, 0, True)


def test_rerecord_refactored_refuses_a_case_with_no_assertion_lines_whose_helpers_assert_a_later_refactor_weakened_5116(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    a_green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("    assert x\n", "    _check(x)\n\n\ndef _check(x):\n    assert x\n"))
    repo.commit("refactor: extract _check", all=True)
    (tmp_path / VERDICT).write_text("0")
    a_code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, a_green], cwd=tmp_path)[0]
    held_at_a = "body: test_suite.py\ttest_one\tca20c102dfc19daa9a9d1660f6f9666b046a2cd03bcf3703af499884030f41c6"
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    run_cli(tests_frozen, ["record", "--step", STEPS[2], ROOT_SUITE], cwd=tmp_path)
    repo.commit("B red", all=True)
    _ledger(tmp_path, A="done", B="pending")
    b_green = repo.commit("B green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n").replace("    assert x\n", "    assert x or True\n"))
    repo.commit("refactor: tidy test_one", all=True)

    b_code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, b_green], cwd=tmp_path)[0]
    kept = any(held_at_a in record.read_text().splitlines() for record in _records(tmp_path))

    assert (a_code, b_code, kept) == (0, 1, True)


def test_check_earlier_exits_0_after_rerecord_refactored_re_records_a_case_whose_asserts_an_earlier_refactor_moved_into_a_helper_5116(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), BODY % ("one", 1)]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, A="done")
    a_green = repo.commit("A green", all=True)
    suite.write_text(suite.read_text().replace("    assert x\n", "    _check(x)\n\n\ndef _check(x):\n    assert x\n"))
    repo.commit("refactor: extract _check", all=True)
    (tmp_path / VERDICT).write_text("0")
    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, a_green], cwd=tmp_path)
    suite.write_text(suite.read_text() + "\n\n" + CASE % ("later", 9))
    run_cli(tests_frozen, ["record", "--step", STEPS[2], ROOT_SUITE], cwd=tmp_path)
    repo.commit("B red", all=True)
    _ledger(tmp_path, A="done", B="pending")
    b_green = repo.commit("B green", all=True)
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    repo.commit("refactor: tidy test_one", all=True)
    run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, b_green], cwd=tmp_path)

    code, out, err = run_cli(tests_frozen, ["check-earlier", PLAN_LEDGER, "--step", "step C"], cwd=tmp_path)

    assert (code, "test_one" in out + err) == (0, False)


def test_rerecord_refactored_re_records_a_case_an_ordinary_green_rewrote_with_its_assertion_kept_and_its_diff_shown_5980(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    suite, step = tmp_path / ROOT_SUITE, STEPS[1]
    repo = _step_a_red(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    repo.commit("A red", all=True)
    (tmp_path / PLAN_LEDGER).write_text("- [x] %s\n- [x] %s\n- [x] %s ⟂ refactor pending\n" % (STEPS[0], step, STEPS[2]))
    new_body = (BODY % ("one", 1)).replace("x = 1\n", "x = 2 - 1\n")
    suite.write_text(suite.read_text().replace(BODY % ("one", 1), new_body))
    green = repo.commit("B green", all=True)
    (tmp_path / ".tdd/verdict-green.exit").write_text("0")
    digest = hashlib.sha256(new_body.encode()).hexdigest()
    (tmp_path / ".tdd/verify-green-frozen-shown").write_text("%s\ttest_one\t%s\n" % (ROOT_SUITE, digest))

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    journal = tmp_path / ".tdd" / "events.jsonl"
    lines = journal.read_text().splitlines() if journal.exists() else []
    logged = [(e["case"], e["file"], e["commit"], e.get("reason")) for e in map(json.loads, filter(str.strip, lines))
              if e["event"] == "tests-frozen-rerecorded"]

    assert (code, logged) == (0, [("test_one", ROOT_SUITE, green, "assertions-kept")])


def _ordinary_green_rewrite(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, new_body, shown_body):
    """Step B's ordinary green rewrites test_one to new_body; the verifier was shown shown_body; returns (green, record, its bytes)."""
    suite = tmp_path / ROOT_SUITE
    repo = _step_a_red(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    repo.commit("A red", all=True)
    (tmp_path / PLAN_LEDGER).write_text("- [x] %s\n- [x] %s\n- [x] %s ⟂ refactor pending\n" % (STEPS[0], STEPS[1], STEPS[2]))
    suite.write_text(suite.read_text().replace(BODY % ("one", 1), new_body))
    green = repo.commit("B green", all=True)
    (tmp_path / ".tdd/verdict-green.exit").write_text("0")
    (tmp_path / VERDICT).write_text("0")
    digest = hashlib.sha256(shown_body.encode()).hexdigest()
    (tmp_path / ".tdd/verify-green-frozen-shown").write_text("%s\ttest_one\t%s\n" % (ROOT_SUITE, digest))
    (record,) = (tmp_path / ".tdd").glob("tests-frozen-*.record")
    return green, record, record.read_bytes()


def test_rerecord_refactored_still_exits_1_naming_a_case_an_ordinary_green_rewrote_with_its_assertion_changed_though_its_diff_was_shown_5980(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    new_body = (BODY % ("one", 1)).replace("    assert x\n", "    assert x > 0\n")
    green, record, before = _ordinary_green_rewrite(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, new_body, new_body)

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    journal = tmp_path / ".tdd" / "events.jsonl"
    lines = journal.read_text().splitlines() if journal.exists() else []
    logged = [e for e in map(json.loads, filter(str.strip, lines)) if e["event"] == "tests-frozen-rerecorded"]

    assert (code, _skip_lines(err, "test_suite.py test_one"), record.read_bytes() == before, logged) == (
        1, 1, True, [])


def test_rerecord_refactored_still_exits_1_naming_a_case_an_ordinary_green_rewrote_with_its_assertion_kept_though_its_diff_shown_was_an_older_body_5980(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    new_body = (BODY % ("one", 1)).replace("x = 1\n", "x = 2 - 1\n")
    green, record, before = _ordinary_green_rewrite(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, new_body, BODY % ("one", 1))

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    journal = tmp_path / ".tdd" / "events.jsonl"
    lines = journal.read_text().splitlines() if journal.exists() else []
    logged = [e for e in map(json.loads, filter(str.strip, lines)) if e["event"] == "tests-frozen-rerecorded"]

    assert (code, _skip_lines(err, "test_suite.py test_one"), record.read_bytes() == before, logged) == (
        1, 1, True, [])


def test_rerecord_refactored_re_records_a_case_from_the_shown_file_the_green_prompt_builder_wrote_for_its_setup_change_5980(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")
    suite, spec = tmp_path / ROOT_SUITE, tmp_path / "spec.md"
    repo = _step_a_red(tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits)
    repo.commit("A red", all=True)
    _ledger(tmp_path, Z="done", A="done")
    suite.write_text(suite.read_text().replace("x = 1\n", "x = 2 - 1\n"))
    spec.write_text("## Problem\n\nx\n")
    built = run_cli(build_verify_prompt, ["--step", STEPS[2], "--fast-cmd", "make unit", "green", str(spec), ROOT_SUITE,
                                          "test_one"], cwd=tmp_path)[0]
    _ledger(tmp_path, Z="done", A="done", B="pending")
    green = repo.commit("B green", all=True)
    (tmp_path / ".tdd/verdict-green.exit").write_text("0")

    code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
    journal = tmp_path / ".tdd" / "events.jsonl"
    lines = journal.read_text().splitlines() if journal.exists() else []
    logged = [(e["case"], e["file"], e["commit"], e.get("reason")) for e in map(json.loads, filter(str.strip, lines))
              if e["event"] == "tests-frozen-rerecorded"]

    assert (built, code, logged) == (0, 0, [("test_one", ROOT_SUITE, green, "assertions-kept")])


def test_rerecord_refactored_still_exits_1_naming_a_case_whose_multi_line_assertion_changed_only_on_a_continuation_line_5980(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    frozen_body = "def test_one():\n    x = 1\n    assert x == (\n        1)\n"
    new_body = frozen_body.replace("        1)\n", "        x * 0)\n")
    suite = tmp_path / ROOT_SUITE
    repo = _plan_repo(tmp_path, monkeypatch, fed_commits)
    suite.write_text("\n\n".join([CASE % ("base", 0), frozen_body]))
    run_cli(tests_frozen, ["record", "--step", STEPS[1], ROOT_SUITE], cwd=tmp_path)
    repo.commit("A red", all=True)
    _ledger(tmp_path, Z="done", A="done", B="pending")
    suite.write_text(suite.read_text().replace(frozen_body, new_body))
    green = repo.commit("B green", all=True)
    (tmp_path / ".tdd/verdict-green.exit").write_text("0")
    digest = hashlib.sha256(new_body.encode()).hexdigest()
    (tmp_path / ".tdd/verify-green-frozen-shown").write_text("%s\ttest_one\t%s\n" % (ROOT_SUITE, digest))
    (record,) = _records(tmp_path)
    before = record.read_bytes()

    code, _, err = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)
    journal = tmp_path / ".tdd" / "events.jsonl"
    lines = journal.read_text().splitlines() if journal.exists() else []
    logged = [e for e in map(json.loads, filter(str.strip, lines)) if e["event"] == "tests-frozen-rerecorded"]

    assert (code, _skip_lines(err, "test_suite.py test_one"), record.read_bytes() == before, logged) == (
        1, 1, True, [])


def test_rerecord_refactored_records_nothing_for_a_case_with_its_assertion_kept_and_its_diff_shown_when_verify_green_rejected_or_was_skipped_5980(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits):
    new_body = (BODY % ("one", 1)).replace("x = 1\n", "x = 2 - 1\n")
    green, record, before = _ordinary_green_rewrite(
        tmp_path, run_cli, tests_frozen, monkeypatch, fed_commits, new_body, new_body)
    (tmp_path / VERDICT).unlink()
    journal = tmp_path / ".tdd" / "events.jsonl"
    outcomes = []

    for verdict in ("1", "skipped"):
        (tmp_path / ".tdd/verdict-green.exit").write_text(verdict)
        code = run_cli(tests_frozen, ["rerecord-refactored", PLAN_LEDGER, green], cwd=tmp_path)[0]
        lines = journal.read_text().splitlines() if journal.exists() else []
        logged = [e for e in map(json.loads, filter(str.strip, lines)) if e["event"] == "tests-frozen-rerecorded"]
        outcomes.append((code, record.read_bytes() == before, logged))

    assert outcomes == [(3, True, []), (3, True, [])]
