"""A ⟦retire-pins⟧ step's caller breaks, run by the real break-check.sh on a real repository holding a whole
replacement group, the leaves and the verifier faked."""
import importlib
import json
import os

import pytest

from repo_builder import commit_all, git, new_repo

SEAM = "surround `region.py:1-2` through `app.shout` ⟦phases: seam,surround⟧"
REPLACEMENT = "the component strips a line ⟦replacement⟧"
MIGRATE = "move the caller and delete the region ⟦phases: migrate, contract-b⟧"
RETIRE = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧"
APP = "from %s import %s\n\n\ndef shout(line):\n    return %s(line).upper()\n"
OLD_CASE = "from app import shout\n\n\ndef test_old():\n    assert shout('a') == 'A'\n"
PINS = "from app import shout\n\n\ndef test_shout_is_pinned():\n    assert shout(' a ') == 'A'\n"
COMPONENT_CASE = ("from component import strip\n\n\ndef test_component_strips_a_line():\n"
                  "    assert strip(' a ') == 'a'\n")
USE = "return strip(line).upper()"
BROKEN = "return line.upper()"
FAST = ("python3 -B -c 'import glob, runpy, sys; sys.path.insert(0, \".\"); "
        "[case() for path in glob.glob(\"tests/test_*.py\") "
        "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6574_diff_step_goes_on_to_the_verdict_diff_when_every_caller_break_is_caught(tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    (wt / ".tdd").mkdir()
    steps = (SEAM, REPLACEMENT, MIGRATE, RETIRE)
    done = [SEAM + " ⟂ seam done ⟂ surround done", REPLACEMENT, MIGRATE + " ⟂ migrate done ⟂ contract-b done"]

    def commit(message, ticked, **files):
        plan = ["- [x] %s" % line for line in done[:ticked]] + ["- [ ] %s" % line for line in steps[ticked:]]
        return commit_all(wt, message, **{".tdd__issue-12.md": "# Plan for #12\n\n%s\n" % "\n".join(plan), **files})

    branch_base = commit("plan", 0, **{".gitignore": ".tdd/*\n!.tdd/issue-*.md\n__pycache__/\n",
                                       "region.py": "def old_strip(line):\n    return line.strip()\n",
                                       "app.py": APP % ("region", "old_strip", "old_strip"),
                                       "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")})
    commit("test: pin the region", 0, **{"tests__test_pins.py": PINS})
    commit("plan: surround done", 1)
    commit("feat: the component", 1, **{"component.py": "def strip(line):\n    return line.strip()\n",
                                        "tests__test_component.py": COMPONENT_CASE})
    commit("plan: replacement done", 2)
    commit("refactor: move the caller", 2, **{"app.py": APP % ("component", "strip", "strip")})
    git(wt, "rm", "-q", "region.py")
    commit("refactor: delete the region", 2)
    commit("plan: migrate done", 3)
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (wt, FAST))
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")

    run_script = fused.run_script
    launched, started, checked_inline, waits, trees = [], [], [], [], []

    def tree():
        return (wt / "app.py").read_text(), git(wt, "status", "--porcelain")

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nCALLER_BREAK: app.py | .upper() | .lower()\n"
                    "SUITE: make unit 2 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "break-check.sh":
            checked_inline.append(args)
        if base == "detach-command.sh" and args[0] == "start":
            started.append((args[1], os.path.basename(args[2])))
            trees.append(tree())
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args[1])
            if len(waits) == 1:
                return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("VERI_POLL", "0.05")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    kept = (wt / ".tdd" / "issue-12-diff-step-wait").exists()
    assert (code, out.splitlines()[-1:], kept, started, checked_inline, launched) == (
        3, ["waiting on caller-breaks"], True, [("caller-breaks", "break-check.sh")], [], ["develop-diff"]), (out, err)

    _, out, err = run_cli(diff_step, ["12"], cwd=wt)

    printed = (wt / ".tdd" / "caller-breaks.out").read_text().splitlines()
    answered = [line.rsplit(": ", 1)[1] for line in printed if line.startswith("CALLER_BREAK:")]
    assert (answered, started, waits, launched, trees[0][0]) == (
        ["caught", "caught"], [("caller-breaks", "break-check.sh")], ["caller-breaks", "caller-breaks"],
        ["develop-diff", "verdict-diff"], APP % ("component", "strip", "strip")), (out, err)
    assert tree() == trees[0]


