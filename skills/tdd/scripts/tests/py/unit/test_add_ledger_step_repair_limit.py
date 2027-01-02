"""add_ledger_step.py: one suite repair and one lint repair a run, counted from the events log."""
import importlib
import json

import pytest
from add_ledger_step_support import (
    LEDGER,
    NOT_DURABLE,
    PLAN_COMMIT,
    settled,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


def test_main_still_refuses_a_second_suite_repair_while_the_one_this_run_inserted_is_pending_3420(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [ ] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "this run already inserted a suite-repair step" in err
    assert "fix the full-suite failure: first.test.sh" in err


def test_main_inserts_a_suite_repair_when_the_only_suite_repair_step_the_ledger_holds_is_a_retired_one_3420(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        (
            "# Plan for #42\n"
            "\n"
            "- [x] a one ⟦criterion 1⟧\n"
            "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧ ⟂ retired\n"
            "- [ ] b two ⟦criterion 2⟧\n"
        ).encode()
    )

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, settled(err)) == (0, NOT_DURABLE)
    assert "- [ ] fix the full-suite failure: second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_inserts_a_suite_repair_after_the_last_resume_when_the_ledger_holds_one_from_before_it_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 2, "issue": "42", "event": "resume"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_inserts_a_suite_repair_when_the_only_step_added_after_the_last_resume_is_for_a_non_repair_step_or_this_repair_itself_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] c three ⟦added⟧ ⟦criterion 2⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "resume"},
        {"ts": 2, "issue": "42", "event": "step-added", "step": "b two", "anchor": "b two", "added": "1"},
        {"ts": 3, "issue": "42", "event": "step-added", "step": "c three", "anchor": "c three", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "c three", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_refuses_a_second_suite_repair_inserted_after_the_last_resume_whose_step_added_event_names_only_its_anchor_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    events = [
        {"ts": 1, "issue": "42", "event": "resume"},
        {"ts": 2, "issue": "42", "event": "step-added", "step": "b two", "anchor": "b two", "added": "1"},
        {"ts": 3, "issue": "42", "event": "step-added", "step": "first.test.sh", "anchor": "first.test.sh", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "first.test.sh", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "fix the full-suite failure: first.test.sh" in err


def test_main_refuses_a_third_suite_repair_naming_the_one_this_run_inserted_after_the_last_resume_not_an_earlier_runs_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] fix the full-suite failure: second.test.sh ⟦suite-repair⟧ ⟦criterion 2⟧\n"
        "- [ ] c three ⟦criterion 3⟧\n"
    ).encode()
    ledger.write_bytes(before)
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 2, "issue": "42", "event": "resume"},
        {"ts": 3, "issue": "42", "event": "step-added", "anchor": "b two", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "c three", "fix the full-suite failure: third.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "second.test.sh" in err and "first.test.sh" not in err


def test_main_inserts_a_suite_repair_when_the_one_in_the_ledger_was_added_before_the_second_of_two_resumes_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "resume"},
        {"ts": 2, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 3, "issue": "42", "event": "resume"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_refuses_a_second_suite_repair_in_a_first_run_whose_events_hold_step_added_and_no_resume_1607(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", before)
    assert "fix the full-suite failure: first.test.sh" in err


def test_main_inserts_a_suite_repair_when_the_only_earlier_step_this_run_merely_quotes_the_mark_in_its_prose_1613_and_3618_says_durable_on_stderr_not_stdout(tmp_path, monkeypatch, run_cli, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", "")))
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(
        (
            "# Plan for #42\n"
            "\n"
            "- [x] a one ⟦criterion 1⟧\n"
            "- [x] explain why ⟦suite-repair⟧ ends a repair step ⟦added⟧ ⟦criterion 1⟧\n"
            "- [ ] b two ⟦criterion 2⟧\n"
        ).encode()
    )

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: real.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out) == (0, "")
    assert err in ("", "add-ledger-step.sh: the added step is durable (committed in abc1234)\n")
    assert "durable" in err
    assert b"fix the full-suite failure: real.test.sh" in ledger.read_bytes()


def test_main_inserts_a_text_that_only_quotes_the_suite_repair_mark_when_this_run_already_inserted_a_suite_repair_1613(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode())

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "explain why ⟦suite-repair⟧ steps are capped per run"],
    )

    assert (code, settled(err)) == (0, NOT_DURABLE)
    assert "- [ ] explain why ⟦suite-repair⟧ steps are capped per run ⟦added⟧ ⟦criterion 2⟧\n" in ledger.read_text()


def test_main_inserts_a_suite_repair_after_the_last_resume_when_the_step_after_this_runs_anchor_only_quotes_the_mark_1613(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes((
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [x] b two ⟦criterion 2⟧\n"
        "- [x] explain why ⟦suite-repair⟧ steps are capped per run ⟦added⟧ ⟦criterion 2⟧\n"
        "- [ ] c three ⟦criterion 3⟧\n"
    ).encode())
    events = [
        {"ts": 1, "issue": "42", "event": "step-added", "anchor": "a one", "added": "1"},
        {"ts": 2, "issue": "42", "event": "resume"},
        {"ts": 3, "issue": "42", "event": "step-added", "anchor": "b two", "added": "1"},
    ]
    (ledger.parent / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "c three", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert code == 0, err
    assert "second.test.sh ⟦suite-repair⟧" in ledger.read_text()


def test_main_exits_2_naming_the_log_and_the_unreadable_line_when_a_suite_repair_would_follow_an_events_line_that_is_not_utf_8_leaving_the_ledger_1619(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    log = ledger.parent / "events.jsonl"
    log.write_bytes(json.dumps({"ts": 1, "issue": "42", "event": "resume"}).encode() + b"\n\xff\xfe broken\n")

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (2, "", before)
    assert str(log) in err and "broken" in err


def test_main_names_the_log_and_the_unreadable_line_as_its_whole_error_message(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    before = (
        "# Plan for #42\n"
        "\n"
        "- [x] a one ⟦criterion 1⟧\n"
        "- [x] fix the full-suite failure: first.test.sh ⟦suite-repair⟧ ⟦criterion 1⟧\n"
        "- [ ] b two ⟦criterion 2⟧\n"
    ).encode()
    ledger.write_bytes(before)
    log = ledger.parent / "events.jsonl"
    log.write_text(json.dumps({"ts": 1, "issue": "42", "event": "resume"}) + "\n{not json\n")

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (2, "", before)
    assert err == f"add-ledger-step.sh: cannot read {log}, line: {{not json\n"


LINT_LEDGER = (
    "# Plan for #42\n"
    "\n"
    "- [x] a one ⟦criterion 1⟧\n"
    "- [x] make `ruff check .` pass: E501 line too long ⟦diff-checked⟧ ⟦lint-repair⟧ ⟦added⟧ ⟦criterion 1⟧\n"
    "- [x] b two ⟦criterion 2⟧\n"
).encode()


def test_4123_a_second_lint_repair_in_one_run_exits_1_naming_the_first_and_leaves_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LINT_LEDGER)

    code, out, err = run_cli(
        add_ledger_step,
        [str(ledger), "after", "b two", "make `ruff check .` pass: F401 unused import ⟦diff-checked⟧ ⟦lint-repair⟧"],
    )

    assert (code, out, ledger.read_bytes()) == (1, "", LINT_LEDGER)
    assert "this run already inserted a lint-repair step" in err and "E501 line too long" in err


def test_4123_a_lint_repair_is_inserted_beside_a_suite_repair_this_run_and_a_suite_repair_beside_a_lint_repair(tmp_path, run_cli, add_ledger_step):
    for earlier, text in (("fix the full-suite failure: first.test.sh ⟦suite-repair⟧", "make `ruff check .` pass: F401 ⟦diff-checked⟧ ⟦lint-repair⟧"),
                          ("make `ruff check .` pass: E501 ⟦diff-checked⟧ ⟦lint-repair⟧ ⟦added⟧", "fix the full-suite failure: second.test.sh ⟦suite-repair⟧")):
        ledger = tmp_path / "issue-42.md"
        ledger.write_bytes(("# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n"
                            f"- [x] {earlier} ⟦criterion 1⟧\n- [x] b two ⟦criterion 2⟧\n").encode())

        code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

        assert (code, settled(err)) == (0, NOT_DURABLE), (earlier, err)
        assert text in ledger.read_text()


def test_4123_a_lint_repair_step_carries_added(tmp_path, monkeypatch, run_cli, add_ledger_step):
    text = "make `ruff check .` pass: E501 line too long ⟦diff-checked⟧ ⟦lint-repair⟧"
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "a one", text])

    assert (code, settled(err)) == (0, NOT_DURABLE)
    assert f"- [ ] {text} ⟦added⟧ ⟦criterion 1⟧\n" in ledger.read_text()


def test_4760_main_appends_a_quality_repair_step_with_no_added(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    text = "fix POSSIBLE-BUG: test_a.py::test_b expects 1, code yields 2 ⟦diff-checked⟧ ⟦quality-repair⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "c three", text])

    assert (code, out, settled(err), ledger.read_bytes().decode()) == (
        0, "", NOT_DURABLE, LEDGER.decode() + f"- [ ] {text} ⟦criterion 3⟧\n")


def test_6039_a_second_diff_checked_suite_repair_in_one_run_exits_1_naming_the_first_and_leaves_the_ledger(tmp_path, run_cli, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    first = "fix the static-analysis finding in first.go ⟦suite-repair⟧ ⟦diff-checked⟧"
    before = f"# Plan for #42\n\n- [x] a one ⟦criterion 1⟧\n- [x] b two\n- [x] {first}\n".encode()
    ledger.write_bytes(before)
    text = "fix the static-analysis finding in second.go ⟦suite-repair⟧ ⟦diff-checked⟧"

    code, out, err = run_cli(add_ledger_step, [str(ledger), "after", "b two", text])

    assert (code, out, ledger.read_bytes()) == (1, "", before), err
    assert "this run already inserted a suite-repair step" in err and first in err
