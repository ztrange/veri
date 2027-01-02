"""A ⟦retire-pins⟧ step's caller breaks on a real repository: a Markdown file owes no CALLER_BREAK: row (#6650)."""
import importlib
import os

import pytest

from caller_breaks_process_support import APP, BROKEN, OLD_CASE, USE, replacement_group
from repo_builder import git, new_repo


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6650_diff_step_goes_on_to_the_verdict_diff_when_the_only_file_with_no_caller_break_row_is_markdown(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(
        wt, based={"README.md": "region: old_strip\n",
                   "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")},
        migrated={"README.md": "component: strip\n"})
    run_script = fused.run_script
    launched, started = [], []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nSUITE: make unit 2 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base in ("wait-leaf.sh", "step-tick.sh"):
            return 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "detach-command.sh" and args[0] == "start":
            started.append(args[1])
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("VERI_POLL", "0.05")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, started, launched, rejected) == (
        0, ["caller-breaks"], ["develop-diff", "verdict-diff"], False), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6650_diff_step_goes_on_to_the_verdict_diff_when_the_report_has_a_none_row_for_a_markdown_file(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(
        wt, based={"README.md": "region: old_strip\n",
                   "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")},
        migrated={"README.md": "component: strip\n"})
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nCALLER_BREAK: README.md | none\n"
                    "SUITE: make unit 2 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base in ("wait-leaf.sh", "step-tick.sh"):
            return 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("VERI_POLL", "0.05")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    assert (code, launched) == (0, ["develop-diff", "verdict-diff"]), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
def test_6650_diff_step_reject_names_the_file_of_another_kind_and_not_the_markdown_file_beside_it(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(
        wt, based={"cli.py": APP % ("region", "old_strip", "old_strip"), "README.md": "region: old_strip\n"},
        migrated={"cli.py": APP % ("component", "strip", "strip"), "README.md": "component: strip\n"})
    run_script = fused.run_script

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nSUITE: make unit 2 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("VERI_POLL", "0.05")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    named = [file for file in ("cli.py", "README.md") if file in text]
    assert (code, named) == (1, ["cli.py"]), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
def test_6650_diff_step_reject_names_a_file_whose_name_ends_in_md_or_contains_dot_md_without_being_markdown(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    files = ("build.cmd", "page.mdx", "notes.md.py")
    replacement_group(wt, based={file: "old_strip\n" for file in files}, migrated={file: "strip\n" for file in files})
    run_script = fused.run_script

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nSUITE: make unit 2 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("VERI_POLL", "0.05")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    named = [file for file in files if file in text]
    assert (code, named) == (1, list(files)), (text, out, err)
