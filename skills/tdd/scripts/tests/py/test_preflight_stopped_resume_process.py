"""Cases for veri/preflight.py that start a real process: the branch a resume stopped after its rebase leaves."""
import importlib
import os
import subprocess

import pytest

from conftest import SCRIPTS
from stub_script import write_stub


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch")
def test_6423_a_resume_that_stops_at_rerecord_rebased_after_its_rebase_leaves_a_branch_the_next_resume_publishes(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    trace = tmp_path / "push-trace"
    rerecord = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what == "push-branch.sh" and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=dict(env or os.environ, GIT_TRACE=str(trace)))
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "tests-frozen.sh" and args[0] == "rerecord-rebased":
            return rerecord.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    move_main("moved.txt")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), rerecord) == (1, held, [0]), out + err

    move_main("moved-again.txt")
    code, out, err = resume()

    events = wt / ".tdd" / "events.jsonl"
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            trace.is_file() and "--force-with-lease=tdd/12-x:" + held in trace.read_text(),
            events.is_file() and "push-rejected" in events.read_text()) == (
                0, run("rev-parse", "HEAD", cwd=wt).strip(), True, False), out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch")
def test_6423_a_resume_that_stops_at_the_second_worktree_setup_after_its_rebase_leaves_a_branch_the_next_resume_publishes(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    trace = tmp_path / "push-trace"
    # Each resume calls it twice: before the rebase, then after it.
    setups = [0, 1, 0, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what == "push-branch.sh" and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=dict(env or os.environ, GIT_TRACE=str(trace)))
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "worktree-setup.sh":
            return setups.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    move_main("moved.txt")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), setups) == (1, held, [0, 0]), out + err

    move_main("moved-again.txt")
    code, out, err = resume()

    events = wt / ".tdd" / "events.jsonl"
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            trace.is_file() and "--force-with-lease=tdd/12-x:" + held in trace.read_text(),
            events.is_file() and "push-rejected" in events.read_text()) == (
                0, run("rev-parse", "HEAD", cwd=wt).strip(), True, False), out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch")
def test_6423_a_resume_that_stops_at_a_red_fast_tier_after_its_rebase_leaves_a_branch_the_next_resume_publishes(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    trace = tmp_path / "push-trace"
    fast_tier = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what == "push-branch.sh" and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=dict(env or os.environ, GIT_TRACE=str(trace)))
        if what in ("git", "rebase-onto-default.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
            return fast_tier.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    move_main("moved.txt")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), fast_tier) == (1, held, [0]), out + err

    move_main("moved-again.txt")
    code, out, err = resume()

    events = wt / ".tdd" / "events.jsonl"
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(),
            trace.is_file() and "--force-with-lease=tdd/12-x:" + held in trace.read_text(),
            events.is_file() and "push-rejected" in events.read_text()) == (
                0, run("rev-parse", "HEAD", cwd=wt).strip(), True, False), out + err


@pytest.mark.process("two preflights and a bare push-branch.sh with git and rebase-onto-default.sh real against a bare "
                     "origin, in a handed-back worktree of a pushed run branch")
