"""In-process cases for veri/pr_checks.py, the module pr-checks.sh is a shim over (PRD 038.8, #4392)."""
import importlib
import os

import pytest

LEDGER = "# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [x] the full suite is green ⟦full-suite⟧ ⟦criterion 2⟧\n"
BASE = "b" * 40
LINT = "make lint"
URL = "https://github.com/o/r/issues/99"
TIER_CALL = ("detect-test-command.sh", ("--tier", "branch checks"))


def without_file_length(names):
    return [name for name in names if name != "file-length.sh"]


def without_tier_call(calls):
    """(basename, args) of the calls, less file-length.sh's and the first TIER_CALL."""
    made = [(c[0], c[1]) for c in calls if without_file_length([c[0]])]
    if TIER_CALL in made:
        made.remove(TIER_CALL)
    return made


class Fake:
    """A run_script stand-in: records (basename, args, cwd, env, kw) and answers from <answers>, keyed by
    (basename, a tuple of leading arguments, or None) -> (code, stdout). <files> maps a worktree path to the text a
    call writes there: {(basename, leading arguments): {path: text}}."""

    def __init__(self, wt, answers=None, files=None):
        self.wt, self.answers, self.files, self.calls = wt, dict(answers or {}), dict(files or {}), []

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        self.calls.append((base, args, cwd, env, kw))
        for (script, lead), written in self.files.items():
            if base == script and args[:len(lead)] == lead:
                for path, text in written.items():
                    (self.wt / path).write_text(text)
        for (script, lead), (code, out) in self.answers.items():
            if base == script and (lead is None or args[:len(lead)] == lead):
                return code, out, ""
        if base == "git" and args[:1] == ("merge-base",):
            return 0, BASE + "\n", ""
        if (base, args) == TIER_CALL:
            return 3, "", ""
        if base == "detect-test-command.sh":
            return 0, LINT + "\n", ""
        if base == "detach-command.sh" and args[:1] == ("wait",):
            (self.wt / ".tdd" / "lint.exit").write_text("0\n")
            return 0, "", ""
        if base in ("test-quality.sh", "red-setup.sh", "coupling.sh", "refactor-candidates.sh", "unwired.sh"):
            return 3, "", ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]

    def call(self, base, first=None):
        return next(c for c in self.calls if c[0] == base and (first is None or c[1][:1] == (first,)))


@pytest.fixture
def checks(monkeypatch, run_cli, tmp_path):
    """checks(answers=None, files=None, missing=(), argv=None, ledger=LEDGER) runs pr-checks for issue 12 from the main
    tree, the run's worktree at .tdd/wt/12; returns (code, stdout, stderr, fake)."""
    fused = importlib.import_module("veri.fused")
    pr_checks = importlib.import_module("veri.pr_checks")
    monkeypatch.setattr(pr_checks, "default_branch", lambda wt: "main")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def go(answers=None, files=None, missing=(), argv=None, ledger=LEDGER, fake=None):
        given = {"preflight": (wt / ".tdd" / "issue-12-preflight", "worktree=%s\nfast_cmd=make unit\n" % wt),
                 "ledger": (wt / ".tdd" / "issue-12.md", ledger)}
        for key, (path, text) in given.items():
            if key not in missing:
                path.write_text(text)
        fake = fake or Fake(wt, answers, files)
        monkeypatch.setattr(fused, "run_script", fake)
        code, out, err = run_cli(pr_checks, list(argv if argv is not None else ("12",)), cwd=str(tmp_path))
        return code, out, err, fake

    go.wt = wt
    return go


@pytest.mark.parametrize("argv, missing, named", [
    ((), (), "usage: pr-checks.sh <n>"), (("x",), (), "usage: pr-checks.sh <n>"),
    (("12",), ("preflight",), ".tdd/issue-12-preflight"), (("12",), ("ledger",), ".tdd/issue-12.md")])
def test_4392_bad_arguments_or_a_missing_input_is_exit_2_naming_it_before_any_call(checks, argv, missing, named):
    code, out, err, fake = checks(argv=argv, missing=missing)

    assert (code, fake.calls) == (2, [])
    assert named in err


def test_4392_a_clean_run_makes_the_checks_in_order_with_draft_pr_s_arguments_one_line_per_call(checks):
    (checks.wt / ".tdd" / "lint.out").write_text("LINT-OUTPUT-MARKER\n")
    code, out, err, fake = checks()

    assert code == 0, out + err
    assert [c for c in without_tier_call(fake.calls) if c[0] not in ("git", "red-setup.sh")] == [
        ("detect-test-command.sh", ("--tier", "lint")),
        ("detach-command.sh", ("start", "lint", "sh", "-c", LINT)),
        ("detach-command.sh", ("wait", "lint", "--total", "1800")),
        ("event.sh", ("lint", "exit=0")),
        ("test-quality.sh", ("files", BASE)),
        ("coupling.sh", (BASE,)),
        ("refactor-owed.sh", ("clear", ".tdd/issue-12-refactor-owed.md", "coupling")),
        ("refactor-candidates.sh", ("12", ".tdd/issue-12-refactor-owed.md")),
        ("unwired.sh", ("--accepted", ".tdd/issue-12-unwired-accepted", BASE))]
    assert ("git", ("merge-base", "HEAD", "origin/main")) in [(c[0], c[1]) for c in fake.calls]
    assert {k: v for k, v in fake.call("detach-command.sh", "wait")[4].items() if v} == {
        "out": "/dev/null", "err": ".tdd/lint.wait.err"}
    assert fake.call("test-quality.sh")[4]["out"] == ".tdd/test-quality-files"
    assert (fake.call("coupling.sh")[4]["out"], fake.call("unwired.sh")[4]["out"]) == (".tdd/coupling.out",
                                                                                      ".tdd/unwired.out")
    lint = fake.call("event.sh")[3]
    assert (lint["VERI_ISSUE"], lint["VERI_ACTOR"]) == ("12", "conductor")
    assert all(c[2] == str(checks.wt) for c in fake.calls)
    assert (checks.wt / ".tdd" / "issue-12-lint.md").read_text() == "### Lint\n\n`make lint` passed.\n"
    assert (checks.wt / ".tdd" / "issue-12-test-quality").read_text() == ""
    assert "LINT-OUTPUT-MARKER" not in out
    named = [line for line in out.splitlines() if line.split(" ", 1)[0] in set(fake.names())]
    assert len(named) == len(fake.calls) and all(" exit " in line for line in named)