def replacement_group(wt, based=None, migrated=None, earlier=None, pins=PINS, earlier_pins=None):
    """A repository at <wt> with every step of a replacement group done but the retire-pins one; app.py moved.
    <based> adds files to the branch base, <migrated> to the migrate step's first commit, and <earlier> is what the
    migrate step of an earlier region's finished group changed. <earlier_pins>, with <earlier>, gives that group a
    Surround step and a retire-pins step: the pin file Surround added and the text the retire-pins step left of it."""
    steps = (SEAM, REPLACEMENT, MIGRATE, RETIRE)
    done = [SEAM + " ⟂ seam done ⟂ surround done", REPLACEMENT, MIGRATE + " ⟂ migrate done ⟂ contract-b done"]
    moved = "move the earlier caller ⟦phases: migrate, contract-b⟧"
    retired = "delete the earlier pins ⟦retire-pins⟧ ⟦diff-checked⟧"
    pending, finished = [moved, retired] if earlier else [], []

    def commit(message, ticked, **files):
        plan = ["- [x] %s" % line for line in finished + done[:ticked]]
        plan += ["- [ ] %s" % line for line in pending + list(steps[ticked:])]
        return commit_all(wt, message, **{".tdd__issue-12.md": "# Plan for #12\n\n%s\n" % "\n".join(plan), **files})

    (wt / ".tdd").mkdir()
    branch_base = commit("plan", 0, **{".gitignore": ".tdd/*\n!.tdd/issue-*.md\n__pycache__/\n",
                                       "region.py": "def old_strip(line):\n    return line.strip()\n",
                                       "app.py": APP % ("region", "old_strip", "old_strip"),
                                       "tests__test_old.py": OLD_CASE, **(based or {})})
    if earlier:
        if earlier_pins:
            surrounded = "surround `cli.py:1-2` through `cli.name` ⟦phases: seam,surround⟧"
            pending = [surrounded, moved, retired]
            commit("test: pin the earlier region", 0, **{"tests__test_earlier_pins.py": earlier_pins[0]})
            finished, pending = [surrounded + " ⟂ seam done ⟂ surround done"], [moved, retired]
            commit("plan: the earlier surround done", 0)
        commit("refactor: move the earlier caller", 0, **earlier)
        finished, pending = finished + [moved + " ⟂ migrate done ⟂ contract-b done"], [retired]
        if earlier_pins:
            commit("plan: the earlier migrate done", 0)
            commit("test: delete the earlier pins but one", 0, **{"tests__test_earlier_pins.py": earlier_pins[1]})
        finished, pending = finished + [retired], []
        commit("plan: the earlier group done", 0)
    commit("test: pin the region", 0, **{"tests__test_pins.py": pins})
    commit("plan: surround done", 1)
    commit("feat: the component", 1, **{"component.py": "def strip(line):\n    return line.strip()\n",
                                        "tests__test_component.py": COMPONENT_CASE})
    commit("plan: replacement done", 2)
    commit("refactor: move the caller", 2, **{"app.py": APP % ("component", "strip", "strip"), **(migrated or {})})
    git(wt, "rm", "-q", "region.py")
    commit("refactor: delete the region", 2)
    commit("plan: migrate done", 3)
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (wt, FAST))
    (wt / ".tdd" / "issue-12-spec.md").write_text("# spec\n")


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
def test_6574_diff_step_rejects_a_retire_pins_step_when_a_file_owing_a_caller_break_row_has_none(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(
        wt, based={"cli.py": APP % ("region", "old_strip", "old_strip")},
        migrated={"cli.py": APP % ("component", "strip", "strip"), "names.py": "NAME = 'strip'\n",
                  "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")})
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
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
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
    files = ("app.py", "cli.py", "region.py", "names.py", "test_old.py", "issue-12.md")
    named = [file for file in files if file in text]
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, started, named, rejected) == (1, ["develop-diff"], [], ["cli.py"], True), (text, out, err)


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


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
def test_6574_diff_step_runs_no_break_check_when_every_caller_break_row_is_none(tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(wt)
    run_script = fused.run_script
    launched, checked = [], []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text("CALLER_BREAK: app.py | none\nSUITE: make unit 2 passed\n")
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "break-check.sh" or (base == "detach-command.sh" and args[0] == "start"):
            checked.append(args)
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    _, out, err = run_cli(diff_step, ["12"], cwd=wt)

    assert (launched, checked) == (["develop-diff", "verdict-diff"], []), (out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf and verifier faked")
@pytest.mark.parametrize("group", [
    {"migrated": {"names.py": "NAME = 'strip'\n"}},
    {"migrated": {"tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")}},
    {},
    {"based": {"cli.py": "NAME = 'old'\n"}, "earlier": {"cli.py": "NAME = 'new'\n"}},
    {"based": {".gitignore": ".tdd/*\n!.tdd/issue-*.md\n!.tdd/names.txt\n__pycache__/\n", ".tdd__names.txt": "old\n"},
     "migrated": {".tdd__names.txt": "new\n"}},
], ids=["added-by-the-run", "test-file", "deleted-by-the-migrate-step", "changed-by-an-earlier-groups-migrate-step",
        "6650-not-markdown-under-tdd"])
def test_6574_diff_step_goes_on_to_the_verdict_diff_when_a_file_owing_no_caller_break_row_has_none(
        tmp_path, run_cli, monkeypatch, group):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(wt, **group)
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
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

    _, out, err = run_cli(diff_step, ["12"], cwd=wt)

    reason = wt / ".tdd" / "verify-diff.reason"
    text = reason.read_text() if reason.exists() else ""
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (launched, rejected) == (["develop-diff", "verdict-diff"], False), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6574_diff_step_goes_on_to_the_verdict_diff_when_the_leaf_keeps_one_pin_and_names_it(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    replacement_group(wt, pins=PINS + "\n\ndef test_shout_of_a_bare_line_is_pinned():\n    assert shout('b') == 'B'\n")
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / "tests" / "test_pins.py").write_text(PINS)
                git(wt, "commit", "-q", "-am", "test: delete the pins but one")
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
    answers = wt / ".tdd" / "caller-breaks.out"
    printed = answers.read_text().splitlines() if answers.exists() else []
    answered = [line.rsplit(": ", 1)[1] for line in printed if line.startswith("CALLER_BREAK:")]
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, answered, rejected) == (3, ["develop-diff", "verdict-diff"], ["caught"], False), (
        text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6574_diff_step_rejects_a_retire_pins_step_that_changed_the_body_of_a_kept_pin(tmp_path, run_cli, monkeypatch):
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
                (wt / "tests" / "test_pins.py").write_text(PINS.replace("shout(' a ') == 'A'", "shout(' b ') == 'B'"))
                git(wt, "commit", "-q", "-am", "test: rewrite the kept pin")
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
    named = "test_shout_is_pinned" in text
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, named, rejected) == (1, ["develop-diff"], True, True), (text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
@pytest.mark.parametrize("change, kept", [
    (("rm", "-q", "tests/test_pins.py"), "tests/test_pins.py::test_shout_is_pinned"),
    (("rm", "-q", "tests/test_pins.py"), "tests/test_old.py::test_old"),
    (("mv", "tests/test_pins.py", "tests/test_moved.py"), "tests/test_moved.py::test_shout_is_pinned"),
], ids=["a-pin-the-leaf-deleted", "a-case-surround-did-not-add", "a-pin-moved-to-another-file"])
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


@pytest.mark.process("a real git repository walked through revise.sh and break-check.sh, every leaf and verifier faked")
def test_6574_revise_diff_goes_on_to_the_verdict_diff_when_the_revise_leaf_keeps_one_pin_and_the_break_is_caught(
        tmp_path, run_cli, monkeypatch):
    revise = importlib.import_module("veri.revise")
    fused = importlib.import_module("veri.fused")
    commit_all(new_repo(tmp_path), "main", **{"readme": "main\n"})
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    pins = PINS + "\n\ndef test_shout_of_a_bare_line_is_pinned():\n    assert shout('b') == 'B'\n"
    replacement_group(wt, pins=pins)
    step_base = git(wt, "rev-parse", "HEAD").strip()
    git(wt, "rm", "-q", "tests/test_pins.py")
    git(wt, "commit", "-q", "-m", "test: delete the pins")
    (wt / ".tdd" / "develop-diff.out").write_text(
        "CALLER_BREAK: app.py | no such text | x\nKEPT_PIN: tests/test_old.py::test_old\nSUITE: make unit 2 passed\n")
    (wt / ".tdd" / "verify-diff.reason").write_text("VERDICT: REJECT\nno test left notices the break\n")
    (wt / ".tdd" / "issue-12-diff-step-rejected-wait").write_text(json.dumps(
        {"conductor": None, "at": "verdict-diff", "step": RETIRE,
         "values": {"step_base": step_base, "leaf": "develop-diff"}}))
    run_script = fused.run_script
    launched = []
    faked = {"build-develop-prompt.sh": 0, "comment.sh": 0, "event.sh": 0, "suite-reported.sh": 0,
             "diff-leaf-deviation.sh": 3, "stop-requested.sh": 3}

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "revise-diff-1":
                (wt / "tests" / "test_pins.py").write_text(PINS)
                git(wt, "add", "-A")
                git(wt, "commit", "-q", "-m", "test: keep one pin")
                (wt / ".tdd" / "revise-diff-1.out").write_text(
                    "OUTCOME: REWRITTEN\nCALLER_BREAK: app.py | %s | %s\n"
                    "KEPT_PIN: tests/test_pins.py::test_shout_is_pinned\nSUITE: make unit 3 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 3 if args[0] == "verdict-diff" else 0, "", ""
        if base in faked:
            return faked[base], "", ""
        return run_script(name, *args, **kw)

    monkeypatch.delenv("REVISE_BUDGET", raising=False)
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(revise, ["12", "diff"], cwd=tmp_path)

    reason = (wt / ".tdd" / "verify-diff.reason").read_text()
    answers = wt / ".tdd" / "caller-breaks.out"
    printed = answers.read_text().splitlines() if answers.exists() else []
    answered = [line.rsplit(": ", 1)[1] for line in printed if line.startswith("CALLER_BREAK:")]
    assert (code, out.splitlines()[-1], launched, answered) == (
        3, "waiting on verdict-diff", ["revise-diff-1", "verdict-diff"], ["caught"]), (reason, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf, verifier and break check faked")
def test_6574_diff_step_gives_the_breaks_the_test_files_covering_every_migrate_commit(tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    made, plain_commit = [], commit_all

    def a_minute_apart(*args, **kwargs):
        made.append(None)
        dated.setenv("GIT_COMMITTER_DATE", "@%d +0000" % (1_700_000_000 + 60 * len(made)))
        return plain_commit(*args, **kwargs)

    with monkeypatch.context() as dated:
        dated.setitem(globals(), "commit_all", a_minute_apart)
        replacement_group(wt, based={"tests__test_region.py": "# region\n"})
    run_script = fused.run_script
    tried_first = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nSUITE: make unit 3 passed\n" % (USE, BROKEN))
            return 0, "", ""
        if base == "wait-leaf.sh":
            return 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "detach-command.sh":
            if args[0] == "start":
                tried_first.append(list(args[4:args.index("--")]))
                return 0, "", ""
            return 3, "", ""
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    _, out, err = run_cli(diff_step, ["12"], cwd=wt)

    assert tried_first == [["tests/test_old.py", "tests/test_region.py"]], (out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh, every leaf, verifier and break check faked")
def test_6574_diff_step_reads_the_current_regions_migrate_step_not_a_later_groups(tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    later = ["surround `other.py:1-2` through `other.name` ⟦phases: seam,surround⟧",
             "move the later caller ⟦phases: migrate, contract-b⟧",
             "delete the later pins ⟦retire-pins⟧ ⟦diff-checked⟧"]
    run_script = fused.run_script
    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("HOME", str(tmp_path))

    def step(name, rows):
        wt = new_repo(tmp_path / name / ".tdd" / "wt" / "12", branch="tdd/12-replace")
        made, plain_commit = [], commit_all

        def a_minute_apart(*args, **kwargs):
            made.append(None)
            dated.setenv("GIT_COMMITTER_DATE", "@%d +0000" % (1_700_000_000 + 60 * len(made)))
            return plain_commit(*args, **kwargs)

        with monkeypatch.context() as dated:
            dated.setitem(globals(), "commit_all", a_minute_apart)
            replacement_group(wt, based={"tests__test_region.py": "# region\n",
                                         "cli.py": APP % ("region", "old_strip", "old_strip")},
                              migrated={"cli.py": APP % ("component", "strip", "strip")})
            plan = (wt / ".tdd" / "issue-12.md").read_text() + "".join("- [ ] %s\n" % line for line in later)
            a_minute_apart(wt, "plan: a later group", **{".tdd__issue-12.md": plan})
        tried_first = []

        def scripts(script, *args, **kw):
            base = os.path.basename(script)
            if base == "detach-leaf.sh":
                if args[1] == "develop-diff":
                    git(wt, "rm", "-q", "tests/test_pins.py")
                    git(wt, "commit", "-q", "-m", "test: delete the pins")
                    (wt / ".tdd" / "develop-diff.out").write_text(
                        "".join("CALLER_BREAK: %s | %s | %s\n" % (file, USE, BROKEN) for file in rows)
                        + "SUITE: make unit 3 passed\n")
                return 0, "", ""
            if base == "wait-leaf.sh":
                return 0, "", ""
            if base == "stop-requested.sh":
                return 3, "", ""
            if base == "detach-command.sh":
                if args[0] == "start":
                    tried_first.append(list(args[4:args.index("--")]))
                    return 0, "", ""
                return 3, "", ""
            return run_script(script, *args, **kw)

        monkeypatch.setattr(fused, "run_script", scripts)
        run_cli(diff_step, ["12"], cwd=wt)
        reason = wt / ".tdd" / "verify-diff.reason"
        text = reason.read_text() if reason.exists() else ""
        return [file for file in ("app.py", "cli.py") if file in text], tried_first

    owed = step("one-row-missing", ["app.py"])
    covering = step("every-row", ["app.py", "cli.py"])

    assert (owed, covering) == ((["cli.py"], []), ([], [["tests/test_old.py", "tests/test_region.py"]]))


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6574_diff_step_catches_a_caller_break_only_a_kept_pin_outside_the_fast_command_notices(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    run_files = ("python3 -B -c 'import runpy, sys; sys.path.insert(0, \".\"); "
                 "[case() for path in sys.argv[1:] "
                 "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")
    replacement_group(
        wt, based={"CLAUDE.md": "veri: one test file: `%s \"$1\"`\n" % run_files},
        pins=PINS + "\n\ndef test_shout_of_a_bare_line_is_pinned():\n    assert shout('b') == 'B'\n")
    (wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=%s tests/test_old.py tests/test_component.py\n" % (wt, run_files))
    run_script = fused.run_script
    launched = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                (wt / "tests" / "test_pins.py").write_text(PINS)
                git(wt, "commit", "-q", "-am", "test: delete the pins but one")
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
    answers = wt / ".tdd" / "caller-breaks.out"
    printed = answers.read_text().splitlines() if answers.exists() else []
    answered = [line.rsplit(": ", 1)[1] for line in printed if line.startswith("CALLER_BREAK:")]
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, answered, rejected) == (3, ["develop-diff", "verdict-diff"], ["caught"], False), (
        text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6574_diff_step_gives_the_breaks_the_fast_command_alone_when_no_file_to_run_first_has_a_runner(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    made, plain_commit = [], commit_all

    def a_minute_apart(*args, **kwargs):
        made.append(None)
        dated.setenv("GIT_COMMITTER_DATE", "@%d +0000" % (1_700_000_000 + 60 * len(made)))
        return plain_commit(*args, **kwargs)

    with monkeypatch.context() as dated:
        dated.setitem(globals(), "commit_all", a_minute_apart)
        replacement_group(wt, based={"CLAUDE.md": "veri: one test file: `echo \"no runner owns $1\"; exit 2`\n",
                                     "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")})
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
                    "CALLER_BREAK: app.py | %s | %s\nSUITE: make unit 2 passed\n" % (USE, BROKEN))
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
    answers = wt / ".tdd" / "caller-breaks.out"
    printed = answers.read_text().splitlines() if answers.exists() else []
    answered = [line.rsplit(": ", 1)[1] for line in printed if line.startswith("CALLER_BREAK:")]
    rejected = (wt / ".tdd" / "issue-12-diff-step-rejected-wait").exists()
    assert (code, launched, answered, rejected) == (3, ["develop-diff", "verdict-diff"], ["caught"], False), (
        text, out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6661_diff_step_adds_a_pair_of_steps_per_unnoticed_break_after_the_retire_pins_step(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    git(wt, "config", "user.name", "veri")
    git(wt, "config", "user.email", "veri@example.test")
    whisper = "\n\ndef whisper(line):\n    return %s(line).lower()\n"
    replacement_group(wt, based={"app.py": APP % ("region", "old_strip", "old_strip") + whisper % "old_strip"},
                      migrated={"app.py": APP % ("component", "strip", "strip") + whisper % "strip"})
    later = "a later step ⟦criterion 1⟧"
    plan = (wt / ".tdd" / "issue-12.md").read_text().replace(RETIRE, RETIRE + " ⟦criterion 1⟧") + "- [ ] %s\n" % later
    commit_all(wt, "plan: a later step", **{".tdd__issue-12.md": plan})
    rows = [(USE, BROKEN), ("return strip(line).lower()", "return line.lower()")]
    run_script = fused.run_script
    launched, deleted = [], []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                deleted.append(git(wt, "rev-parse", "HEAD").strip())
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "".join("CALLER_BREAK: app.py | %s | %s\n" % row for row in rows)
                    + "SUITE: make unit 2 passed\n")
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

    assert (code, launched) == (0, ["develop-diff", "verdict-diff"]), (out, err)
    steps = [line for line in git(wt, "show", "HEAD:.tdd/issue-12.md").splitlines() if line.startswith("- [")]
    at = next(i for i, line in enumerate(steps) if RETIRE in line)
    added = steps[at + 1:-1]
    assert (len(added), steps[-1]) == (4, "- [ ] " + later), steps
    for (old, new), removal, rebuild in zip(rows, added[::2], added[1::2], strict=True):
        assert all(part in removal for part in ("app.py", old, new, "on purpose", "next step", "⟦diff-checked⟧")), removal
        assert all(part in rebuild for part in ("app.py", old, "⟦replacement⟧")), rebuild
    record = (wt / ".tdd" / "issue-12-added.md").read_text().splitlines()
    assert record == added
    subjects = git(wt, "log", "--format=%s", deleted[0] + "..HEAD").splitlines()
    assert [subject.split(":")[0] for subject in subjects] == ["plan"], subjects


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6661_diff_step_adds_no_step_and_no_plan_commit_when_every_caller_break_is_caught(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    git(wt, "config", "user.name", "veri")
    git(wt, "config", "user.email", "veri@example.test")
    replacement_group(wt, based={"tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")})
    plan = (wt / ".tdd" / "issue-12.md").read_text()
    run_script = fused.run_script
    launched, deleted = [], []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            launched.append(args[1])
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                deleted.append(git(wt, "rev-parse", "HEAD"))
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "CALLER_BREAK: app.py | %s | %s\nCALLER_BREAK: app.py | .upper() | .lower()\n"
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

    printed = (wt / ".tdd" / "caller-breaks.out").read_text().splitlines()
    answered = [line.rsplit(": ", 1)[1] for line in printed if line.startswith("CALLER_BREAK:")]
    assert (code, launched, answered) == (0, ["develop-diff", "verdict-diff"], ["caught", "caught"]), (out, err)
    assert (wt / ".tdd" / "issue-12.md").read_text() == plan
    assert not (wt / ".tdd" / "issue-12-added.md").exists()
    assert git(wt, "rev-parse", "HEAD") == deleted[0]


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6661_diff_step_adds_no_step_for_a_break_only_a_slow_test_file_naming_the_caller_notices(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    git(wt, "config", "user.name", "veri")
    git(wt, "config", "user.email", "veri@example.test")
    run_files = ("python3 -B -c 'import runpy, sys; sys.path.insert(0, \".\"); "
                 "[case() for path in sys.argv[1:] "
                 "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")
    replacement_group(wt, based={
        "CLAUDE.md": "veri: one test file: `%s \"$1\"`\nveri: test unit: directory\n" % run_files,
        "tests__test_slow_app.py": "from app import shout\n\n\ndef test_slow():\n    assert shout(' a ') == 'A'\n"})
    (wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=%s tests/test_old.py tests/test_component.py\n" % (wt, run_files))
    plan = (wt / ".tdd" / "issue-12.md").read_text().replace(RETIRE, RETIRE + " ⟦criterion 1⟧")
    commit_all(wt, "plan: tag the retire-pins step", **{".tdd__issue-12.md": plan})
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
                    "CALLER_BREAK: app.py | %s | %s\nSUITE: make unit 2 passed\n" % (USE, BROKEN))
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

    steps = [line for line in (wt / ".tdd" / "issue-12.md").read_text().splitlines() if line.startswith("- [")]
    at = next(i for i, line in enumerate(steps) if RETIRE in line)
    assert (code, launched, steps[at + 1:]) == (0, ["develop-diff", "verdict-diff"], []), (out, err)


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6661_diff_step_adds_the_pair_only_for_the_break_a_slow_test_file_naming_the_caller_runs_green_with(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    git(wt, "config", "user.name", "veri")
    git(wt, "config", "user.email", "veri@example.test")
    run_files = ("python3 -B -c 'import runpy, sys; sys.path.insert(0, \".\"); "
                 "[case() for path in sys.argv[1:] "
                 "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")
    whisper = "\n\ndef whisper(line):\n    return %s(line).lower()\n"
    replacement_group(wt, based={
        "CLAUDE.md": "veri: one test file: `%s \"$1\"`\nveri: test unit: directory\n" % run_files,
        "app.py": APP % ("region", "old_strip", "old_strip") + whisper % "old_strip",
        "tests__test_slow_app.py": "from app import shout\n\n\ndef test_slow():\n    assert shout(' a ') == 'A'\n"},
        migrated={"app.py": APP % ("component", "strip", "strip") + whisper % "strip"})
    (wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=%s tests/test_old.py tests/test_component.py\n" % (wt, run_files))
    plan = (wt / ".tdd" / "issue-12.md").read_text().replace(RETIRE, RETIRE + " ⟦criterion 1⟧")
    commit_all(wt, "plan: tag the retire-pins step", **{".tdd__issue-12.md": plan})
    noticed = (USE, BROKEN)
    unnoticed = ("return strip(line).lower()", "return line.lower()")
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
                    "".join("CALLER_BREAK: app.py | %s | %s\n" % row for row in (noticed, unnoticed))
                    + "SUITE: make unit 2 passed\n")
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

    printed = (wt / ".tdd" / "caller-breaks.out").read_text().splitlines()
    answered = [line for line in printed if line.startswith("CALLER_BREAK:")]
    assert (code, launched, sorted(answered)) == (0, ["develop-diff", "verdict-diff"], sorted(
        ["CALLER_BREAK: app.py | %s | %s: caught" % noticed,
         "CALLER_BREAK: app.py | %s | %s: unpinned" % unnoticed])), (out, err)
    steps = [line for line in (wt / ".tdd" / "issue-12.md").read_text().splitlines() if line.startswith("- [")]
    at = next(i for i, line in enumerate(steps) if RETIRE in line)
    added = steps[at + 1:]
    assert len(added) == 2, steps
    removal, rebuild = added
    assert all(part in removal for part in ("app.py", *unnoticed, "⟦diff-checked⟧")), removal
    assert all(part in rebuild for part in ("app.py", unnoticed[0], "⟦replacement⟧")), rebuild


@pytest.mark.process("a real git repository walked through diff-step.sh and break-check.sh, every leaf and verifier"
                     " faked")
def test_6661_diff_step_gives_the_second_run_only_the_unnoticed_rows_and_the_naming_test_files_not_yet_run(
        tmp_path, run_cli, monkeypatch):
    diff_step = importlib.import_module("veri.diff_step")
    fused = importlib.import_module("veri.fused")
    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    git(wt, "config", "user.name", "veri")
    git(wt, "config", "user.email", "veri@example.test")
    run_files = ("python3 -B -c 'import runpy, sys; sys.path.insert(0, \".\"); "
                 "[case() for path in sys.argv[1:] "
                 "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")
    others = "\n\ndef whisper(line):\n    return %s(line).lower()\n\n\ndef toggle(line):\n    return %s(line).swapcase()\n"
    real_commit_all, minutes = commit_all, iter(range(20))

    def commit_a_minute_later(repo, message, **files):
        with monkeypatch.context() as patch:
            patch.setenv("GIT_COMMITTER_DATE", "%d +0000" % (1_700_000_000 + 60 * next(minutes)))
            return real_commit_all(repo, message, **files)

    with monkeypatch.context() as patch:
        patch.setitem(globals(), "commit_all", commit_a_minute_later)
        replacement_group(wt, based={
            "CLAUDE.md": "veri: one test file: `%s \"$1\"`\nveri: test unit: directory\n" % run_files,
            "app.py": APP % ("region", "old_strip", "old_strip") + others % ("old_strip", "old_strip"),
            "tests__test_slow_app.py": "import app\n\n\ndef test_slow():\n    assert app\n",
            "tests__test_apple.py": "def test_apple():\n    apple = 'apps'\n    assert apple\n"},
            migrated={"app.py": APP % ("component", "strip", "strip") + others % ("strip", "strip"),
                      "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")})
    (wt / ".tdd" / "issue-12-preflight").write_text(
        "worktree=%s\nfast_cmd=%s tests/test_old.py tests/test_component.py\n" % (wt, run_files))
    plan = (wt / ".tdd" / "issue-12.md").read_text().replace(RETIRE, RETIRE + " ⟦criterion 1⟧")
    commit_all(wt, "plan: tag the retire-pins step", **{".tdd__issue-12.md": plan})
    noticed = (USE, BROKEN)
    unnoticed = [("return strip(line).lower()", "return line.lower()"),
                 ("return strip(line).swapcase()", "return line.swapcase()")]
    run_script = fused.run_script
    runs = []

    def scripts(name, *args, **kw):
        base = os.path.basename(name)
        if base == "detach-leaf.sh":
            if args[1] == "develop-diff":
                git(wt, "rm", "-q", "tests/test_pins.py")
                git(wt, "commit", "-q", "-m", "test: delete the pins")
                (wt / ".tdd" / "develop-diff.out").write_text(
                    "".join("CALLER_BREAK: app.py | %s | %s\n" % row for row in [noticed, *unnoticed])
                    + "SUITE: make unit 2 passed\n")
            return 0, "", ""
        if base in ("wait-leaf.sh", "step-tick.sh"):
            return 0, "", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "detach-command.sh" and args[0] == "start":
            rows = (wt / ".tdd" / "caller-breaks.jsonl").read_text().splitlines()
            runs.append(([json.loads(row)["old"] for row in rows], list(args[4:args.index("--")])))
        return run_script(name, *args, **kw)

    monkeypatch.setenv("VERI_ISSUE", "12")
    monkeypatch.setenv("VERI_POLL", "0.05")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(fused, "run_script", scripts)

    code, out, err = run_cli(diff_step, ["12"], cwd=wt)

    assert (code, len(runs)) == (0, 2), (runs, out, err)
    first_files = runs[0][1]
    assert "tests/test_old.py" in first_files and "tests/test_slow_app.py" not in first_files, runs
    assert runs[1] == ([old for old, _ in unnoticed], ["tests/test_slow_app.py"]), runs
