"""A ⟦retire-pins⟧ step's deletion, judged on a real repository: which cases Surround added is read from its commits."""
import importlib
import json
import os
import subprocess

import pytest

from repo_builder import git, new_repo
from stub_script import write_stub

SURROUND = "surround `src/reader.py` `read` through `bin/read` ⟦phases: seam,surround⟧"
SURROUNDED = SURROUND + " ⟂ seam done ⟂ surround done"
REPLACEMENT = "the component reads a line ⟦replacement⟧"
RETIRE = "delete the pins of `read` ⟦retire-pins⟧ ⟦diff-checked⟧"


def _case(name):
    return "def %s():\n    pass\n" % name


@pytest.mark.process("a real git repository whose history names the Surround commits, and a stub claude that records"
                     " any start")
def test_6323_a_retire_pins_step_deleting_exactly_what_surround_added_passes_the_diff_gate_and_check_earlier(
        tmp_path, run_cli):
    verify = importlib.import_module("veri.verify")
    tests_frozen = importlib.import_module("veri.tests_frozen")
    repo = tmp_path / "repo"
    new_repo(repo, branch="tdd/12-retire")
    (repo / "tests").mkdir()
    (repo / ".tdd").mkdir()

    def git(*args):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(surround, replacement_box):
        (repo / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n- [%s] %s\n- [ ] %s\n" % (
            surround, replacement_box, REPLACEMENT, RETIRE))
        git("add", "-A")
        git("commit", "-q", "-m", "c")
        return git("rev-parse", "HEAD")

    (repo / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (repo / "tests" / "test_old.py").write_text(_case("test_old"))
    branch_base = commit(SURROUND, " ")

    (repo / "tests" / "test_pins.py").write_text(_case("test_pins_reader"))
    (repo / "tests" / "test_old.py").write_text(_case("test_old") + "\n\n" + _case("test_pin_beside_old"))
    commit(SURROUNDED, " ")

    (repo / "tests" / "test_component.py").write_text(_case("test_component_reads"))
    env = {"HOME": str(tmp_path), "VERI_ISSUE": "12"}
    recorded, _, record_err = run_cli(tests_frozen, ["record", "--step", REPLACEMENT, "tests/test_component.py"],
                                      env=env, cwd=repo)
    assert recorded == 0, record_err
    step_base = commit(SURROUNDED, "x")

    (repo / "tests" / "test_pins.py").unlink()
    (repo / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUNDED, "x")

    started = tmp_path / "started"
    claude = write_stub(tmp_path / "claude-record",
                        'echo started >> "%s"\nprintf \'VERDICT: PASS\\nREASON: fine.\'\n' % started)
    (tmp_path / "spec.md").write_text("the behavior spec\n")

    code, out, err = run_cli(
        verify, ["--step", RETIRE, "--fast-cmd", "make unit", "--branch-base", branch_base, "diff",
                 str(tmp_path / "spec.md"), step_base],
        env={**env, "CLAUDE_BIN": str(claude), "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01"}, cwd=repo)
    frozen_code, frozen_out, frozen_err = run_cli(
        tests_frozen, ["check-earlier", ".tdd/issue-12.md", "--step", RETIRE], env=env, cwd=repo)

    assert (code, "deleted test cases" in out, started.exists(), frozen_code, frozen_out) == (
        0, False, True, 0, ""), (out, err, frozen_err)


@pytest.mark.parametrize("skip", [None, "diff"])
@pytest.mark.parametrize("kept, named", [
    ({"tests/test_pins.py": _case("test_pins_reader"), "tests/test_old.py": _case("test_old")},
     "tests/test_pins.py"),
    ({"tests/test_old.py": _case("test_old") + "\n\n" + _case("test_pin_beside_old")}, "test_pin_beside_old"),
], ids=["whole-file-left", "case-left-in-earlier-file"])
@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_leaves_a_pin_before_any_verdict_diff(
        tmp_path, run_cli, monkeypatch, kept, named, skip):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader"))
    (wt / "tests" / "test_old.py").write_text(_case("test_old") + "\n\n" + _case("test_pin_beside_old"))
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    if skip:
        (wt / ".tdd" / "issue-12-skip-verify").write_text(skip + "\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").unlink()
    for path, text in kept.items():
        (wt / path).write_text(text)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete the pins")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, reason.exists() and named in reason.read_text(), rejected.exists()) == (
        1, ["develop-diff"], True, True), (out, err)
    assert json.loads(rejected.read_text())["step"] == RETIRE


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_moved_a_pin_to_another_file(tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_shared_name"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader") + "\n\n" + _case("test_shared_name"))
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").unlink()
    (wt / "tests" / "test_moved.py").write_text(_case("test_pins_reader"))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "move a pin")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "test_pins_reader" in text, "tests/test_moved.py" in text, "test_shared_name" in text,
            rejected.exists()) == (1, ["develop-diff"], True, True, False, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_renamed_a_pin_keeping_its_body(tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text("def test_pins_reader():\n    assert 'read' == 'read'\n")
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").write_text(
        "def test_renamed_pin():\n    assert 'read' == 'read'\n\n\ndef test_unrelated():\n    assert 'other'\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rename a pin")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "tests/test_pins.py::test_renamed_pin" in text, "test_unrelated" in text,
            rejected.exists()) == (1, ["develop-diff"], True, False, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_renamed_and_moved_a_pin_keeping_its_body(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text("def test_pins_reader():\n    assert 'read' == 'read'\n")
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").unlink()
    (wt / "tests" / "test_moved.py").write_text(
        "def test_renamed_pin():\n    assert 'read' == 'read'\n\n\ndef test_unrelated():\n    assert 'other'\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rename and move a pin")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "tests/test_moved.py::test_renamed_pin" in text, "test_unrelated" in text,
            rejected.exists()) == (1, ["develop-diff"], True, False, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_renamed_a_pin_to_a_name_another_file_had(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_shared_name"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text("def test_pins_reader():\n    assert 'read' == 'read'\n")
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").write_text("def test_shared_name():\n    assert 'read' == 'read'\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rename a pin")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "tests/test_pins.py::test_shared_name" in text, "tests/test_old.py" in text,
            rejected.exists()) == (1, ["develop-diff"], True, False, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_left_an_added_test_file_with_no_case(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_bare.py").write_text("LINE = 'read'\n")
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text("LINE = 'read'\n\n\n" + _case("test_pins_reader"))
    (wt / "tests" / "test_bare.py").write_text("LINE = 'read'\n\n\n" + _case("test_pin_in_bare"))
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").write_text("LINE = 'read'\n")
    (wt / "tests" / "test_bare.py").write_text("LINE = 'read'\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete every pinned case")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "tests/test_pins.py" in text, "tests/test_bare.py" in text,
            rejected.exists()) == (1, ["develop-diff"], True, False, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_removed_a_case_surround_did_not_add(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, replacement_box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] %s\n- [%s] %s\n- [ ] %s\n" % (
            surround, replacement_box, REPLACEMENT, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    moving = "def test_moves_away():\n    assert 'moved'\n"
    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_earlier.py").write_text("def test_base_case():\n    assert 'base'\n\n\n" + moving)
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader"))
    commit(SURROUNDED, " ")
    (wt / "tests" / "test_component.py").write_text("def test_component_reads():\n    assert 'component'\n")
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").unlink()
    (wt / "tests" / "test_component.py").unlink()
    (wt / "tests" / "test_earlier.py").unlink()
    (wt / "tests" / "test_elsewhere.py").write_text(moving)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete more than the pins")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "test_base_case" in text, "test_component_reads" in text, "test_moves_away" in text,
            rejected.exists()) == (1, ["develop-diff"], True, True, False, True), (text, out, err)


TWIN = "def test_twin():\n    assert 'base'\n"


@pytest.mark.parametrize("removed, arrived, candidates", [
    ({"tests/test_a.py": TWIN, "tests/test_b.py": TWIN}, TWIN,
     ["tests/test_a.py::test_twin", "tests/test_b.py::test_twin"]),
    ({"tests/test_a.py": TWIN}, "def test_twin():\n    assert 'something else'\n", ["tests/test_a.py::test_twin"]),
], ids=["two-removed-one-arrives", "name-arrives-with-another-body"])
@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_diff_step_rejects_a_retire_pins_step_that_removed_a_case_whose_name_alone_arrives_elsewhere(
        tmp_path, run_cli, monkeypatch, removed, arrived, candidates):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    for path, text in removed.items():
        (wt / path).write_text(text)
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader"))
    commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "SUITE: make unit 1 passed\n" if base == "extract-result.sh" else ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / "tests" / "test_pins.py").unlink()
    for path in removed:
        (wt / path).unlink()
    (wt / "tests" / "test_c.py").write_text(arrived)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete more than the pins")
    (wt / ".tdd" / "develop-diff.out").write_text("SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, sum(case in text for case in candidates), rejected.exists()) == (
        1, ["develop-diff"], 1, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_a_revise_leaf_that_leaves_a_pin_or_removes_another_case_spends_its_attempt_with_no_verifier(
        tmp_path, run_cli, monkeypatch):
    revise = importlib.import_module("veri.revise")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader"))
    step_base = commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    reason = wt / ".tdd" / "verify-diff.reason"
    reason.write_text("VERDICT: REJECT\nthe pins are still there\n")
    (wt / ".tdd" / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": RETIRE,
         "values": {"step_base": step_base, "leaf": "develop-diff"}}))

    run_script = fused.run_script
    launched, running = [], {"revise-diff-1"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "OUTCOME: REWRITTEN\n" if base == "extract-result.sh" else ""
        codes = {"stop-requested.sh": 3, "diff-leaf-deviation.sh": 3, "same-reject.sh": 1}
        return codes.get(base, 0), out, ""

    def leaf_commits(k):
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "--allow-empty", "-m", "revise %d" % k)
        (wt / ".tdd" / ("revise-diff-%d.out" % k)).write_text("OUTCOME: REWRITTEN\nSUITE: make unit 1 passed\n")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(revise, ["12", "diff"], cwd=tmp_path)
    assert (first, launched) == (3, ["revise-diff-1"]), first_err

    leaf_commits(1)
    running.clear()
    running.update({"revise-diff-2", "verdict-diff"})
    code, out, err = run_cli(revise, ["12", "diff"], cwd=tmp_path)

    assert (code, launched, "tests/test_pins.py" in reason.read_text()) == (
        3, ["revise-diff-1", "revise-diff-2"], True), (reason.read_text(), out, err)

    (wt / "tests" / "test_pins.py").unlink()
    (wt / "tests" / "test_old.py").unlink()
    leaf_commits(2)
    running.discard("revise-diff-2")
    code, out, err = run_cli(revise, ["12", "diff"], cwd=tmp_path)

    assert (code, launched, "tests/test_old.py::test_old" in reason.read_text()) == (
        1, ["revise-diff-1", "revise-diff-2"], True), (reason.read_text(), out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6323_a_revise_leaf_that_deletes_exactly_the_pins_goes_on_to_its_verdict_diff(tmp_path, run_cli, monkeypatch):
    revise = importlib.import_module("veri.revise")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    branch_base = commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader"))
    (wt / "tests" / "test_old.py").write_text(_case("test_old") + "\n\n" + _case("test_pin_beside_old"))
    step_base = commit(SURROUNDED, "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")
    reason = wt / ".tdd" / "verify-diff.reason"
    reason.write_text("VERDICT: REJECT\nthe pins are still there\n")
    (wt / ".tdd" / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": RETIRE,
         "values": {"step_base": step_base, "leaf": "develop-diff"}}))

    run_script = fused.run_script
    launched, running = [], {"revise-diff-1"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        out = "OUTCOME: REWRITTEN\n" if base == "extract-result.sh" else ""
        codes = {"stop-requested.sh": 3, "diff-leaf-deviation.sh": 3}
        return codes.get(base, 0), out, ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(revise, ["12", "diff"], cwd=tmp_path)
    assert (first, launched) == (3, ["revise-diff-1"]), first_err

    (wt / "tests" / "test_pins.py").unlink()
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "revise 1")
    (wt / ".tdd" / "revise-diff-1.out").write_text("OUTCOME: REWRITTEN\nSUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")
    code, out, err = run_cli(revise, ["12", "diff"], cwd=tmp_path)

    assert (code, launched, reason.read_text()) == (
        3, ["revise-diff-1", "verdict-diff"], "VERDICT: REJECT\nthe pins are still there\n"), (out, err)