def test_5602_a_run_whose_red_setup_events_exceed_the_threshold_gets_no_red_setup_call_and_no_candidates_issue(checks):
    row = "| testability | a small fast-tier case: 4 stubs and setup | not-done |\n"
    code, out, err, fake = checks(files={("red-setup.sh", ("worst",)): {".tdd/issue-12-refactor-owed.md": row}})

    assert code == 0, out + err
    assert "red-setup.sh" not in fake.names()
    assert not (checks.wt / ".tdd" / "issue-12-refactor-owed.md").exists()
    assert out.endswith("candidates=\n")
    assert (checks.wt / ".tdd" / "issue-12-pr-checks").read_text() == "candidates=\n"


FORBIDDEN = {"detach-leaf.sh", "supervise.sh", "run-leaf.sh", "wait-leaf.sh", "add-ledger-step.sh", "lint-repair.sh",
             "push-branch.sh", "pr-ready.sh", "pr-ready-wait.sh", "metrics.sh"}


def test_4392_a_clean_run_settles_the_candidates_url_and_launches_appends_commits_pushes_readies_and_renders_nothing(
        checks):
    code, out, err, fake = checks(answers={("refactor-candidates.sh", None): (0, URL + "\n")})

    assert code == 0, out + err
    assert out.endswith("candidates=%s\n" % URL)
    assert (checks.wt / ".tdd" / "issue-12-pr-checks").read_text() == "candidates=%s\n" % URL
    assert FORBIDDEN & set(fake.names()) == set()
    assert [c[1] for c in fake.calls if c[0] == "git" and c[1][:1] in (("commit",), ("push",), ("add",))] == []
    assert (checks.wt / ".tdd" / "issue-12.md").read_text() == LEDGER


def test_4392_touched_test_files_stop_it_with_exit_1_at_test_quality_before_the_leaf_launch(checks):
    code, out, err, fake = checks(answers={("test-quality.sh", ("files",)): (0, "")})

    assert code == 1
    assert out.splitlines()[-1] == ("stopped at test-quality test-quality.sh files %s > .tdd/test-quality-files exit 0"
                                    % BASE)
    assert fake.names()[-1] == "test-quality.sh"
    assert not (checks.wt / ".tdd" / "issue-12-test-quality").exists()


WAITED = "detach-command.sh wait lint --total 1800 > /dev/null 2> .tdd/lint.wait.err"


def test_4392_a_red_lint_writes_its_event_and_section_then_stops_it_at_lint_before_any_repair_step(checks):
    lines = ["line %d" % i for i in range(25)] + ["x" * 400]
    (checks.wt / ".tdd" / "lint.out").write_text("\n".join(lines) + "\n")
    code, out, err, fake = checks(answers={("detach-command.sh", ("wait",)): (1, "2\n")},
                                  files={("detach-command.sh", ("wait",)): {".tdd/lint.exit": "2\n"}})

    assert (code, out.splitlines()[-1]) == (1, "stopped at lint %s exit 1" % WAITED)
    assert (fake.calls[-1][0], fake.calls[-1][1]) == ("event.sh", ("lint", "exit=2"))
    tail = "".join(line[:300] + "\n" for line in lines[-20:])
    assert (checks.wt / ".tdd" / "issue-12-lint.md").read_text() == (
        "### Lint\n\n`make lint` exited 2. The last 20 lines of its output:\n\n~~~text\n" + tail + "~~~\n")
    assert (checks.wt / ".tdd" / "issue-12.md").read_text() == LEDGER


def test_6270_a_red_lint_after_a_lint_repair_step_says_so_in_its_section_and_the_later_checks_run(checks):
    (checks.wt / ".tdd" / "lint.out").write_text("E1 bad\n")
    repaired = LEDGER + "- [x] make `make lint` pass: E1 bad ⟦diff-checked⟧ ⟦lint-repair⟧\n"
    code, out, err, fake = checks(answers={("detach-command.sh", ("wait", "lint")): (1, "2\n")},
                                  files={("detach-command.sh", ("wait", "lint")): {".tdd/lint.exit": "2\n"}},
                                  ledger=repaired)

    assert code == 0, out + err
    assert TIER_CALL in [(c[0], c[1]) for c in fake.calls]
    assert [name for name in fake.names() if name in ("test-quality.sh", "coupling.sh", "refactor-candidates.sh",
                                                      "unwired.sh")] == [
        "test-quality.sh", "coupling.sh", "refactor-candidates.sh", "unwired.sh"]
    today = "### Lint\n\n`make lint` exited 2. The last 20 lines of its output:\n\n~~~text\nE1 bad\n~~~\n"
    section = (checks.wt / ".tdd" / "issue-12-lint.md").read_text()
    assert section.startswith(today)
    assert "The command is not clean after one repair step." in section[len(today):].splitlines()


def test_6270_a_red_lint_no_repair_step_could_be_added_for_says_so_in_its_section_and_the_later_checks_run(checks):
    (checks.wt / ".tdd" / "lint.out").write_text("E1 bad\n")
    (checks.wt / ".tdd" / "issue-12-lint-unrepaired").write_text("")
    code, out, err, fake = checks(answers={("detach-command.sh", ("wait", "lint")): (1, "2\n")},
                                  files={("detach-command.sh", ("wait", "lint")): {".tdd/lint.exit": "2\n"}})

    assert code == 0, out + err
    assert TIER_CALL in [(c[0], c[1]) for c in fake.calls]
    assert [name for name in fake.names() if name in ("test-quality.sh", "coupling.sh", "refactor-candidates.sh",
                                                      "unwired.sh")] == [
        "test-quality.sh", "coupling.sh", "refactor-candidates.sh", "unwired.sh"]
    today = "### Lint\n\n`make lint` exited 2. The last 20 lines of its output:\n\n~~~text\nE1 bad\n~~~\n"
    section = (checks.wt / ".tdd" / "issue-12-lint.md").read_text()
    assert section.startswith(today)
    assert "No repair step could be added." in section[len(today):].splitlines()


