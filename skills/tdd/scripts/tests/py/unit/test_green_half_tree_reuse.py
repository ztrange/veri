"""In-process cases for veri/green_half.py: the verifier's runs reusing the pre-runs' results by tree (#5135)."""
import hashlib
import importlib
import json
import os

from green_half_support import STEP


class Trees:
    """git at the process boundary: a tree is the worktree's files outside .git and .tdd, named by their content."""

    def __init__(self, top):
        self.top, self.held, self.fake = top, {}, None

    def __call__(self, line, **kwargs):
        args = self.fake.argvs[-1][1:]
        if args[0] == "rev-parse":
            return 0, ".git/index\n", ""
        if args[0] == "add":
            return 0, "", ""
        if args[0] == "write-tree":
            files = {str(p.relative_to(self.top)): p.read_text() for p in self.top.rglob("*")
                     if p.is_file() and p.relative_to(self.top).parts[0] not in (".git", ".tdd")}
            sha = hashlib.sha1(json.dumps(files, sort_keys=True).encode()).hexdigest()
            self.held[sha] = files
            return 0, sha + "\n", ""
        before, after = (self.held[sha] for sha in args[-2:])
        changes = ["%s\t%s" % ("A" if p not in before else "D" if p not in after else "M", p)
                   for p in sorted({*before, *after}) if before.get(p) != after.get(p)]
        return 0, "\n".join(changes), ""


def test_5135_after_pre_run_whose_runs_each_create_a_file_the_verifiers_fast_and_changed_calls_reuse_and_start_nothing(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    monkeypatch.chdir(tmp_path)
    paths, started = ["tests/a.py"], []

    def command(line, **kwargs):
        started.append(line)
        (tmp_path / ("report-of-%s" % line.split()[0])).write_text("report\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": command, "sh -c": command})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert len(started) == 2, started
    changed = run_line.run_lines(str(tmp_path), "")[0].decode().replace("<those paths>", " ".join(paths))
    capfd.readouterr()
    answers = {}

    for tier, suites, line in (("fast", "", "make unit"), ("changed", " ".join(paths), changed)):
        before = len(started)
        timed_test_run.main([tier, suites, *run_line.argv(line)])
        answers[tier] = ("reused the green run recorded for tree" in capfd.readouterr().out, started[before:])

    assert answers == {"fast": (True, []), "changed": (True, [])}


def test_5135_after_pre_run_whose_changed_run_edits_a_tracked_file_the_later_fast_call_reruns(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    (tmp_path / "tracked").write_text("t\n")
    monkeypatch.chdir(tmp_path)
    record = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    paths, started, recorded = ["tests/a.py"], [], []

    def fast(line, **kwargs):
        started.append("fast")
        return 0, "", ""

    def changed(line, **kwargs):
        started.append("changed")
        recorded.append(record.exists())
        (tmp_path / "tracked").write_text("edited\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": fast, "sh -c": changed})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert (started, recorded) == (["fast", "changed"], [True])
    capfd.readouterr()

    timed_test_run.main(["fast", "", *run_line.argv("make unit")])

    reused = "reused the green run recorded for tree" in capfd.readouterr().out
    assert (reused, started[2:]) == (False, ["fast"])


def test_5135_after_pre_run_with_a_tracked_edit_before_a_changed_run_that_creates_a_file_the_later_fast_call_reruns(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    (tmp_path / "tracked").write_text("t\n")
    monkeypatch.chdir(tmp_path)
    record = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    paths, started, recorded = ["tests/a.py"], [], []

    def fast(line, **kwargs):
        started.append("fast")
        return 0, "", ""

    def changed(line, **kwargs):
        started.append("changed")
        (tmp_path / "report-of-changed").write_text("report\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": fast, "sh -c": changed})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            recorded.append(record.exists())
            (tmp_path / "tracked").write_text("edited\n")
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert (started, recorded) == (["fast", "changed"], [True])
    capfd.readouterr()

    timed_test_run.main(["fast", "", *run_line.argv("make unit")])

    reused = "reused the green run recorded for tree" in capfd.readouterr().out
    assert (reused, started[2:]) == (False, ["fast"])


def test_5135_after_pre_run_with_a_stray_file_before_a_changed_run_that_creates_a_file_the_later_fast_call_reruns(
        tmp_path, monkeypatch, capfd, fake_processes):
    green_half, fused, fused_step, timed_test_run, run_line = (importlib.import_module("veri." + name) for name in (
        "green_half", "fused", "fused_step", "timed_test_run", "run_line"))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: run-one "$1"\n')
    monkeypatch.chdir(tmp_path)
    record = tmp_path / ".tdd" / "test-records" / (tmp_path.name + ".json")
    paths, started, recorded = ["tests/a.py"], [], []

    def fast(line, **kwargs):
        started.append("fast")
        return 0, "", ""

    def changed(line, **kwargs):
        started.append("changed")
        (tmp_path / "report-of-changed").write_text("report\n")
        return 0, "", ""

    git = Trees(tmp_path)
    git.fake = fake_processes.answers({"git": git, "make unit": fast, "sh -c": changed})

    def affected(argv):
        print("\n".join(paths))
        return 0

    monkeypatch.setattr(importlib.import_module("veri.affected_suites"), "main", affected)

    def run_script(name, *args, cwd=None, env=None, out=None, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            recorded.append(record.exists())
            (tmp_path / "stray").write_text("neither run made this\n")
            (tmp_path / out).write_text("\n".join(paths) + "\n")
            return 0, "", ""
        code = timed_test_run.main(list(args))
        (tmp_path / out).write_text(capfd.readouterr().out)
        return code, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    green_half.run_ahead(fused_step.StepRun("12", str(tmp_path), STEP, {}), {"fast_cmd": "make unit"}, "")
    assert (started, recorded) == (["fast", "changed"], [True])
    capfd.readouterr()

    timed_test_run.main(["fast", "", *run_line.argv("make unit")])

    reused = "reused the green run recorded for tree" in capfd.readouterr().out
    assert (reused, started[2:]) == (False, ["fast"])
