"""A ⟦retire-pins⟧ step's caller breaks on a real repository: the test files covering the migrate step's commits,
run first."""
import importlib
import os

import pytest

from caller_breaks_process_support import APP, BROKEN, OLD_CASE, USE, replacement_group
from repo_builder import commit_all, git, new_repo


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
        replacement_group(wt, based={"tests__test_region.py": "# region\n"}, commit_all=a_minute_apart)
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
            replacement_group(wt, based={"tests__test_region.py": "# region\n",
                                         "cli.py": APP % ("region", "old_strip", "old_strip")},
                              migrated={"cli.py": APP % ("component", "strip", "strip")}, commit_all=a_minute_apart)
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
        replacement_group(wt, based={"CLAUDE.md": "veri: one test file: `echo \"no runner owns $1\"; exit 2`\n",
                                     "tests__test_old.py": OLD_CASE.replace("shout('a')", "shout(' a ')")},
                          commit_all=a_minute_apart)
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