def test_4392_a_coupling_pair_writes_the_coupling_section_then_stops_it_at_coupling_recording_no_row(checks):
    pair = "mutual: src/a.py src/b.py\n"
    code, out, err, fake = checks(answers={("coupling.sh", None): (0, "")},
                                  files={("coupling.sh", ()): {".tdd/coupling.out": pair}})

    assert (code, out.splitlines()[-1]) == (1, "stopped at coupling coupling.sh %s > .tdd/coupling.out exit 0" % BASE)
    assert fake.names()[-1] == "coupling.sh"
    assert (checks.wt / ".tdd" / "issue-12-coupling.md").read_text() == "### Coupling\n\n" + pair


def test_4392_an_unwired_finding_stops_it_at_unwired_writing_no_pending_record_and_no_bail(checks):
    code, out, err, fake = checks(answers={("unwired.sh", None): (1, "")},
                                  files={("unwired.sh", ()): {".tdd/unwired.out": "src/lonely.py\n"}})

    assert (code, out.splitlines()[-1]) == (1, "stopped at unwired unwired.sh --accepted .tdd/issue-12-unwired-accepted "
                                               "%s > .tdd/unwired.out exit 1" % BASE)
    assert fake.names()[-1] == "unwired.sh"
    assert not (checks.wt / ".tdd" / "issue-12-unwired-pending").exists()
    assert not (checks.wt / ".tdd" / "issue-12-pr-checks").exists()


def test_6766_a_file_length_finding_stops_it_at_file_length_naming_every_line_right_after_the_lint_run(checks):
    findings = ["src/z.py 301 300", "tests/test_b.py 501 500", "src/a.py 900 300", "src/m.py 302 300"]
    code, out, err, fake = checks(answers={("file-length.sh", None): (1, "".join(f + "\n" for f in findings))})

    assert (code, out.splitlines()[-1]) == (1, "stopped at file-length " + " || ".join(findings))
    assert fake.names()[-2:] == ["event.sh", "file-length.sh"]
    assert (fake.calls[-1][1], fake.calls[-1][2]) == ((BASE,), str(checks.wt))
    assert TIER_CALL not in [(c[0], c[1]) for c in fake.calls]


def test_6766_a_file_length_with_no_answer_stops_it_with_exit_2_at_file_length_making_no_later_check(checks):
    code, out, err, fake = checks(answers={("file-length.sh", None): (2, "")})

    last = out.splitlines()[-1]
    assert code == 2, out + err
    assert last.startswith("stopped at file-length ") and last.endswith(" exit 2"), last
    assert fake.names()[-1] == "file-length.sh"
    assert TIER_CALL not in [(c[0], c[1]) for c in fake.calls]


