"""In-process cases for veri/diff_step.py: an extra-code step's needed and not-needed behaviours (#6660, #6715)."""
import importlib
import os

import pytest

from diff_step_support import (
    LEDGER,
    Fake,
    _rejected,
    _short,
    make_diff,
)


@pytest.fixture
def diff(monkeypatch, run_cli, tmp_path):
    return make_diff(monkeypatch, run_cli, tmp_path)


@pytest.mark.parametrize("lines", [
    "",
    "NEEDED: a spring recoils | the goal asks for it\nNEEDED: a spring recoils | a criterion asks for it\n",
    "NEEDED: a spring recoils | the goal asks for it\nNOT_NEEDED: a spring recoils | nothing asks for it\n",
    "NOT_NEEDED: a spring recoils |\n",
], ids=["no-line", "two-lines", "one-of-each", "no-reason"])
def test_6660_an_extra_code_step_whose_report_lacks_exactly_one_reasoned_line_for_a_behaviour_is_a_verify_diff_reject(
        diff, lines):
    step = importlib.import_module("veri.extra_code").step(
        ["a cam ⟦lifts⟧ on `up | down`; then rests", "a spring recoils"])
    held = ("SUITE: ok\nNOT_NEEDED: `UNPINNED:  a cam  ⟦lifts⟧ on `up | down`;  then rests` | nothing asks for it\n"
            + lines)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 1, out + err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in reason, "then rests" in reason) == (True, False)
    assert (fake.launched(), "step-tick.sh" in fake.names()) == ([], False)
    assert _rejected(diff)["step"] == step


def test_6660_an_extra_code_step_with_an_unjudged_behaviour_is_a_verify_diff_reject_with_diff_switched_off(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = "SUITE: ok\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
    diff(step=step, skip="diff", answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, skip="diff", report=held)

    assert code == 1, out + err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in reason, "a cam lifts" in reason) == (True, False)
    assert (fake.launched(), "step-tick.sh" in fake.names()) == ([], False)
    assert _rejected(diff)["step"] == step