@pytest.mark.process("a real git repository whose history names the Surround and migrate commits")
def test_6574_diff_step_rejects_a_retire_pins_step_that_keeps_more_pins_than_it_reports_breaks(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = tmp_path / ".tdd" / "wt" / "12"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()
    migrate = "move the callers ⟦phases: migrate, contract-b⟧"

    def commit(surround, surround_box, migrate_box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [%s] %s\n- [ ] %s\n" % (
            surround_box, surround, migrate_box, migrate, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    (wt / "app.py").write_text("one = read(a)\n")
    (wt / "view.py").write_text("two = read(b)\n")
    branch_base = commit(SURROUND, " ", " ")
    (wt / "tests" / "test_pins.py").write_text(_case("test_pins_reader") + "\n\n" + _case("test_pins_writer"))
    commit(SURROUNDED, "x", " ")
    (wt / "app.py").write_text("one = strip(a)\n")
    (wt / "view.py").write_text("two = None\n")
    commit(SURROUNDED, "x", "x")
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, running = [], {"develop-diff"}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "git":
            return run_script(name, *args, **kw)
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh":
            return 3 if args[0] in running else 0, "", ""
        if base == "detach-command.sh" and args[0] == "wait":
            return 3, "", ""
        if base == "extract-result.sh":
            return 0, "SUITE: make unit 1 passed\n", ""
        return 3 if base in ("stop-requested.sh", "diff-leaf-deviation.sh") else 0, "", ""

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    monkeypatch.setattr(fused, "run_script", scripts)
    first, _, first_err = run_cli(diff_step, ["12"], cwd=wt)
    assert (first, launched) == (3, ["develop-diff"]), first_err

    (wt / ".tdd" / "develop-diff.out").write_text(
        "KEPT_PIN: tests/test_pins.py::test_pins_reader\n"
        "KEPT_PIN: tests/test_pins.py::test_pins_writer\n"
        "CALLER_BREAK: app.py | strip(a) | strip(z)\n"
        "CALLER_BREAK: view.py | none\n"
        "SUITE: make unit 1 passed\n")
    running.clear()
    running.add("verdict-diff")

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = wt / ".tdd" / "issue-12-diff-step-rejected-wait"
    assert (code, launched, "tests/test_pins.py::test_pins_reader" in text,
            "tests/test_pins.py::test_pins_writer" in text,
            rejected.exists()) == (1, ["develop-diff"], True, True, True), (text, out, err)


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("path, name, source", [
    pytest.param("tests/test_pins.py", "test_pins_reader", "async " + _case("test_pins_reader"), id="async-def"),
    pytest.param("tests/pins.test.ts", "pins reader %s",
                 "it.each([1, 2])('pins reader %s', (n) => {\n  expect(n).toBe(n)\n})\n", id="it-each"),
])
def test_6574_a_kept_pin_line_naming_a_deleted_pin_is_rejected(
        tmp_path, monkeypatch, path, name, source):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / path).write_text(source)
    step_base = commit(SURROUNDED, "x")
    (wt / path).unlink()
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete the pins")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {(path, name)})

    assert (reason or "").startswith("REJECT:") and "%s::%s" % (path, name) in reason, reason


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("path, name, source, rewritten", [
    pytest.param("tests/test_pins.py", "test_pins_reader", "async def test_pins_reader():\n    assert read(1) == 1\n",
                 "async def test_pins_reader():\n    pass\n", id="async-def"),
    pytest.param("tests/pins.test.ts", "pins reader %s",
                 "it.each([1, 2])('pins reader %s', (n) => {\n  expect(read(n)).toBe(n)\n})\n",
                 "it.each([1, 2])('pins reader %s', (n) => {\n  expect(n).toBe(n)\n})\n", id="it-each"),
])
def test_6574_a_kept_pin_with_a_rewritten_body_is_rejected(tmp_path, monkeypatch, path, name, source, rewritten):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / path).write_text(source)
    step_base = commit(SURROUNDED, "x")
    (wt / path).write_text(rewritten)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rewrite the kept pin")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {(path, name)})

    assert (reason or "").startswith("REJECT:") and "%s::%s" % (path, name) in reason, reason


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("path, call", [
    pytest.param("tests/pins.test.ts", "it", id="ts-it"),
    pytest.param("tests/pins.test.js", "test", id="js-test"),
])
def test_6574_a_rewritten_kept_pin_with_its_title_on_the_line_after_the_call_is_rejected(
        tmp_path, monkeypatch, path, call):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    def write_pin(value):
        (wt / path).write_text(
            "%s(\n  'pins reader',\n  () => {\n    expect(%s).toBe(1)\n  },\n)\n" % (call, value))

    commit(SURROUND, " ")
    write_pin("read(1)")
    step_base = commit(SURROUNDED, "x")
    write_pin("1")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rewrite the kept pin")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {(path, "pins reader")})

    assert (reason or "").startswith("REJECT:") and "%s::pins reader" % path in reason, reason


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("path, name, source", [
    pytest.param("tests/test_pins.py", "test_pins_reader",
                 "def test_pins_reader(\n    tmp_path,\n):\n    assert read(1) == 1\n", id="def-parameters-on-lines"),
    pytest.param("tests/test_pins.py", "test_pins_reader",
                 "async def test_pins_reader(\n    tmp_path,\n):\n    assert read(1) == 1\n",
                 id="async-def-parameters-on-lines"),
    pytest.param("tests/pins_test.go", "TestPinsReader",
                 "func TestPinsReader(\n\tt *testing.T,\n) {\n\tif read(1) != 1 {\n\t\tt.Fail()\n\t}\n}\n",
                 id="go-parameters-on-lines"),
    pytest.param("tests/pins.test.ts", "pins reader",
                 "it('pins reader', () =>\n{\n  expect(read(1)).toBe(1)\n})\n", id="it-brace-on-next-line"),
    pytest.param("tests/test_pins.py", "test_pins_reader",
                 "class TestFirst:\n    def test_pins_reader(self):\n        assert read(1) == 1\n\n\n"
                 "class TestSecond:\n    def test_pins_reader(self):\n        assert read(2) == 2\n",
                 id="first-of-two-classes"),
])
def test_6574_a_kept_pin_rewritten_where_the_line_reader_misses_its_body_is_rejected(
        tmp_path, monkeypatch, path, name, source):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / path).write_text(source)
    step_base = commit(SURROUNDED, "x")
    (wt / path).write_text(source.replace("read(1)", "1", 1))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rewrite the kept pin")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {(path, name)})

    assert (reason or "").startswith("REJECT:") and "%s::%s" % (path, name) in reason, reason


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6574_an_unchanged_kept_pin_with_an_escaped_quote_in_its_title_is_accepted(tmp_path, monkeypatch):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / "tests" / "pins.test.ts").write_text("it('it\\'s a', () => {\n  expect(read(1)).toBe(1)\n})\n")
    step_base = commit(SURROUNDED, "x")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {("tests/pins.test.ts", "it's a")})

    assert reason is None


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6574_a_kept_pin_whose_call_never_closes_at_head_is_rejected(tmp_path, monkeypatch):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    pin = wt / "tests" / "pins.test.ts"
    pin.write_text("it('pins reader', () => {\n  expect(read(1)).toBe(1)\n})\n")
    step_base = commit(SURROUNDED, "x")
    pin.write_text("it('pins reader', () => {\n  expect(read(1)).toBe(1)\n}\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "leave the kept pin's call open")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {("tests/pins.test.ts", "pins reader")})

    assert (reason or "").startswith("REJECT:") and "tests/pins.test.ts::pins reader" in reason, reason


@pytest.mark.process("a real git repository whose history names the Surround commits")
def test_6574_an_unchanged_async_def_kept_pin_is_accepted_and_a_renamed_async_def_pin_is_detected(
        tmp_path, monkeypatch):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    kept = "async def test_pins_reader():\n    assert read(1) == 1\n"
    other = "async def test_pins_other():\n    assert read(2) == 2\n"
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / "tests" / "test_pins.py").write_text(kept + "\n\n" + other)
    step_base = commit(SURROUNDED, "x")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    pins = {("tests/test_pins.py", "test_pins_reader")}

    (wt / "tests" / "test_pins.py").write_text(kept)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete the other pin")
    accepted = retire_pins.pins_left(str(wt), step_base, pins)
    (wt / "tests" / "test_pins.py").write_text(kept + "\n\n" + other.replace("test_pins_other", "test_renamed_pin"))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rename the other pin instead")
    renamed = retire_pins.pins_left(str(wt), step_base, pins)

    assert (accepted, renamed) == (
        None, "REJECT: cases or test files the run's Surround commits added are still at HEAD: "
              "tests/test_pins.py::test_renamed_pin\n")


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("call", [
    "it.each([1, 2])", "test.each`\n  n\n  ${1}\n`", "it.only", "test.skip",
], ids=["each-array", "each-table", "only", "skip"])
def test_6574_an_unchanged_extended_call_kept_pin_is_accepted_and_a_renamed_one_is_detected(
        tmp_path, monkeypatch, call):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    kept = call + "('pins reader', () => {\n  expect(read(1)).toBe(1)\n})\n"
    other = call + "('pins other', () => {\n  expect(read(2)).toBe(2)\n})\n"
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / "tests" / "pins.test.ts").write_text(kept + "\n" + other)
    step_base = commit(SURROUNDED, "x")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    pins = {("tests/pins.test.ts", "pins reader")}

    (wt / "tests" / "pins.test.ts").write_text(kept)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete the other pin")
    accepted = retire_pins.pins_left(str(wt), step_base, pins)
    (wt / "tests" / "pins.test.ts").write_text(kept + "\n" + other.replace("pins other", "renamed pin"))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rename the other pin instead")
    renamed = retire_pins.pins_left(str(wt), step_base, pins)

    assert (accepted, renamed) == (
        None, "REJECT: cases or test files the run's Surround commits added are still at HEAD: "
              "tests/pins.test.ts::renamed pin\n")


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("call", ["it", "test"])
def test_6574_an_unchanged_kept_pin_with_its_title_on_the_line_after_the_call_is_accepted_and_a_renamed_one_is_detected(
        tmp_path, monkeypatch, call):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    kept = call + "(\n  'pins reader',\n  () => {\n    expect(read(1)).toBe(1)\n  },\n)\n"
    other = call + "(\n  'pins other',\n  () => {\n    expect(read(2)).toBe(2)\n  },\n)\n"
    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    (wt / "tests" / "pins.test.ts").write_text(kept + "\n" + other)
    step_base = commit(SURROUNDED, "x")
    monkeypatch.delenv("VERI_ISSUE", raising=False)
    pins = {("tests/pins.test.ts", "pins reader")}

    (wt / "tests" / "pins.test.ts").write_text(kept)
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "delete the other pin")
    accepted = retire_pins.pins_left(str(wt), step_base, pins)
    (wt / "tests" / "pins.test.ts").write_text(kept + "\n" + other.replace("pins other", "renamed pin"))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "rename the other pin instead")
    renamed = retire_pins.pins_left(str(wt), step_base, pins)

    assert (accepted, renamed) == (
        None, "REJECT: cases or test files the run's Surround commits added are still at HEAD: "
              "tests/pins.test.ts::renamed pin\n")


