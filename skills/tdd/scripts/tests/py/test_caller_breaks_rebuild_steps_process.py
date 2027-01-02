"""A ⟦retire-pins⟧ step's caller breaks on a real repository: the steps added per unnoticed break, and the
second run (#6661)."""
import importlib
import json
import os

import pytest

from caller_breaks_process_support import APP, BROKEN, OLD_CASE, RETIRE, USE, replacement_group
from repo_builder import commit_all, git, new_repo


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
        replacing = "in `app.py` replace `%s` with `%s`;" % (old, new)
        assert all(part in removal for part in (replacing, "on purpose", "next step", "⟦diff-checked⟧")), removal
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
    replacing = "in `app.py` replace `return strip(line).lower()` with `return line.lower()`;"
    assert all(part in removal for part in (replacing, "⟦diff-checked⟧")), removal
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

    replacement_group(wt, based={
        "CLAUDE.md": "veri: one test file: `%s \"$1\"`\nveri: test unit: directory\n" % run_files,
        "app.py": APP % ("region", "old_strip", "old_strip") + others % ("old_strip", "old_strip"),
        "tests__test_slow_app.py": "import app\n\n\ndef test_slow():\n    assert app\n",
        "tests__test_apple.py": "def test_apple():\n    apple = 'apps'\n    assert apple\n"},
        migrated={"app.py": APP % ("component", "strip", "strip") + others % ("strip", "strip"),
                  "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")},
        commit_all=commit_a_minute_later)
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