def test_4392_a_lint_wait_that_runs_out_exits_3_and_a_second_call_only_waits_again(checks):
    code, out, err, fake = checks(answers={("detach-command.sh", ("wait",)): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on lint")
    assert fake.calls[-1][:2] == ("detach-command.sh", ("wait", "lint", "--total", "1800"))
    assert (checks.wt / ".tdd" / "issue-12-pr-checks-wait").exists()

    code, out, err, again = checks()

    assert code == 0, out + err
    assert [c[1][:2] for c in again.calls if c[0] == "detach-command.sh"] == [("wait", "lint")]
    assert "detect-test-command.sh" not in [name for name, _ in without_tier_call(again.calls)]
    assert (checks.wt / ".tdd" / "issue-12-lint.md").read_text() == "### Lint\n\n`make lint` passed.\n"
    assert not (checks.wt / ".tdd" / "issue-12-pr-checks-wait").exists()


WEAK = "weak-assertion | tests/test_a.py::test_one | asserts only truthiness\n"
FIXED = "- [ ] fix the weak-assertion case tests/test_a.py::test_one: why ⟦test-quality⟧ ⟦diff-checked⟧\n"
OTHERS = "".join("- [ ] fix the weak-assertion case tests/test_b.py::%s: why ⟦test-quality⟧ ⟦diff-checked⟧\n" % case
                 for case in ("test_two", "test_three", "test_four"))


@pytest.mark.parametrize("record, more, code", [
    (WEAK, "", 1), (WEAK.replace("weak-assertion", "implementation-coupled"), "", 1),
    (WEAK.replace("weak-assertion", "redundant"), "", 0), (WEAK, FIXED, 0), (WEAK, OTHERS, 0), ("", "", 0)],
    ids=["weak owed", "coupled owed", "redundant gets no step", "already a step", "budget spent", "empty record"])
def test_4392_a_recorded_finding_the_fix_budget_still_owes_a_step_stops_it_at_test_quality(checks, record, more, code):
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text(record)
    code_, out, err, fake = checks(ledger=LEDGER + more)

    assert code_ == code, out + err
    assert "test-quality.sh" not in fake.names()
    if code:
        assert out.splitlines()[-1] == "stopped at test-quality .tdd/issue-12-test-quality owes a fix step"
        assert without_tier_call(fake.calls)[-1][0] == "event.sh"


def test_6100_with_the_fix_budget_unset_it_is_3_and_a_finding_still_stops_it_after_two_test_quality_steps(
        checks, monkeypatch):
    tunables = importlib.import_module("veri.tunables")
    monkeypatch.delenv("VERI_TEST_QUALITY_FIXES", raising=False)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text(WEAK)
    two = "".join(OTHERS.splitlines(keepends=True)[:2])

    code, out, err, fake = checks(ledger=LEDGER + two)

    assert (tunables.resolve("VERI_TEST_QUALITY_FIXES"), code) == ((3, None), 1), out + err
    assert out.splitlines()[-1] == "stopped at test-quality .tdd/issue-12-test-quality owes a fix step"


def test_6100_with_the_fix_budget_0_an_unfixed_weak_assertion_stops_nothing_on_a_ledger_with_no_fix_step(
        checks, monkeypatch):
    monkeypatch.setenv("VERI_TEST_QUALITY_FIXES", "0")
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text(WEAK)

    code, out, err, fake = checks()

    assert code == 0, out + err


def test_6211_a_record_of_only_not_runnable_rows_owes_no_step_and_the_later_checks_run_to_exit_0(checks, monkeypatch):
    monkeypatch.delenv("VERI_TEST_QUALITY_FIXES", raising=False)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text(
        "not-runnable | e2e/a.spec.ts::saves the form | weak-assertion: checks only that a call was made\n"
        "not-runnable | e2e/a.spec.ts::loads the form | implementation-coupled: pins the helper it calls\n")

    code, out, err, fake = checks()

    assert code == 0, out + err
    assert "stopped at test-quality" not in out
    assert [name for name in fake.names() if name in ("coupling.sh", "refactor-candidates.sh", "unwired.sh")] == [
        "coupling.sh", "refactor-candidates.sh", "unwired.sh"]
    assert out.endswith("candidates=\n")


NO_LINT = {("stop-requested.sh", None): (3, "")}
WAIT_2 = {("detach-command.sh", ("wait",)): (2, ""), **NO_LINT}
PAST = {("detach-command.sh", ("wait",)): {".tdd/lint.wait.err": "lint: still running past --total 1800\n"}}


@pytest.mark.parametrize("answers, files, section, code", [
    ({("detect-test-command.sh", ("--tier", "lint")): (3, "")}, None, "", 0),
    ({("detect-test-command.sh", ("--tier", "lint")): (2, "")}, None,
     "### Lint\n\nThe lint command could not be read: detect-test-command.sh --tier lint exited 2.\n", 0),
    (WAIT_2, PAST, "### Lint\n\n`make lint` did not finish within VERI_LINT_TIMEOUT (1800 seconds) and was stopped.\n", 0),
    (WAIT_2, None, "### Lint\n\n`make lint` could not be run: no exit code was recorded.\n", 0),
    ({**WAIT_2, ("stop-requested.sh", None): (0, "now\n")}, None, "", 1)],
    ids=["no lint line", "lint line unreadable", "past the bound", "no exit recorded", "stop requested now"])
def test_4392_a_lint_with_no_exit_code_writes_its_sentence_and_goes_on_unless_a_stop_is_now(checks, answers, files,
                                                                                            section, code):
    code_, out, err, fake = checks(answers=answers, files=files)

    assert code_ == code, out + err
    assert "event.sh" not in fake.names()
    assert (checks.wt / ".tdd" / "issue-12-lint.md").read_text() == section
    if code:
        assert out.splitlines()[-1] == "stopped at lint stop-requested.sh exit 0 now"
    if answers.get(("detect-test-command.sh", ("--tier", "lint"))):
        assert "detach-command.sh" not in fake.names()


def test_4392_a_clear_that_drops_a_stale_coupling_row_stops_it_at_coupling_for_the_conductor_s_commit(checks):
    owed = checks.wt / ".tdd" / "issue-12-refactor-owed.md"
    owed.write_text("| coupling | mutual reference: a b | not-done |\n")
    code, out, err, fake = checks(files={("refactor-owed.sh", ("clear",)): {".tdd/issue-12-refactor-owed.md": ""}})

    assert (code, out.splitlines()[-1]) == (1, "stopped at coupling refactor-owed.sh clear "
                                               ".tdd/issue-12-refactor-owed.md coupling dropped a stale row")
    assert fake.names()[-1] == "refactor-owed.sh"
    assert [c[1][:1] for c in fake.calls if c[0] == "git"] == [("merge-base",)]


@pytest.mark.parametrize("failing, inner", [
    (("git", ("merge-base",)), 128), (("detach-command.sh", ("start",)), 1), (("event.sh", None), 1),
    (("stop-requested.sh", None), 2), (("test-quality.sh", ("files",)), 2),
    (("coupling.sh", None), 2), (("refactor-owed.sh", ("clear",)), 1),
    (("coupling.sh", None), 1), (("refactor-candidates.sh", None), 2), (("unwired.sh", None), 2),
    (("unwired.sh", None), 4), (("unwired.sh", None), 127)],
    ids=["merge-base", "lint start", "lint event", "stop-requested", "test-quality files",
         "coupling", "refactor-owed clear", "coupling 1", "refactor-candidates", "unwired", "unwired 4",
         "unwired 127"])
def test_4392_an_inner_call_that_obtains_no_answer_stops_it_with_exit_2_at_that_call(checks, failing, inner):
    answers = {failing: (inner, "")}
    if failing[0] == "stop-requested.sh":
        answers[("detach-command.sh", ("wait",))] = (2, "")
    code, out, err, fake = checks(answers=answers)

    assert code == 2, out + err
    assert fake.names()[-1] == failing[0]
    assert out.splitlines()[-1].startswith("stopped at ")
    assert out.splitlines()[-1].endswith(" exit %d" % inner)


def test_4392_no_default_branch_stops_it_with_exit_2_before_any_call(checks, monkeypatch):
    monkeypatch.setattr(importlib.import_module("veri.pr_checks"), "default_branch", lambda wt: "")
    code, out, err, fake = checks()

    assert (code, fake.calls, out.splitlines()[-1]) == (2, [], "stopped at branch-base no default branch")


def test_4392_draft_pr_sub_step_1_names_pr_checks_and_every_script_of_its_ordered_list(checks):
    from pathlib import Path
    pr_checks = importlib.import_module("veri.pr_checks")
    draft = (Path(pr_checks.__file__).resolve().parents[2] / "DRAFT-PR.md").read_text()
    sub_step = draft[draft.index("\n1. Run `$S/pr-prepare.sh"):draft.index("\n2. **Mark the PR ready")]

    assert "$S/pr-checks.sh <n>" in sub_step
    calls = ["detect-test-command.sh", "detach-command.sh", "stop-requested.sh", "event.sh", "branch-suite.sh",
             "test-quality.sh", "coupling.sh", "refactor-owed.sh", "refactor-candidates.sh", "unwired.sh"]
    assert without_file_length(pr_checks.CALLS) == calls
    assert [name for name in calls if "$S/" + name not in sub_step] == []
    code, out, err, fake = checks()
    made = list(dict.fromkeys(name for name in without_file_length(fake.names()) if name != "git"))
    assert made == [name for name in calls if name not in ("stop-requested.sh", "branch-suite.sh")]


def test_4709_a_step_only_quoting_test_quality_in_its_prose_is_no_existing_test_quality_step(checks):
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text(WEAK)
    quoting = "- [ ] document tests/test_a.py::test_one and the `⟦test-quality⟧` mark ⟦criterion 2⟧\n"
    code, out, err, fake = checks(ledger=LEDGER + quoting)

    assert code == 1, out + err
    assert out.splitlines()[-1] == "stopped at test-quality .tdd/issue-12-test-quality owes a fix step"


def test_6104_the_first_of_two_redundant_findings_with_a_kept_case_stops_it_for_one_removal_step_with_the_budget_0(
        checks, monkeypatch):
    monkeypatch.setenv("VERI_TEST_QUALITY_FIXES", "0")
    source = "".join("def %s():\n    assert True\n\n\n" % case for case in ("test_two", "test_kept"))
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::test_kept | same break\n" % case
        for case in ("test_two", "test_added")))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    "tests/test_a.py::test_two")


