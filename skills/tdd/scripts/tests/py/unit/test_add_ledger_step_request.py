"""add_ledger_step.py: add() given a request and options."""
import importlib
import json

import pytest
from add_ledger_step_support import (
    LEDGER,
    NOT_DURABLE,
    PLAN_COMMIT,
    USAGE,
    settled,
    verified_plan,  # noqa: F401
)


@pytest.fixture
def add_ledger_step():
    return importlib.import_module("veri.add_ledger_step")


def test_6091_add_given_a_request_and_no_options_inserts_marked_added_steps_with_the_anchor_criterion(tmp_path, capsys, add_ledger_step):
    ledger = tmp_path / ".tdd" / "issue-42.md"
    ledger.parent.mkdir()
    ledger.write_bytes(LEDGER)

    code = add_ledger_step.add(add_ledger_step.Request(str(ledger), "before", "b two", ("t", "u")))

    captured = capsys.readouterr()
    assert (code, captured.out, settled(captured.err)) == (0, "", NOT_DURABLE)
    assert ledger.read_bytes().decode().split("\n")[3:6] == [
        "- [ ] t ⟦added⟧ ⟦criterion 2⟧",
        "- [ ] u ⟦added⟧ ⟦criterion 2⟧",
        "- [ ] b two ⟦criterion 2⟧",
    ]
    events = [json.loads(line)["event"] for line in (ledger.parent / "events.jsonl").read_text().splitlines()]
    assert (events.count("step-added"), events.count("plan")) == (2, 1)


def test_6091_add_given_a_request_and_options_tags_with_the_criterion_and_leaves_only_planned_steps_unmarked(tmp_path, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    (tmp_path / "issue-42-spec.md").write_text("## Acceptance criteria\n\n" + "".join(f"- [ ] c{n}\n" for n in range(1, 5)))
    got = {}
    for name, options in (("criterion", add_ledger_step.Options(criterion="4")),
                          ("planned", add_ledger_step.Options(criterion="4", planned=True))):
        ledger.write_bytes(LEDGER)
        code = add_ledger_step.add(add_ledger_step.Request(str(ledger), "after", "c three", ("new",)), options)
        got[name] = (code, ledger.read_bytes().decode().split("\n")[5])

    assert got == {
        "criterion": (0, "- [ ] new ⟦added⟧ ⟦criterion 4⟧"),
        "planned": (0, "- [ ] new ⟦criterion 4⟧"),
    }


def test_6091_add_given_a_request_checks_a_skill_edit_unit_unless_options_say_regrade(tmp_path, monkeypatch, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    ledger.write_bytes(LEDGER)
    (tmp_path / "issue-42-spec.md").write_text("## Problem\n\nText.\n\n## Requirements\n\n### gone.md\n")
    monkeypatch.chdir(tmp_path)
    request = add_ledger_step.Request(str(ledger), "after", "b two", ("⟦skill-edit⟧ regrade `gone.md`",))

    refused = add_ledger_step.add(request)
    assert (refused, "gone.md" in capsys.readouterr().err, ledger.read_bytes()) == (2, True, LEDGER)

    code = add_ledger_step.add(request, add_ledger_step.Options(regrade=True))
    assert (code, "regrade `gone.md`" in ledger.read_text()) == (0, True)


def test_6091_add_given_a_request_commits_under_a_live_conductor_unless_options_say_not_to(tmp_path, monkeypatch, add_ledger_step, fake_processes):
    monkeypatch.setattr(add_ledger_step.pid_file, "recorded_started", lambda tree: "1")
    monkeypatch.setattr(add_ledger_step.pid_file, "ancestors", lambda: set())
    git = fake_processes.answers(dict(PLAN_COMMIT, git=(0, "abc1234\n", "")))
    ledger = tmp_path / "issue-42.md"
    request = add_ledger_step.Request(str(ledger), "after", "b two", ("t",))
    got = {}
    for name, given in (("default", ()), ("off", (add_ledger_step.Options(commit=False),))):
        ledger.write_bytes(LEDGER)
        before = len(git.argvs)
        code = add_ledger_step.add(request, *given)
        got[name] = (code, sum(argv[:2] == ["git", "commit"] for argv in git.argvs[before:]))

    assert got == {"default": (0, 1), "off": (0, 0)}


def test_6091_add_given_a_request_answers_2_for_a_refusal_and_1_for_a_second_suite_repair_leaving_the_ledger(tmp_path, capsys, add_ledger_step):
    ledger = tmp_path / "issue-42.md"
    before = LEDGER + "- [ ] fix first.test.sh ⟦suite-repair⟧ ⟦criterion 3⟧\n".encode()
    ledger.write_bytes(before)
    got = {}
    for name, where, anchor, text in (("empty anchor", "after", "", "t"),
                                      ("unmatched anchor", "after", "zzz", "t"),
                                      ("second repair", "after", "b two", "fix second.test.sh ⟦suite-repair⟧")):
        code = add_ledger_step.add(add_ledger_step.Request(str(ledger), where, anchor, (text,)))
        got[name] = (code, capsys.readouterr().err)

    assert got == {
        "empty anchor": (2, USAGE),
        "unmatched anchor": (2, "add-ledger-step.sh: anchor matches no single step: zzz\n"),
        "second repair": (1, "add-ledger-step.sh: this run already inserted a suite-repair step: "
                             "- [ ] fix first.test.sh ⟦suite-repair⟧ ⟦criterion 3⟧\n"),
    }
    assert ledger.read_bytes() == before