def test_6660_the_verifier_of_a_judged_extra_code_step_is_given_the_steps_text_with_the_needed_and_not_needed_lines(
        diff):
    extra_code = importlib.import_module("veri.extra_code")
    step = extra_code.step(["a cam lifts", "a spring recoils"])
    needed = "NEEDED: a cam lifts | the goal asks for it"
    not_needed = "NOT_NEEDED: a spring recoils | nothing asks for it"
    held = "MARKER-6660 why I did it\nSUITE: make unit 1 passed\n%s\n%s\n" % (needed, not_needed)
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})

    assert (code, fake.launched()) == (3, ["verdict-diff"]), out + err
    args = fake.call("detach-leaf.sh")[1]
    judged = args[args.index("--step") + 1]
    assert [line in judged for line in (needed, not_needed)] == [True, True], judged
    assert (extra_code.recognises(judged), "MARKER-6660" in judged, "SUITE:" in judged) == (True, False, False)
    record = (diff.wt / ".tdd" / "issue-12-diff-step-wait").read_text()
    ledger = (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert ("the goal asks for it" in record, ledger) == (False, LEDGER % step)


def _passed(diff, step, held):
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 0, out + err
    steps = [line for line in (diff.wt / ".tdd" / "issue-12.md").read_text().split("\n") if line.startswith("- [")]
    added = [line.removeprefix("- [ ] ") for line in steps if line not in (LEDGER % step).split("\n")]
    behaviours = [line.partition("what verify-branch rejected: ")[2].partition(" ⟦branch-repair⟧")[0] for line in added]
    return added, behaviours, steps, fake


def test_6660_a_passed_extra_code_step_appends_one_red_green_repair_step_per_needed_behaviour_before_the_tick(diff):
    extra_code = importlib.import_module("veri.extra_code")
    behaviours = ["a cam lifts", "a spring recoils", "a pawl catches"]
    step = extra_code.step(behaviours)
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\nNEEDED: a pawl catches | a criterion asks for it\n")
    added, _, steps, fake = _passed(diff, step, held)
    assert [[b for b in behaviours if "what verify-branch rejected: " + b in line] for line in added] == [
        ["a cam lifts"], ["a pawl catches"]], steps
    ledger = importlib.import_module("veri.ledger")
    kinds = ["⟦branch-repair⟧", "⟦diff-checked⟧", "⟦replacement⟧", "⟦passes-at-base⟧"]
    assert [[kind for kind in kinds if ledger.has_kind(line, kind)] for line in added] == [["⟦branch-repair⟧"]] * 2
    commits = [(at, c[1]) for at, c in enumerate(fake.calls) if c[0] == "git" and c[1][:1] == ("commit",)]
    assert len(commits) == 1, commits
    at, args = commits[0]
    subject = args[args.index("-m") + 1]
    assert (subject.startswith("plan:"), subject == "plan: verify-branch repair step") == (True, False)
    assert at < fake.names().index("step-tick.sh")


def test_6660_a_passed_extra_code_step_with_every_behaviour_not_needed_appends_no_step_and_is_ticked(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 0, out + err
    before, heading, section = (diff.wt / ".tdd" / "issue-12.md").read_text().partition(
        "\n## Extra code this run removed\n")
    assert (before.rstrip("\n"), bool(heading)) == ((LEDGER % step).rstrip("\n"), True), section
    bullets = [line for line in section.split("\n") if line]
    assert len(bullets) == 2, section
    assert [(line[:2], behaviour in line, "nothing asks for it" in line) for line, behaviour in
            zip(bullets, ["a cam lifts", "a spring recoils"], strict=True)] == [("- ", True, True)] * 2, section
    assert [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)] == []
    assert _short(fake.call("step-tick.sh")[1]) == ("12",)


def test_6715_a_needed_line_for_a_behaviour_the_extra_code_step_does_not_name_appends_its_own_repair_step_too(diff):
    named = "a cam lifts on `up | down`"
    step = importlib.import_module("veri.extra_code").step([named, "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNEEDED: %s | the goal asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\n"
            "NEEDED: a pawl ⟦catches⟧⟂ twice | it takes the place of the cam\n" % named)
    added, behaviours, steps, fake = _passed(diff, step, held)
    assert sorted(behaviours) == [named, "a pawl [catches] twice"], steps
    ledger = importlib.import_module("veri.ledger")
    kinds = ["⟦branch-repair⟧", "⟦diff-checked⟧", "⟦replacement⟧", "⟦passes-at-base⟧"]
    assert [[kind for kind in kinds if ledger.has_kind(line, kind)] for line in added] == [["⟦branch-repair⟧"]] * 2
    commits = [(at, c[1]) for at, c in enumerate(fake.calls) if c[0] == "git" and c[1][:1] == ("commit",)]
    assert len(commits) == 1, commits
    at, args = commits[0]
    subject = args[args.index("-m") + 1]
    assert (subject.startswith("plan:"), subject == "plan: verify-branch repair step") == (True, False)
    assert at < fake.names().index("step-tick.sh")


def test_6715_two_needed_lines_for_behaviours_the_extra_code_step_does_not_name_each_append_their_own_repair_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NEEDED: a pawl catches | it takes the place of the cam\n"
            "NEEDED: a dial turns | it takes the place of the cam\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a pawl catches", "a dial turns"], steps


def test_6715_a_needed_line_with_no_reason_for_a_behaviour_the_extra_code_step_does_not_name_appends_no_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NEEDED: a pawl catches |\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a cam lifts"], steps


def test_6715_an_unnamed_needed_behaviour_with_a_bar_in_backticks_is_held_whole_in_its_repair_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NEEDED: a dial reads `left | right` | it takes the place of the cam\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a dial reads `left | right`"], steps


def test_6715_an_unnamed_needed_line_with_a_bar_in_backticks_and_no_reason_appends_no_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NEEDED: a dial reads `left | right` |\n")
    _, behaviours, steps, _ = _passed(diff, step, held)
    assert behaviours == ["a cam lifts"], steps


def test_6715_a_needed_line_for_an_unnamed_behaviour_stands_in_for_no_named_one_left_unanswered(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: ok\nNOT_NEEDED: a cam lifts | nothing asks for it\n"
            "NEEDED: a pawl catches | it takes the place of the cam\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    assert code == 1, out + err
    reason = (diff.wt / ".tdd" / "verify-diff.reason").read_text()
    assert ("a spring recoils" in reason, "a cam lifts" in reason) == (True, False)
    assert (fake.launched(), "step-tick.sh" in fake.names()) == ([], False)
    assert _rejected(diff)["step"] == step


def test_6660_a_refused_append_of_the_needed_steps_stops_exit_2_and_does_not_tick_the_extra_code_step(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts"])
    ledger = diff.wt / ".tdd" / "issue-12.md"
    before = LEDGER % step + "- [ ] three, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n"
    ledger.write_text(before)
    held = "SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, fake = diff(step=step, report=held)

    commits = [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] == ("commit",)]
    assert code == 2, out + err
    assert (commits, "step-tick.sh" in fake.names(), ledger.read_text()) == ([], False, before)


def test_6660_a_refused_append_of_the_needed_steps_writes_no_not_needed_bullet_to_the_ledger(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    ledger = diff.wt / ".tdd" / "issue-12.md"
    before = LEDGER % step + "- [ ] three, tagged twice ⟦criterion 1⟧ ⟦criterion 2⟧\n"
    ledger.write_text(before)
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NOT_NEEDED: a spring recoils | nothing asks for it\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, report=held)

    assert code == 2, out + err
    assert ledger.read_text() == before


def test_6660_a_passed_extra_code_step_writes_each_not_needed_behaviour_as_a_bullet_ending_the_ledger_for_its_commit(
        diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNOT_NEEDED: a cam lifts | no ⟦criterion 9⟧ asks ⟂ for it\n"
            "NOT_NEEDED: a spring recoils | the goal is silent on it\n")
    path = diff.wt / ".tdd" / "issue-12.md"
    at_tick = []

    class AtTick(Fake):
        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "step-tick.sh":
                at_tick.append(path.read_text())
            return super().__call__(name, *args, **kw)

    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, fake=AtTick(report=held))

    assert (code, len(at_tick)) == (0, 1), out + err
    before, heading, section = at_tick[0].partition("\n## Extra code this run removed\n")
    assert heading, at_tick[0]
    bullets = [line for line in section.split("\n") if line]
    assert [line[:2] for line in bullets] == ["- ", "- "], section
    assert all(part in bullets[0] for part in ("a cam lifts", "[criterion 9]", "for it")), section
    assert all(part in bullets[1] for part in ("a spring recoils", "the goal is silent on it")), section
    assert ("⟦" in section, "⟂" in section) == (False, False), section
    ledger = importlib.import_module("veri.ledger")
    assert ledger.ledger_steps(at_tick[0]) == ledger.ledger_steps(LEDGER % step)


def test_6660_a_passed_extra_code_step_with_every_behaviour_needed_gives_the_ledger_no_removed_code_heading(diff):
    step = importlib.import_module("veri.extra_code").step(["a cam lifts", "a spring recoils"])
    held = ("SUITE: make unit 1 passed\nNEEDED: a cam lifts | the goal asks for it\n"
            "NEEDED: a spring recoils | a criterion asks for it\n")
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, report=held)

    assert code == 0, out + err
    text = (diff.wt / ".tdd" / "issue-12.md").read_text()
    assert "## Extra code this run removed" not in text, text


def test_6660_a_second_passed_extra_code_steps_not_needed_bullet_joins_the_first_ones_under_the_one_heading(diff):
    step = importlib.import_module("veri.extra_code").step(["a spring recoils"])
    ledger = diff.wt / ".tdd" / "issue-12.md"
    first = "- a cam lifts | nothing asks for it"
    ledger.write_text(LEDGER % step + "\n## Extra code this run removed\n\n%s\n" % first)
    held = "SUITE: make unit 1 passed\nNOT_NEEDED: a spring recoils | the goal is silent on it\n"
    diff(step=step, answers={("wait-leaf.sh", "develop-diff"): (3, "")})
    diff(step=step, report=held, answers={("wait-leaf.sh", "verdict-diff"): (3, "")})
    code, out, err, _ = diff(step=step, report=held)

    assert code == 0, out + err
    text = ledger.read_text()
    assert text.count("## Extra code this run removed") == 1, text
    section = text.partition("\n## Extra code this run removed\n")[2]
    assert [line for line in section.split("\n") if line] == [
        first, "- a spring recoils | the goal is silent on it"], text