PY_CASES = "def test_one():\n    assert True\n\n\ndef test_kept():\n    assert True\n"
JS_CASES = 'test("one", () => {});\ntest("kept", () => {});\n'


@pytest.mark.parametrize("name, finding, source, at_base, frozen", [
    ("tests/test_a.py", "tests/test_a.py::test_one | same break", PY_CASES, PY_CASES, False),
    ("tests/a.test.js", "tests/a.test.js::one | tests/a.test.js::kept | same break", JS_CASES, JS_CASES, False),
    ("tests/test_a.py", "tests/test_a.py::test_one | tests/test_a.py::test_kept | same break", PY_CASES,
     PY_CASES.replace("test_one", "test_other"), False),
    ("tests/test_a.py", "tests/test_a.py::test_one | tests/test_a.py::test_kept | same break", PY_CASES, PY_CASES, True),
    ("tests/helpers.py", "tests/helpers.py::test_one | tests/helpers.py::test_kept | same break", PY_CASES, PY_CASES,
     False)],
    ids=["no kept case", "not a pytest file", "added by the run", "frozen by the run", "not named as a pytest file"])
def test_6104_a_redundant_finding_that_does_not_qualify_stops_it_for_no_removal_step(
        checks, name, finding, source, at_base, frozen):
    (checks.wt / "tests").mkdir()
    (checks.wt / name).write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("redundant | %s\n" % finding)
    if frozen:
        (checks.wt / ".tdd" / "tests-frozen-0123456789abcdef.record").write_text(
            "%s  %s\nformat: 2\ncase: test_one\nbody: %s\ttest_one\t%s\n" % ("0" * 64, name, name, "0" * 64))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":" + name)): (0, at_base)})

    assert code == 0, out + err


@pytest.mark.parametrize("box", [" ", "x"], ids=["open", "ticked"])
def test_6104_a_ledger_already_holding_a_removal_step_stops_it_for_no_other_one(checks, box):
    source = "def test_two():\n    assert True\n\n\ndef test_kept():\n    assert True\n"
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text(
        "redundant | tests/test_a.py::test_two | tests/test_a.py::test_kept | same break\n")
    removal = ("- [%s] delete the redundant case tests/test_a.py::test_one, covered by tests/test_a.py::test_kept: "
               "same break ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n" % box)

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)},
                                  ledger=LEDGER + removal)

    assert code == 0, out + err


def test_6105_every_qualifying_redundant_finding_is_named_in_recorded_order_in_the_removal_step_stop(checks):
    source = ('import pytest\n\n\n@pytest.mark.parametrize("n", [1, 2, 3])\ndef test_x(n):\n    assert n\n\n\n'
              "def test_two():\n    assert True\n\n\ndef test_kept():\n    assert True\n")
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::%s | same break\n" % pair for pair in (
            ("test_added", "test_kept"), ("test_x[2]", "test_x[3]"), ("test_added", "test_kept"),
            ("test_two", "test_kept"), ("test_x[1]", "test_x[3]"))))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == (
        "stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
        "tests/test_a.py::test_x[2] | tests/test_a.py::test_two | tests/test_a.py::test_x[1]")


def test_6105_of_six_qualifying_redundant_findings_the_removal_step_stop_names_the_first_five_whatever_the_fix_budget(
        checks, monkeypatch):
    monkeypatch.setenv("VERI_TEST_QUALITY_FIXES", "9")
    cases = ["test_%d" % k for k in range(1, 7)]
    source = "".join("def %s():\n    assert True\n\n\n" % case for case in cases + ["test_kept"])
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::test_kept | same break\n" % case for case in cases))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    + " | ".join("tests/test_a.py::" + case for case in cases[:5]))


@pytest.mark.parametrize("pairs", [
    (("test_one", "test_kept"), ("test_two", "test_one"), ("test_three", "test_kept")),
    (("test_one", "test_two"), ("test_two", "test_kept"), ("test_three", "test_kept"))],
    ids=["its kept case is already named", "its case is the kept case of one already named"])
def test_6105_a_redundant_finding_that_would_name_a_kept_case_is_left_out_of_the_removal_step_stop(checks, pairs):
    source = "".join("def %s():\n    assert True\n\n\n" % case
                     for case in ("test_one", "test_two", "test_three", "test_kept"))
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::%s | same break\n" % pair for pair in pairs))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    "tests/test_a.py::test_one | tests/test_a.py::test_three")


def test_6105_a_parametrized_test_named_whole_and_one_of_its_instances_are_the_same_kept_case(checks):
    parametrized = '@pytest.mark.parametrize("n", [1, 2])\ndef %s(n):\n    assert n\n\n\n'
    source = ("import pytest\n\n\n" + parametrized % "test_x" + parametrized % "test_y"
              + "".join("def %s():\n    assert True\n\n\n" % case for case in ("test_one", "test_two", "test_kept")))
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::%s | same break\n" % pair for pair in (
            ("test_x[1]", "test_kept"), ("test_one", "test_x"), ("test_two", "test_y[1]"), ("test_y", "test_kept"))))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    "tests/test_a.py::test_x[1] | tests/test_a.py::test_two")


