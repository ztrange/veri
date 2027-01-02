"""A ⟦retire-pins⟧ step's caller breaks on a real repository: the pins a kept-pin line names, at HEAD and across
regions."""
import importlib
import os

import pytest

from caller_breaks_process_support import BROKEN, PINS, USE, replacement_group
from repo_builder import git, new_repo


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
@pytest.mark.parametrize("change, kept", [
    (("mv", "tests/test_pins.py", "tests/test_moved.py"), "tests/test_moved.py::test_shout_is_pinned"),
], ids=["a-pin-moved-to-another-file"])
def test_6574_diff_step_rejects_a_retire_pins_step_whose_kept_pin_line_names_no_pin_at_head(
        tmp_path, run_cli, monkeypatch, change, kept):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(wt)
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, *change)
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | .upper() | .lower()\nKEPT_PIN: %s\nSUITE: make unit 2 passed\n" % kept)
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, kept in text, rejected) == (1, ["develop-diff"], True, True), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
def test_6574_diff_step_goes_on_to_the_verdict_diff_with_a_pin_an_earlier_regions_retire_pins_step_kept(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    kept = "def test_earlier_name_is_pinned():\n    pass\n"
    replacement_group(wt, based={"cli.py": "NAME = 'old'\n"}, earlier={"cli.py": "NAME = 'new'\n"},
                      earlier_pins=(kept + "\n\ndef test_earlier_other_is_pinned():\n    pass\n", kept))
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | none\nSUITE: make unit 3 passed\n")
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    _, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (launched, rejected) == (["develop-diff", "verdict-diff"], False), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
def test_6574_diff_step_rejects_a_later_retire_pins_step_that_deleted_a_pin_an_earlier_one_kept(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    kept = "def test_earlier_name_is_pinned():\n    pass\n"
    replacement_group(wt, based={"cli.py": "NAME = 'old'\n"}, earlier={"cli.py": "NAME = 'new'\n"},
                      earlier_pins=(kept + "\n\ndef test_earlier_other_is_pinned():\n    pass\n", kept))
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py", "tests/test_earlier_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete every pin")
                (wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | none\nSUITE: make unit 2 passed\n")
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    named = "tests/test_earlier_pins.py::test_earlier_name_is_pinned" in text
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, named, rejected) == (1, ["develop-diff"], True, True), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6661_diff_step_rejects_a_pin_left_at_head_though_a_kept_pin_line_names_it_and_only_it_notices_a_break(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(wt, pins=PINS + "\n\ndef test_other_is_pinned():\n    assert shout('b') == 'B'\n")
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / "tests" / "test_pins.py").write_text(PINS)
                git(wt, "commit", "-q", "-am", "test: delete every pin but one")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nKEPT_PIN: tests/test_pins.py::test_shout_is_pinned\n"
                    "SUITE: make unit 3 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    named = "tests/test_pins.py::test_shout_is_pinned" in text
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, named, rejected) == (1, ["develop-diff"], True, True), (text, out, err)