def test_6423_a_bail_push_after_a_stopped_resume_keeps_every_commit_and_tick_through_the_next_resume(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    (tmp_path / "bin").mkdir()
    write_stub(tmp_path / "bin" / "gh", "exit 1\n")
    monkeypatch.setenv("PATH", str(tmp_path / "bin") + os.pathsep + os.environ["PATH"])
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def move_main(name):
        (other / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:main"]):
            run(*args, cwd=other)

    move_main("base.txt")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n- [ ] three ⟦criterion 3⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    ledger.write_text(ledger.read_text().replace("- [ ] two", "- [x] two"))
    run("add", "-f", ".tdd/issue-12.md", cwd=wt)
    run("commit", "-q", "-m", "tick two, never pushed", cwd=wt)
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    rerecord = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "push-branch.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "tests-frozen.sh" and args[0] == "rerecord-rebased":
            return rerecord.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    def subjects(rev, cwd):
        return set(run("log", "--format=%s", rev, cwd=cwd).splitlines())

    def ticks(text):
        return {line for line in text.splitlines() if line.startswith("- [x]")}

    held_subjects, held_ticks = subjects("HEAD", wt), ticks(ledger.read_text())
    move_main("moved.txt")
    code, out, err = resume()
    assert (code, rerecord) == (1, [0]), out + err

    metrics = "metrics: what bailing on #12 cost (#12)"
    (wt / ".tdd" / "issue-12-metrics.md").write_text("cost\n")
    run("add", "-f", ".tdd/issue-12-metrics.md", cwd=wt)
    run("commit", "-q", "-m", metrics, "--", ".tdd/issue-12-metrics.md", cwd=wt)
    bail_push = subprocess.run([str(SCRIPTS / "push-branch.sh")], cwd=wt, env=env, capture_output=True, text=True,
                               timeout=60)

    move_main("moved-again.txt")
    code, out, err = resume()

    published = subjects("tdd/12-x", origin)
    assert (bail_push.returncode, code, held_subjects - published, metrics in published,
            held_ticks - ticks(run("show", "tdd/12-x:.tdd/issue-12.md", cwd=origin)),
            "moved-again.txt" in published) == (0, 0, set(), True, set(), True), bail_push.stderr + out + err


@pytest.mark.process("two preflights with git, rebase-onto-default.sh and push-branch.sh real against a bare origin, in a "
                     "handed-back worktree of a pushed run branch another writer moves between them")
def test_6423_after_a_stopped_resume_another_writers_commit_still_refuses_the_next_resumes_push(
        tmp_path, monkeypatch, run_cli):
    preflight = importlib.import_module("veri.preflight")
    real = importlib.import_module("veri.preflight_support").run_script
    identity = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                "GIT_COMMITTER_EMAIL": "t@example.com"}
    env = {**os.environ, **identity}

    def run(*args, cwd):
        return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True,
                              timeout=60).stdout

    origin, other = tmp_path / "origin.git", tmp_path / "other"
    run("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    run("clone", "-q", str(origin), str(other), cwd=tmp_path)

    def commit_and_push(repo, name, ref):
        (repo / name).write_text(name + "\n")
        for args in (["add", "-A"], ["commit", "-q", "-m", name], ["push", "-q", "origin", "HEAD:" + ref]):
            run(*args, cwd=repo)

    commit_and_push(other, "base.txt", "main")
    wt = tmp_path / ".tdd" / "wt" / "12"
    run("clone", "-q", str(origin), str(wt), cwd=tmp_path)
    base = run("rev-parse", "HEAD", cwd=wt).strip()
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    (wt / ".gitignore").write_text("".join(line + "\n" for line in rule))
    (wt / ".tdd").mkdir()
    (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [x] one ⟦criterion 1⟧\n- [ ] two ⟦criterion 2⟧\n")
    run("checkout", "-q", "-b", "tdd/12-x", cwd=wt)
    for name, add in (("work.txt", ["add", "-A"]), ("more.txt", ["add", "-f", ".tdd/issue-12.md", "more.txt"])):
        (wt / name).write_text(name + "\n")
        run(*add, cwd=wt)
        run("commit", "-q", "-m", name, cwd=wt)
    run("push", "-q", "-u", "origin", "tdd/12-x", cwd=wt)
    held = run("rev-parse", "HEAD", cwd=wt).strip()
    (wt / ".tdd" / "issue-12-branch-base").write_text(base + "\n")
    (wt / ".tdd" / "handed-back").write_text("")
    rerecord = [1, 0]

    def answer(name, *args, cwd=None, env=None):
        what = os.path.basename(name)
        if what in ("git", "rebase-onto-default.sh", "push-branch.sh") and cwd == str(wt):
            return real(name, *args, cwd=cwd, env=env)
        if what == "tests-frozen.sh" and args[0] == "rerecord-rebased":
            return rerecord.pop(0), "", ""
        if what == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if what == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n"}.get(args[1], "make test TESTS=$1\n"), ""
        if what == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if what == "gh" and args[-1] == ".body":
            return 0, "BODY\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", answer)

    def resume():
        return run_cli(preflight, ["12", "x"], cwd=str(tmp_path), env={**identity, "VERI_ISSUE": "12"})

    commit_and_push(other, "moved.txt", "main")
    code, out, err = resume()
    assert (code, run("rev-parse", "tdd/12-x", cwd=origin).strip(), rerecord) == (1, held, [0]), out + err

    writer = tmp_path / "writer"
    run("clone", "-q", "-b", "tdd/12-x", str(origin), str(writer), cwd=tmp_path)
    commit_and_push(writer, "theirs.txt", "tdd/12-x")
    theirs = run("rev-parse", "HEAD", cwd=writer).strip()
    commit_and_push(other, "moved-again.txt", "main")
    code, out, err = resume()

    assert (code, "another writer moved the branch" in err,
            run("rev-parse", "tdd/12-x", cwd=origin).strip()) == (1, True, theirs), out + err