def test_6105_a_case_with_two_redundant_findings_of_different_kept_cases_is_named_once(checks):
    source = "".join("def %s():\n    assert True\n\n\n" % case for case in ("test_one", "test_kept", "test_other"))
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::test_one | tests/test_a.py::%s | same break\n" % kept
        for kept in ("test_kept", "test_other")))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    "tests/test_a.py::test_one")


@pytest.mark.parametrize("case, kept", [("test_x", "test_x[1]"), ("test_x[1]", "test_x")],
                         ids=["its case contains its kept case", "its case is contained by its kept case"])
def test_6105_a_redundant_finding_whose_case_overlaps_its_own_kept_case_is_left_out_of_the_removal_step_stop(
        checks, case, kept):
    source = ('import pytest\n\n\n@pytest.mark.parametrize("n", [1, 2])\ndef test_x(n):\n    assert n\n\n\n'
              "def test_one():\n    assert True\n\n\ndef test_kept():\n    assert True\n")
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::%s | same break\n" % pair
        for pair in ((case, kept), ("test_one", "test_kept"))))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    "tests/test_a.py::test_one")


@pytest.mark.parametrize("first, second", [("test_x", "test_x[1]"), ("test_x[1]", "test_x")],
                         ids=["named whole first", "instance first"])
def test_6105_a_redundant_finding_whose_case_overlaps_one_already_named_is_left_out_of_the_removal_step_stop(
        checks, first, second):
    source = ('import pytest\n\n\n@pytest.mark.parametrize("n", [1, 2])\ndef test_x(n):\n    assert n\n\n\n'
              "def test_one():\n    assert True\n\n\ndef test_kept():\n    assert True\n")
    (checks.wt / "tests").mkdir()
    (checks.wt / "tests" / "test_a.py").write_text(source)
    (checks.wt / ".tdd" / "issue-12-test-quality").write_text("".join(
        "redundant | tests/test_a.py::%s | tests/test_a.py::test_kept | same break\n" % case
        for case in (first, second, "test_one")))

    code, out, err, fake = checks(answers={("git", ("show", BASE + ":tests/test_a.py")): (0, source)})

    assert code == 1, out + err
    assert out.splitlines()[-1] == ("stopped at test-quality .tdd/issue-12-test-quality owes a removal step for "
                                    "tests/test_a.py::%s | tests/test_a.py::test_one" % first)


def test_6126_a_branch_checks_line_that_cannot_be_read_stops_it_with_exit_2_at_branch_checks_starting_no_command(
        checks):
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (2, "")})

    assert code == 2, out + err
    assert out.splitlines()[-1].startswith("stopped at branch-checks ")
    assert out.splitlines()[-1].endswith(" exit 2")
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:1] == ("start",)] == ["lint"]
    assert fake.names()[-1] == "detect-test-command.sh"


def test_6126_the_declared_branch_checks_command_runs_detached_between_the_lint_run_and_the_test_quality_check(checks):
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "ci\n")})

    assert code == 0, out + err
    looked_at = ("detect-test-command.sh", "detach-command.sh", "test-quality.sh")
    assert [(name, args[:2] if args[0] == "wait" else args)
            for name, args, *_ in fake.calls if name in looked_at] == [
        ("detect-test-command.sh", ("--tier", "lint")),
        ("detach-command.sh", ("start", "lint", "sh", "-c", LINT)),
        ("detach-command.sh", ("wait", "lint")),
        TIER_CALL,
        ("detach-command.sh", ("start", "branch-checks", "sh", "-c", "make audits")),
        ("detach-command.sh", ("wait", "branch-checks")),
        ("test-quality.sh", ("files", BASE))]


def test_6126_a_red_branch_checks_command_stops_it_with_exit_1_naming_the_first_fail_line_of_its_output(checks):
    first = "FAILED tests/test_audit.py::test_one - AssertionError"
    said = "collected 2 items\n  1 FAIL mid-line\n%s\nFAILED tests/test_audit.py::test_two\n2 failed\n" % first
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "ci\n"),
                                           ("detach-command.sh", ("wait", "branch-checks")): (1, "2\n")},
                                  files={("detach-command.sh", ("wait", "branch-checks")): {
                                      ".tdd/branch-checks.out": said, ".tdd/branch-checks.exit": "2\n"}})

    assert (code, out.splitlines()[-1]) == (1, "stopped at branch-checks " + first), out + err


def test_6126_a_red_branch_checks_command_with_no_fail_line_stops_it_with_exit_1_naming_the_recorded_exit_code(checks):
    said = "collected 2 items\n  1 FAIL mid-line\nmake: *** [test] Error 3\n"
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "ci\n"),
                                           ("detach-command.sh", ("wait", "branch-checks")): (1, "3\n")},
                                  files={("detach-command.sh", ("wait", "branch-checks")): {
                                      ".tdd/branch-checks.out": said, ".tdd/branch-checks.exit": "3\n"}})

    assert (code, out.splitlines()[-1]) == (1, "stopped at branch-checks exit 3"), out + err


def test_6126_under_a_local_branch_suite_a_declared_branch_checks_command_is_not_started_and_writes_no_event(checks):
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "local\n")})

    assert code == 0, out + err
    assert [c[1] for c in fake.calls if c[0] == "detach-command.sh" and "branch-checks" in c[1]] == []
    assert [c[1] for c in fake.calls if c[0] == "event.sh" and "stage=branch-checks" in c[1]] == []
    assert "test-quality.sh" in fake.names()
    assert fake.call("branch-suite.sh")[2] == str(checks.wt)


def test_6126_a_branch_suite_with_no_answer_stops_it_with_exit_2_at_branch_checks_starting_no_command(checks):
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (2, "")})

    assert code == 2, out + err
    last = out.splitlines()[-1]
    assert last.startswith("stopped at branch-checks ") and "branch-suite.sh" in last and last.endswith(" exit 2"), last
    assert [c[1] for c in fake.calls if c[0] == "detach-command.sh" and "branch-checks" in c[1]] == []
    assert [c[1] for c in fake.calls if c[0] == "event.sh" and "stage=branch-checks" in c[1]] == []