@pytest.mark.process("a real git repository whose history names the Surround commits")
@pytest.mark.parametrize("preamble", [
    pytest.param("import pytest\n\n\n", id="parsed"),
    pytest.param("import pytest\n\nprint 'a syntax the running Python cannot parse'\n\n\n", id="unparsed"),
])
def test_6574_a_kept_pin_with_only_an_added_decorator_is_rejected(tmp_path, monkeypatch, preamble):
    retire_pins = importlib.import_module("veri.retire_pins")
    wt = tmp_path / "repo"
    new_repo(wt, branch="tdd/12-retire")
    (wt / "tests").mkdir()
    (wt / ".tdd").mkdir()

    def commit(surround, box):
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (box, surround, RETIRE))
        git(wt, "add", "-A")
        git(wt, "commit", "-q", "-m", "c")
        return git(wt, "rev-parse", "HEAD")

    (wt / "tests" / "test_old.py").write_text(_case("test_old"))
    commit(SURROUND, " ")
    pin = wt / "tests" / "test_pins.py"
    pin.write_text(preamble + _case("test_pins_reader"))
    step_base = commit(SURROUNDED, "x")
    pin.write_text(preamble + "@pytest.mark.skip\n" + _case("test_pins_reader"))
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "skip the kept pin")

    monkeypatch.delenv("VERI_ISSUE", raising=False)
    reason = retire_pins.pins_left(str(wt), step_base, {("tests/test_pins.py", "test_pins_reader")})

    assert (reason or "").startswith("REJECT:") and "tests/test_pins.py::test_pins_reader" in reason, reason
