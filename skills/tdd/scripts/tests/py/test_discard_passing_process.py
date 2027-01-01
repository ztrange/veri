"""Cases for discard-passing.sh that start the real entry point over a real repository."""
import json
import subprocess

import pytest

import early_code
import repo_builder
import stub_script
from conftest import SCRIPTS

STEP = "a widget is blue ⟦criterion 1⟧"
KEPT = "def test_kept():\r\n    assert True  \r\n\r\n\r\ndef test_also_kept():\n    assert 1"
ADDED = "\n\n\ndef test_added():\n    assert True\n"


@pytest.fixture
def run_tree(tmp_path):
    repo = repo_builder.new_repo(tmp_path / "repo")
    repo_builder.git(repo, "config", "user.name", "veri")
    repo_builder.git(repo, "config", "user.email", "veri@example.test")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_widget.py").write_bytes(KEPT.encode())
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n" % STEP)
    repo_builder.commit_all(repo, "base")
    (repo / ".tdd" / "verdict-pin.exit").write_text("0\n")
    (repo / ".tdd" / "verify-pin.reason").write_text("the widget is blue\n")
    (repo / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n1\n" % STEP)
    return repo


def changed_outside_run_state(repo):
    return repo_builder.git(repo, "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude).tdd")


@pytest.mark.process("git")
@pytest.mark.parametrize("path, staged", [
    ("tests/test_new.py", False),
    ("tests/deeper/test_new.py", True),
    ("tests/test_widget.py", False),
    ("tests/test_widget.py", True),
], ids=["new-file", "staged-new-file", "added-case", "staged-added-case"])
def test_6739_discard_passing_puts_every_changed_test_file_back_as_head_holds_it(run_tree, path, staged):
    changed = run_tree / path
    held = changed.read_bytes() if changed.exists() else None
    changed.parent.mkdir(exist_ok=True)
    changed.write_bytes((held or b"") + ADDED.encode())
    if staged:
        repo_builder.git(run_tree, "add", path)

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (changed.read_bytes() if changed.exists() else None) == held
    assert changed_outside_run_state(run_tree) == ""


@pytest.mark.process("git")
@pytest.mark.parametrize("still_added", [True, False], ids=["holds-the-added-test", "already-removed"])
def test_6739_discard_passing_ticks_the_open_step_retired_with_the_verifiers_first_reason_line(run_tree, still_added):
    base = repo_builder.git(run_tree, "rev-parse", "HEAD")
    if still_added:
        (run_tree / "tests" / "test_new.py").write_bytes(ADDED.encode())
    (run_tree / ".tdd" / "verify-pin.reason").write_text("\nthe widget is blue\na second line\n")

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (run_tree / ".tdd" / "issue-12.md").read_text() == (
        "# Plan for #12\n\n- [x] %s ⟂ retired already holds\n" % STEP)
    events = (run_tree / ".tdd" / "events.jsonl").read_text().splitlines()
    retired = [event for event in map(json.loads, events) if event["event"] == "already-holds-step"]
    assert [event["reason"] for event in retired] == ["the widget is blue"]
    assert repo_builder.git(run_tree, "diff", "--name-only", base, "HEAD", "--") == ".tdd/issue-12.md"
    assert repo_builder.git(run_tree, "status", "--porcelain", "--", ".tdd/issue-12.md") == ""


@pytest.mark.process("git")
def test_6739_discard_passing_gives_the_switched_off_reason_when_verify_pin_was_skipped(run_tree):
    (run_tree / ".tdd" / "verdict-pin.exit").write_text("skipped\n")
    (run_tree / ".tdd" / "verify-pin.reason").write_text("an earlier step's reason\n")

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (run_tree / ".tdd" / "issue-12.md").read_text() == (
        "# Plan for #12\n\n- [x] %s ⟂ retired already holds\n" % STEP)
    events = (run_tree / ".tdd" / "events.jsonl").read_text().splitlines()
    retired = [event for event in map(json.loads, events) if event["event"] == "already-holds-step"]
    assert [event["reason"] for event in retired] == ["verify-pin SKIPPED (switched off)"]


@pytest.mark.process("git")
def test_6739_discard_passing_commits_the_ticked_ledger_alone_and_not_as_a_pin(run_tree):
    base = repo_builder.git(run_tree, "rev-parse", "HEAD")
    (run_tree / "tests" / "test_new.py").write_bytes(ADDED.encode())
    (run_tree / ".tdd" / "staged.txt").write_text("not part of the tick\n")
    repo_builder.git(run_tree, "add", "-f", ".tdd/staged.txt")

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert repo_builder.git(run_tree, "rev-list", "--count", base + "..HEAD") == "1"
    assert repo_builder.git(run_tree, "diff", "--name-only", base, "HEAD") == ".tdd/issue-12.md"
    assert repo_builder.git(run_tree, "diff", "--name-only", "HEAD", "--", ".tdd/issue-12.md") == ""
    assert not repo_builder.git(run_tree, "log", "-1", "--format=%s").startswith("test: pin")


@pytest.mark.process("git")
def test_6739_discard_passing_refuses_a_changed_path_that_is_no_test_file(run_tree):
    added = run_tree / "tests" / "test_new.py"
    added.write_bytes(ADDED.encode())
    (run_tree / "src").mkdir()
    (run_tree / "src" / "widget.py").write_text("BLUE = True\n")
    head = repo_builder.git(run_tree, "rev-parse", "HEAD")
    tree = changed_outside_run_state(run_tree)
    ledger = (run_tree / ".tdd" / "issue-12.md").read_bytes()

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 1, ran.stdout + ran.stderr
    assert "src/widget.py" in ran.stdout + ran.stderr
    assert changed_outside_run_state(run_tree) == tree
    assert added.read_bytes() == ADDED.encode()
    assert (run_tree / "src" / "widget.py").read_text() == "BLUE = True\n"
    assert (run_tree / ".tdd" / "issue-12.md").read_bytes() == ledger
    assert repo_builder.git(run_tree, "rev-parse", "HEAD") == head


@pytest.mark.process("git")
@pytest.mark.parametrize("verdict", ["1\n", "2\n", None], ids=["rejected", "no-answer", "missing"])
def test_6739_discard_passing_discards_nothing_before_verify_pin_has_judged_the_test(run_tree, verdict):
    record = run_tree / ".tdd" / "verdict-pin.exit"
    if verdict is None:
        record.unlink()
    else:
        record.write_text(verdict)
    added = run_tree / "tests" / "test_new.py"
    added.write_bytes(ADDED.encode())
    head = repo_builder.git(run_tree, "rev-parse", "HEAD")
    tree = changed_outside_run_state(run_tree)
    ledger = (run_tree / ".tdd" / "issue-12.md").read_bytes()

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 2, ran.stdout + ran.stderr
    assert changed_outside_run_state(run_tree) == tree
    assert added.read_bytes() == ADDED.encode()
    assert (run_tree / ".tdd" / "issue-12.md").read_bytes() == ledger
    assert repo_builder.git(run_tree, "rev-parse", "HEAD") == head


@pytest.mark.process("git")
@pytest.mark.parametrize("record_text", [
    "a widget is red ⟦criterion 2⟧\ntests/test_new.py::test_added\n1\n",
    None,
], ids=["another-step", "missing"])
def test_6739_discard_passing_discards_nothing_without_the_open_steps_fails_at_base_record(run_tree, record_text):
    record = run_tree / ".tdd" / "fails-at-base.record"
    if record_text is None:
        record.unlink()
    else:
        record.write_text(record_text)
    added = run_tree / "tests" / "test_new.py"
    added.write_bytes(ADDED.encode())
    head = repo_builder.git(run_tree, "rev-parse", "HEAD")
    tree = changed_outside_run_state(run_tree)
    ledger = (run_tree / ".tdd" / "issue-12.md").read_bytes()

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 2, ran.stdout + ran.stderr
    assert changed_outside_run_state(run_tree) == tree
    assert added.read_bytes() == ADDED.encode()
    assert (run_tree / ".tdd" / "issue-12.md").read_bytes() == ledger
    assert repo_builder.git(run_tree, "rev-parse", "HEAD") == head


@pytest.mark.process("git")
def test_6739_discard_passing_names_the_discarded_test_before_putting_a_test_file_back(run_tree):
    changed = run_tree / "tests" / "test_widget.py"
    changed.write_bytes((KEPT + ADDED).encode())
    (run_tree / ".git" / "index.lock").write_bytes(b"")

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode != 0, ran.stdout + ran.stderr
    assert changed.read_bytes() == (KEPT + ADDED).encode()
    discarded = run_tree / ".tdd" / "issue-12-discarded"
    assert discarded.exists(), ran.stdout + ran.stderr
    assert discarded.read_text() == "%s\ntests/test_new.py::test_added\n1\n" % STEP


@pytest.mark.process("git")
@pytest.mark.parametrize("verdict, marks, added_marks", [
    ("0", " ⟦criterion 1⟧", " ⟦added⟧ ⟦criterion 1⟧"),
    ("skipped", "", " ⟦added⟧"),
], ids=["passed-pin-tagged-step", "skipped-pin-unmarked-step"])
def test_6741_discard_passing_inserts_one_early_code_step_before_the_open_step_of_a_case_that_fails_at_base(
        run_tree, verdict, marks, added_marks):
    step = "a widget is blue" + marks
    plan = run_tree / ".tdd" / "issue-12.md"
    plan.write_text("# Plan for #12\n\n- [ ] %s\n" % step)
    (run_tree / ".tdd" / "verdict-pin.exit").write_text(verdict + "\n")
    (run_tree / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n0\n" % step)
    added = run_tree / "tests" / "test_new.py"
    added.write_bytes(ADDED.encode())

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "early-code step inserted" in ran.stdout.splitlines(), ran.stdout + ran.stderr
    assert not added.exists()
    lines = plan.read_text().splitlines()
    assert lines[:2] + lines[3:] == ["# Plan for #12", "", "- [ ] " + step]
    inserted, mark, after = lines[2].partition(" ⟦early-code⟧ ⟦diff-checked⟧")
    assert (mark != "", after) == (True, added_marks), lines[2]
    assert inserted.startswith("- [ ] ")
    assert "a\N{NO-BREAK SPACE}widget is blue" in inserted
    assert "⟦" not in inserted


@pytest.mark.process("git")
def test_6741_discard_passing_retires_the_open_step_and_inserts_none_when_fails_at_base_gave_no_answer(run_tree):
    (run_tree / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n2\n" % STEP)
    added = run_tree / "tests" / "test_new.py"
    added.write_bytes(ADDED.encode())

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert (run_tree / ".tdd" / "issue-12.md").read_text() == (
        "# Plan for #12\n\n- [x] %s ⟂ retired already holds\n" % STEP)
    assert "early-code step inserted" not in ran.stdout.splitlines()
    assert not added.exists()


@pytest.mark.process("git")
def test_6741_discard_passing_commits_the_inserted_step_and_its_added_record_alone_as_a_plan_commit(run_tree):
    (run_tree / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n0\n" % STEP)
    base = repo_builder.git(run_tree, "rev-parse", "HEAD")
    (run_tree / "tests" / "test_new.py").write_bytes(ADDED.encode())
    (run_tree / ".tdd" / "staged.txt").write_text("not part of the insertion\n")
    repo_builder.git(run_tree, "add", "-f", ".tdd/staged.txt")

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert repo_builder.git(run_tree, "rev-list", "--count", base + "..HEAD") == "1"
    subject = repo_builder.git(run_tree, "log", "-1", "--format=%s")
    assert subject.startswith("plan:") and not subject.startswith(("plan: scope", "plan: rewrite")), subject
    paths = [".tdd/issue-12-added.md", ".tdd/issue-12.md"]
    assert repo_builder.git(run_tree, "diff", "--name-only", base, "HEAD").splitlines() == paths
    assert repo_builder.git(run_tree, "status", "--porcelain", "--", *paths) == ""


@pytest.mark.process("git")
def test_6741_discard_passing_inserts_no_second_early_code_step_when_the_ledger_holds_a_ticked_one(run_tree):
    ticked = "- [x] %s ⟦added⟧ ⟦criterion 1⟧" % early_code.step(STEP)
    plan = run_tree / ".tdd" / "issue-12.md"
    plan.write_text("# Plan for #12\n\n%s\n- [ ] %s\n" % (ticked, STEP))
    (run_tree / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n0\n" % STEP)
    added = run_tree / "tests" / "test_new.py"
    added.write_bytes(ADDED.encode())

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert plan.read_text() == "# Plan for #12\n\n%s\n- [x] %s ⟂ retired already holds\n" % (ticked, STEP)
    assert not added.exists()


@pytest.mark.process("git")
def test_6741_discard_passing_inserts_an_early_code_step_when_the_ledgers_only_one_was_made_for_another_step(run_tree):
    other = "a widget is blue and round ⟦criterion 1⟧"
    held = ("- [x] delete the code written ahead of its test: a\N{NO-BREAK SPACE}widget is blue and round"
            " ⟦early-code⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n- [x] %s\n" % other)
    plan = run_tree / ".tdd" / "issue-12.md"
    plan.write_text("# Plan for #12\n\n%s- [ ] %s\n" % (held, STEP))
    (run_tree / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n0\n" % STEP)
    (run_tree / "tests" / "test_new.py").write_bytes(ADDED.encode())

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    inserted = ("- [ ] delete the code written ahead of its test: a\N{NO-BREAK SPACE}widget is blue"
                " ⟦early-code⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 1⟧\n")
    assert plan.read_text() == "# Plan for #12\n\n%s%s- [ ] %s\n" % (held, inserted, STEP)


@pytest.mark.process("git")
@pytest.mark.parametrize("refused", [False, True], ids=["commit-succeeds", "commit-refused"])
def test_6741_discard_passing_removes_the_discarded_record_before_it_commits_the_inserted_step(run_tree, refused):
    (run_tree / ".tdd" / "fails-at-base.record").write_text("%s\ntests/test_new.py::test_added\n0\n" % STEP)
    (run_tree / "tests" / "test_new.py").write_bytes(ADDED.encode())
    hook = run_tree / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    stub_script.write_stub(hook,
                           "if [ -e .tdd/issue-12-discarded ]; then echo held; else echo gone; fi > .tdd/seen-at-commit\n"
                           "exit %d\n" % refused)
    repo_builder.git(run_tree, "config", "core.hooksPath", str(hook.parent))

    ran = subprocess.run([str(SCRIPTS / "discard-passing.sh"), "12"], cwd=run_tree, capture_output=True, text=True)

    assert (ran.returncode != 0) == refused, ran.stdout + ran.stderr
    assert (run_tree / ".tdd" / "seen-at-commit").read_text() == "gone\n"
    assert not (run_tree / ".tdd" / "issue-12-discarded").exists()