def test_6126_a_branch_checks_run_writes_its_stage_start_and_end_as_the_conductor_s_events_a_red_one_included(checks):
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "ci\n"),
                                           ("detach-command.sh", ("wait", "branch-checks")): (1, "1\n")},
                                  files={("detach-command.sh", ("wait", "branch-checks")): {
                                      ".tdd/branch-checks.out": "1 failed\n", ".tdd/branch-checks.exit": "1\n"}})

    assert code == 1, out + err
    marked = [(name, args, env) for name, args, _, env, _ in fake.calls
              if (name == "event.sh" and "stage=branch-checks" in args)
              or (name == "detach-command.sh" and args[1] == "branch-checks")]
    assert [(name, args[0]) for name, args, _ in marked] == [
        ("event.sh", "stage-start"), ("detach-command.sh", "start"), ("detach-command.sh", "wait"),
        ("event.sh", "stage-end")]
    started, ended = marked[0], marked[-1]
    fields = dict(arg.split("=", 1) for arg in ended[1][1:])
    assert started[1] == ("stage-start", "stage=branch-checks")
    assert sorted(fields) == ["secs", "stage", "status"]
    assert (fields["status"], fields["secs"].isdigit()) == ("1", True), fields
    assert [(env["VERI_ISSUE"], env["VERI_ACTOR"]) for _, _, env in (started, ended)] == [("12", "conductor")] * 2


def test_6126_a_branch_checks_wait_spanning_two_calls_writes_stage_end_secs_covering_the_whole_run(checks, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr("time.time", lambda: now[0])
    monkeypatch.setattr("time.monotonic", lambda: now[0])

    class Timed(Fake):
        def __init__(self, waited, takes):
            super().__init__(checks.wt, {("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                         ("branch-suite.sh", None): (0, "ci\n"),
                                         ("detach-command.sh", ("wait", "branch-checks")): (waited, "")})
            self.takes = takes

        def __call__(self, name, *args, **kw):
            if os.path.basename(name) == "detach-command.sh" and args[:2] == ("wait", "branch-checks"):
                now[0] += self.takes
            return super().__call__(name, *args, **kw)

    first = checks(fake=Timed(3, 600))[3]
    now[0] += 5
    code, out, err, second = checks(fake=Timed(0, 60))

    assert code == 0, out + err
    assert [arg for name, args, *_ in first.calls + second.calls if name == "event.sh" and args[0] == "stage-end"
            for arg in args if arg.startswith("secs=")] == ["secs=665"]


def test_6126_a_branch_checks_wait_that_runs_out_exits_3_and_a_second_call_only_waits_on_it_again(checks):
    declared = {("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                ("branch-suite.sh", None): (0, "ci\n")}
    (checks.wt / ".tdd" / "conductor.pid").write_text("4242\nboot 1\n")

    code, out, err, first = checks(answers={**declared, ("detach-command.sh", ("wait", "branch-checks")): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on branch-checks"), out + err
    assert (checks.wt / ".tdd" / "issue-12-pr-checks-wait").exists()

    code, out, err, second = checks(answers=declared)

    assert code == 0, out + err
    assert [c[1][:2] for c in second.calls if c[0] == "detach-command.sh"] == [("wait", "branch-checks")]
    assert [c[1][:2] for c in first.calls + second.calls
            if c[0] == "detach-command.sh" and c[1][0] == "start"] == [("start", "lint"), ("start", "branch-checks")]
    assert [c[1] for c in first.calls + second.calls
            if c[0] == "event.sh" and c[1][0] == "stage-start"] == [("stage-start", "stage=branch-checks")]
    assert not (checks.wt / ".tdd" / "issue-12-pr-checks-wait").exists()


def test_6126_a_branch_checks_wait_past_veri_branch_checks_timeout_default_1800_stops_it_with_exit_2(
        checks, monkeypatch):
    monkeypatch.setenv("VERI_BRANCH_CHECKS_TIMEOUT", "70")
    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "ci\n"),
                                           ("detach-command.sh", ("wait", "branch-checks")): (2, "")})

    assert [c[1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:2] == ("wait", "branch-checks")] == [
        ("wait", "branch-checks", "--total", "70")]
    assert code == 2, out + err
    last = out.splitlines()[-1]
    assert last.startswith("stopped at branch-checks ") and last.endswith(" exit 2"), last
    monkeypatch.delenv("VERI_BRANCH_CHECKS_TIMEOUT")
    unset = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                            ("branch-suite.sh", None): (0, "ci\n")})[3]
    assert [c[1][2:] for c in unset.calls if c[0] == "detach-command.sh" and c[1][:2] == ("wait", "branch-checks")] == [
        ("--total", "1800")]


def test_6269_an_empty_veri_branch_checks_timeout_waits_on_the_branch_checks_with_total_1800(checks, monkeypatch):
    monkeypatch.setenv("VERI_BRANCH_CHECKS_TIMEOUT", "")

    code, out, err, fake = checks(answers={("detect-test-command.sh", ("--tier", "branch checks")): (0, "make audits\n"),
                                           ("branch-suite.sh", None): (0, "ci\n")})

    assert [c[1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][:2] == ("wait", "branch-checks")] == [
        ("wait", "branch-checks", "--total", "1800")]
    assert code == 0, out + err


@pytest.mark.parametrize("reason", ["transform-rejected", "out-of-bounds", "budget-spent", "no-progress"])
def test_6234_the_first_not_done_row_of_an_owed_reason_stops_it_at_owed_refactor_before_the_lint_run(
        checks, reason):
    owed = "Duplicated Code: `src/a.py` and `src/b.py` — both parse the header"
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text(
        "not-done | uncovered | Long Function: `src/c.py` — no case reaches it\n"
        "not-done | %s | %s\n" % (reason, owed))

    code, out, err, fake = checks()

    assert (code, out.splitlines()[-1]) == (
        1, "stopped at owed-refactor .tdd/issue-12-refactor-owed.md owes a step for " + owed), out + err
    assert "detach-command.sh" not in fake.names()


def test_6235_the_owed_refactor_stop_names_the_first_three_of_four_owed_candidates_in_recorded_order(checks):
    rows = [("no-progress", "Long Function: `src/d.py` — too long to read"),
            ("budget-spent", "Duplicated Code: `src/a.py` and `src/b.py` — both parse the header"),
            ("transform-rejected", "Mysterious Name: `src/c.py` — `x` says nothing"),
            ("out-of-bounds", "Feature Envy: `src/e.py` — reads another module's fields")]
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text("".join("not-done | %s | %s\n" % row for row in rows))

    code, out, err, fake = checks()

    assert (code, out.splitlines()[-1]) == (
        1, "stopped at owed-refactor .tdd/issue-12-refactor-owed.md owes a step for "
           + " || ".join(candidate for _, candidate in rows[:3])), out + err


def test_6235_the_owed_refactor_stop_names_one_idea_once_by_its_first_row_and_still_names_the_later_ideas(
        checks, monkeypatch):
    tracked = "src/a.py\0src/b.py\0src/c.py\0src/e.py\0"
    git = importlib.import_module("veri.refactor_owed").git
    monkeypatch.setattr(git, "out", lambda *args, cwd=None, errors=None:
                        tracked if os.path.realpath(cwd or os.getcwd()) == os.path.realpath(checks.wt) else "")
    rows = [("transform-rejected", "Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"),
            ("no-progress", "Duplicated Code: `a.py` and `b.py` — both hold `parse_header`"),
            ("budget-spent", "Duplicated Code: `src/b.py` and `src/a.py` — the header is parsed twice"),
            ("out-of-bounds", "Mysterious Name: `src/c.py` — `x` says nothing"),
            ("budget-spent", "Feature Envy: `src/e.py` — reads another module's fields")]
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text("".join("not-done | %s | %s\n" % row for row in rows))

    code, out, err, fake = checks(answers={("git", ("ls-files",)): (0, tracked)})

    assert (code, out.splitlines()[-1]) == (
        1, "stopped at owed-refactor .tdd/issue-12-refactor-owed.md owes a step for "
           + " || ".join(rows[at][1] for at in (0, 3, 4))), out + err


def test_6235_the_owed_refactor_stop_leaves_out_an_idea_recorded_applied_in_other_words_and_names_another(
        checks, monkeypatch):
    tracked = "src/a.py\0src/b.py\0src/c.py\0src/e.py\0"
    git = importlib.import_module("veri.refactor_owed").git
    monkeypatch.setattr(git, "out", lambda *args, cwd=None, errors=None:
                        tracked if os.path.realpath(cwd or os.getcwd()) == os.path.realpath(checks.wt) else "")
    other = "Duplicated Code: `src/c.py` and `src/e.py` — `read_fields` is written twice"
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text(
        "applied | abc1234 | Duplicated Code: `src/a.py` and `src/b.py` — `parse_header` is written twice"
        "\trefactor: extract parse_header\n"
        "not-done | no-progress | Duplicated Code: `a.py` and `b.py` — both hold `parse_header`\n"
        "not-done | budget-spent | %s\n" % other)

    code, out, err, fake = checks(answers={("git", ("ls-files",)): (0, tracked)})

    assert (code, out.splitlines()[-1]) == (
        1, "stopped at owed-refactor .tdd/issue-12-refactor-owed.md owes a step for " + other), out + err


def test_6400_the_owed_refactor_stop_names_one_candidate_for_three_wordings_of_one_idea_and_still_names_another_smell(
        checks, monkeypatch):
    tracked = "skills/tdd/scripts/veri/comment.py\0"
    git = importlib.import_module("veri.refactor_owed").git
    monkeypatch.setattr(git, "out", lambda *args, cwd=None, errors=None:
                        tracked if os.path.realpath(cwd or os.getcwd()) == os.path.realpath(checks.wt) else "")
    head = "Long Parameter List: Introduce Parameter Object — "
    where = " in `skills/tdd/scripts/veri/comment.py`"
    rows = [head + "`queue(top, issue, kind, body, taken)` takes 5 parameters; pass a `Comment`.",
            head + "`queue`" + where + " takes 5 parameters.",
            head + "`queue(top, issue, kind, body, taken, head)`" + where + " now takes 6 parameters.",
            "Mysterious Name: `queue`" + where + " says nothing of what it queues."]
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text(
        "".join("not-done | transform-rejected | %s\n" % row for row in rows))

    code, out, err, fake = checks()

    assert (code, out.splitlines()[-1]) == (
        1, "stopped at owed-refactor .tdd/issue-12-refactor-owed.md owes a step for "
           + " || ".join((rows[0], rows[3]))), out + err


def test_6234_not_done_rows_of_other_reasons_only_make_no_owed_refactor_stop_and_the_lint_run_starts(checks):
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text("".join(
        "not-done | %s | Long Function: `src/%s.py` — too long to read\n" % (reason, reason)
        for reason in ("uncovered", "no-predicate", "coupling", "testability")))

    code, out, err, fake = checks()

    assert code == 0, out + err
    assert "stopped at owed-refactor" not in out
    assert ("detach-command.sh", ("start", "lint", "sh", "-c", LINT)) in without_tier_call(fake.calls)


def test_6234_a_refactor_run_with_a_transform_rejected_row_makes_no_owed_refactor_stop_and_the_lint_run_starts(checks):
    (checks.wt / ".tdd" / "issue-12-spec.md").write_text("# Spec\n\n## Refactor\n\nRun kind: refactor.\n")
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text(
        "not-done | transform-rejected | Long Function: `src/a.py` — too long to read\n")

    code, out, err, fake = checks()

    assert code == 0, out + err
    assert "stopped at owed-refactor" not in out
    assert ("detach-command.sh", ("start", "lint", "sh", "-c", LINT)) in without_tier_call(fake.calls)


@pytest.mark.parametrize("box", [" ", "x"], ids=["open", "ticked"])
def test_6234_a_ledger_holding_an_owed_refactor_step_makes_no_owed_refactor_stop_and_the_lint_run_starts(checks, box):
    (checks.wt / ".tdd" / "issue-12-refactor-owed.md").write_text(
        "not-done | transform-rejected | Long Function: `src/a.py` — too long to read\n")
    step = "- [%s] shorten the long function in src/a.py ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧\n" % box

    code, out, err, fake = checks(ledger=LEDGER + step)

    assert code == 0, out + err
    assert "stopped at owed-refactor" not in out
    assert ("detach-command.sh", ("start", "lint", "sh", "-c", LINT)) in without_tier_call(fake.calls)
