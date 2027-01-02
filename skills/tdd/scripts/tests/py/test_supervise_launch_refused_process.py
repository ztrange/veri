"""Cases for supervise.sh refusing a launch: a live leaf, a missing pass marker, a pending stop."""
import importlib
import os
import subprocess

import pytest
from veri import launch_gates

from conftest import SCRIPTS, fake_clock, supervised
from pass_marker import write_pass_marker
from supervise_process_support import (
    LIVE_LEAF_WINDOW,
    Launched,
    alive,
    checked_step,
    clean_env,
    committed_head,
    fake_git_only,
    spy_leaf_start,
    work_tree_hashes_to_tree,  # noqa: F401
)

REFUSAL = "supervise: refusing to launch {}: leaf {} (pid {}) is still alive in this worktree"


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def ignoring_run_files(work, window):
    """window, with work's git told to ignore what the launched leaves write beside the checked tree."""
    (work / ".git" / "info").mkdir(exist_ok=True)
    (work / ".git" / "info" / "exclude").write_text("/*\n!/.tdd\n")
    return window


def test_main_refuses_a_launch_while_the_leaf_recorded_in_leaf_owner_is_alive_and_records_itself_there_only_for_a_watched_name_not_a_conductor(
        monkeypatch, tmp_path, capsysbinary, supervise, events):
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    me = os.getpid()

    def supervised(label, name, owner=None, owner_exit=None, dead=(), same_name=False):
        work = tmp_path / label
        tdd = work / ".tdd"
        tdd.mkdir(parents=True)
        if owner is not None:
            (tdd / "leaf.owner").write_text(owner)
        if owner_exit is not None:
            (tdd / f"{owner_exit}.exit").write_text("0\n")
        clean_env(monkeypatch, **(checked_step(work) if name.startswith("verify-") else {}))
        monkeypatch.chdir(work)
        calls = fake_git_only(monkeypatch, work)
        events.refuse_event_sh()
        probed = []

        def kill(pid, sig):
            probed.append((pid, sig))
            if pid in dead:
                raise ProcessLookupError(pid)

        monkeypatch.setattr(os, "kill", kill)
        with monkeypatch.context() as timed:
            if same_name:
                fake_clock(timed)
            try:
                code = supervise.main([name, "true"])
            except Launched as launched:
                code = ("launched", launched.args[0][0])
        out, err = capsysbinary.readouterr()

        def read(path):
            path = tdd / path
            return path.read_text() if path.exists() else None

        return (code, out, err.decode().splitlines()[-1:], read(f"{name}.exit"), read(f"{name}.pid"),
                read("leaf.owner"), sorted(set(probed)) if same_name else probed,
                ["git", "-C", launch_gates.HERE, "rev-parse", "HEAD"] in calls,
                [(r["event"], r["actor"], r["name"]) for r in events.records(work)])

    answers = {
        "alive": supervised("alive", "verify-red", "4242 develop-red\nThu Nov 11 09:00:00 2026\n"),
        "alive-same-name": supervised("alive-same-name", "develop-red", "4242 develop-red\n", same_name=True),
        "alive-no-owner-name": supervised("alive-no-owner-name", "verify-red", "4242\n"),
        "alive-refused-role": supervised("alive-refused-role", "bogus-x", "4242 develop-red\n"),
        "alive-zero": supervised("alive-zero", "verify-red", "0 develop-red\n"),
        "alive-negative": supervised("alive-negative", "verify-red", "-7 develop-red\n"),
        "owner-exit": supervised("owner-exit", "verify-red", "4242 develop-red\n", owner_exit="develop-red"),
        "empty-pid": supervised("empty-pid", "verify-red", "\n"),
        "word-pid": supervised("word-pid", "verify-red", "abc develop-red\n"),
        "dead": supervised("dead", "verify-red", "4242 develop-red\n", dead=(4242,)),
        "none-watched": supervised("none-watched", "develop-red"),
        "none-verdict": supervised("none-verdict", "verdict-red"),
        "none-conductor": supervised("none-conductor", "conductor-1"),
        "alive-verdict": supervised("alive-verdict", "verdict-red", "4242 develop-red\n"),
    }

    launched, mine, verifier = ("launched", "/bin/sh"), f"{me}\nThu Nov 11 09:00:00 2026\n", [("launch", "verifier", "verify-red")]
    assert answers == {
        "alive": (2, b"", [REFUSAL.format("verify-red", "develop-red", 4242)], "2\n", None,
                  "4242 develop-red\nThu Nov 11 09:00:00 2026\n", [(4242, 0)], True, []),
        "alive-same-name": (2, b"", [REFUSAL.format("develop-red", "develop-red", 4242)], None, None,
                            "4242 develop-red\n", [(4242, 0)], True, []),
        "alive-no-owner-name": (2, b"", [REFUSAL.format("verify-red", "?", 4242)], "2\n", None,
                                "4242\n", [(4242, 0)], True, []),
        "alive-refused-role": (2, b"", [REFUSAL.format("bogus-x", "develop-red", 4242)], "2\n", None,
                               "4242 develop-red\n", [(4242, 0)], True, []),
        "alive-zero": (launched, b"", [], None, mine, f"{me} verify-red\nThu Nov 11 09:00:00 2026\n", [], True, verifier),
        "alive-negative": (launched, b"", [], None, mine, f"{me} verify-red\nThu Nov 11 09:00:00 2026\n", [], True, verifier),
        "owner-exit": (launched, b"", [], None, mine, f"{me} verify-red\nThu Nov 11 09:00:00 2026\n", [], True, verifier),
        "empty-pid": (launched, b"", [], None, mine, f"{me} verify-red\nThu Nov 11 09:00:00 2026\n", [], True, verifier),
        "word-pid": (launched, b"", [], None, mine, f"{me} verify-red\nThu Nov 11 09:00:00 2026\n", [], True, verifier),
        "dead": (launched, b"", [], None, mine, f"{me} verify-red\nThu Nov 11 09:00:00 2026\n", [(4242, 0)], True, verifier),
        "none-watched": (launched, b"", [], None, mine, f"{me} develop-red\nThu Nov 11 09:00:00 2026\n", [], True,
                         [("launch", "developer", "develop-red")]),
        "none-verdict": (launched, b"", [], None, mine, None, [], True, []),
        "none-conductor": (launched, b"", [], None, mine, None, [], True, [("launch", "conductor", "conductor-1")]),
        "alive-verdict": (2, b"", [REFUSAL.format("verdict-red", "develop-red", 4242)], "2\n", None,
                          "4242 develop-red\n", [(4242, 0)], True, []),
    }


@pytest.mark.process("a real supervise.sh with a live leaf, refusing a second launch through run_cli while that leaf's process is alive")
def test_cli_refuses_a_launch_under_another_name_or_the_same_name_even_after_the_pre_launch_rm_of_exit_and_pid_exit_2_naming_the_live_leaf_and_its_supervisors_pid_running_nothing_while_a_leaf_is_alive_in_the_worktree_471(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    import time
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    work = tmp_path / "live"
    work.mkdir()
    window = ignoring_run_files(work, {**LIVE_LEAF_WINDOW, **checked_step(work, committed_head(work))})
    with supervised([str(SCRIPTS / "supervise.sh"), "develop-red", "sh", "-c", "echo $$ > leaf-pid; exec sleep 60"],
                    cwd=work, env={**os.environ, **window}, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL) as sup:
        leaf = None
        try:
            for _ in range(500):
                if (work / "leaf-pid").is_file() and (work / ".tdd" / "leaf.owner").is_file() \
                        and (work / "leaf-pid").read_text().strip():
                    break
                time.sleep(0.02)
            else:
                raise AssertionError("the first leaf never started")
            leaf = int((work / "leaf-pid").read_text())

            def second(name):
                (work / "ran").unlink(missing_ok=True)
                with monkeypatch.context() as timed:
                    if name == "develop-red":
                        fake_clock(timed)
                    code, out, err = run_cli(supervise, [name, "sh", "-c", "echo ran > ran"], cwd=work, env=window)
                return code, out, err.strip().splitlines()[-1:], (work / "ran").exists()

            answers = [second("verify-red"), second("develop-red")]
            for suffix in ("exit", "pid"):
                (work / ".tdd" / f"develop-red.{suffix}").unlink(missing_ok=True)
            answers.append(second("develop-red"))
            assert answers == [
                (2, "", [REFUSAL.format("verify-red", "develop-red", sup.pid)], False),
                (2, "", [REFUSAL.format("develop-red", "develop-red", sup.pid)], False),
                (2, "", [REFUSAL.format("develop-red", "develop-red", sup.pid)], False),
            ]
        finally:
            sup.send_signal(signal.SIGTERM)
            sup.wait()
            if leaf and alive(leaf):
                os.kill(leaf, signal.SIGKILL)


@pytest.mark.process("a real supervise.sh run under run_cli, and a real leaf that launches a nested supervise.sh from inside its own live supervision")
def test_cli_launches_when_the_recorded_leaf_is_gone_or_finished_under_the_same_name_or_another_and_a_verify_green_from_inside_a_live_verdict_green_supervision_471(
        monkeypatch, tmp_path, supervise, run_cli):
    import shlex
    import signal
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    clean_env(monkeypatch)
    window = LIVE_LEAF_WINDOW
    sup = str(SCRIPTS / "supervise.sh")

    def launch(work, name, *argv):
        code, _, err = run_cli(supervise, [name, *argv], cwd=work, env=window)
        return code, [line for line in err.splitlines() if "refusing" in line]

    gone = tmp_path / "gone"
    (gone / ".tdd").mkdir(parents=True)
    corpse = subprocess.Popen(["true"])
    corpse.wait()
    (gone / ".tdd" / "leaf.owner").write_text(f"{corpse.pid} revise-green-1\n")
    started = subprocess.run(["ps", "-o", "lstart=", "-p", str(os.getpid())], capture_output=True, text=True,
                             check=True, env={**os.environ, "LC_ALL": "C", "TZ": "UTC"}).stdout.strip()
    gone_answer = (launch(gone, "revise-green-1", "sh", "-c", "echo ran > ran"), (gone / "ran").exists(),
                   (gone / ".tdd" / "leaf.owner").read_text() == f"{os.getpid()} revise-green-1\n{started}\n")

    done = tmp_path / "done"
    done.mkdir()
    window = ignoring_run_files(done, {**LIVE_LEAF_WINDOW, **checked_step(done, committed_head(done))})
    done_answers = []
    for name, word in (("revise-green-1", "first"), ("revise-green-1", "second"), ("verify-green", "third")):
        for suffix in ("exit", "pid"):
            (done / ".tdd" / f"{name}.{suffix}").unlink(missing_ok=True)
        with monkeypatch.context() as finished:
            finished.setattr(os, "getpid", lambda: corpse.pid)
            done_answers.append(launch(done, name, "sh", "-c", f"echo {word} >> ran"))

    nest = tmp_path / "nest"
    nest.mkdir()
    window = ignoring_run_files(nest, {**LIVE_LEAF_WINDOW, **checked_step(nest, committed_head(nest))})
    inner = f"{shlex.quote(sup)} verify-green sh -c 'echo inner >> ran' 2> inner-err; echo $? > inner-code"
    nest_answer = (launch(nest, "verdict-green", "sh", "-c", inner),
                   (nest / "inner-code").read_text().strip(), (nest / "ran").read_text(),
                   "refusing" in (nest / "inner-err").read_text())

    assert (gone_answer, done_answers, (done / "ran").read_text(), nest_answer) == (
        ((0, []), True, True),
        [(0, []), (0, []), (0, [])],
        "first\nsecond\nthird\n",
        ((0, []), "0", "inner\n", False),
    )


def test_cli_refuses_a_launch_while_a_recorded_leaf_is_alive_writing_2_for_another_name_and_none_for_the_same_one_running_nothing_leaving_leaf_owner_and_wait_leaf_answering_2_618(
        monkeypatch, tmp_path, supervise, run_cli):
    import signal
    wait_leaf = importlib.import_module("veri.wait_leaf")
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    monkeypatch.setattr(wait_leaf, "clock", lambda: 1000)
    clean_env(monkeypatch)
    live = f"{os.getpid()} develop-green\n"

    def refused(name):
        work = tmp_path / name
        (work / ".tdd").mkdir(parents=True)
        (work / ".tdd" / "leaf.owner").write_text(live)
        fake_git_only(monkeypatch, work)
        with monkeypatch.context() as timed:
            if name == "develop-green":
                fake_clock(timed)
            code, out, err = run_cli(supervise, [name, "sh", "-c", "echo ran > ran"], cwd=work)
        exit_file = work / ".tdd" / f"{name}.exit"
        return (code, out, err.splitlines()[-1:], exit_file.read_text() if exit_file.exists() else None,
                (work / ".tdd" / "leaf.owner").read_text(), (work / "ran").exists(),
                run_cli(wait_leaf, [name, "0"], cwd=work)[0])

    assert [refused("verdict-green"), refused("develop-green")] == [
        (2, "", [REFUSAL.format("verdict-green", "develop-green", os.getpid())], "2\n", live, False, 2),
        (2, "", [REFUSAL.format("develop-green", "develop-green", os.getpid())], None, live, False, 3),
    ]


def test_cli_refuses_a_verify_red_or_verify_green_launch_with_no_check_earlier_pass_marker_exit_2_naming_the_check_and_launching_nothing_2206(
        monkeypatch, tmp_path, supervise, run_cli):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-2206.md").write_text("# Plan for #2206\n\n- [ ] first step\n")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    answers = {}
    for name in ("verify-red", "verify-green"):
        code, out, err = run_cli(supervise, [name, str(stub)], cwd=tmp_path,
                                 env={"VERI_ISSUE": "2206", "VERI_STEP": "1"})
        answers[name] = (code, out, "check-earlier" in err, (tmp_path / ".tdd" / f"{name}.exit").read_text().strip())

    assert answers == {name: (2, "", True, "2") for name in ("verify-red", "verify-green")}
    assert not started


def test_cli_refuses_a_verify_red_or_verify_green_launch_whose_only_pass_markers_are_for_another_step_or_for_this_step_at_another_head_2206(
        monkeypatch, tmp_path, supervise, run_cli):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-2206.md").write_text("# Plan for #2206\n\n- [ ] first step\n")
    head = "0123456789abcdef0123456789abcdef01234567"
    write_pass_marker(tmp_path, "another step", head)
    write_pass_marker(tmp_path, "first step", "f" * 40)
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    answers = {}
    for name in ("verify-red", "verify-green"):
        code, out, err = run_cli(supervise, [name, str(stub)], cwd=tmp_path,
                                 env={"VERI_ISSUE": "2206", "VERI_STEP": "1"})
        answers[name] = (code, out, "check-earlier" in err)

    assert answers == {name: (2, "", True) for name in ("verify-red", "verify-green")}
    assert not started


def test_cli_launches_verify_red_and_verify_green_with_a_current_pass_marker_and_every_other_leaf_name_with_no_marker_2206(
        monkeypatch, tmp_path, supervise, run_cli):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-2206.md").write_text("# Plan for #2206\n\n- [ ] first step\n")
    head = "0123456789abcdef0123456789abcdef01234567"
    marker = tmp_path / importlib.import_module("frozen_record").pass_marker_path("first step")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    def answer(name):
        code, out, err = run_cli(supervise, [name, str(stub)], cwd=tmp_path,
                                 env={"VERI_ISSUE": "2206", "VERI_STEP": "1"})
        return code, bool(started), "refusing" in err

    write_pass_marker(tmp_path, "first step", head)
    answers = {}
    for name in ("verify-red", "verify-green"):
        started.clear()
        answers[name] = answer(name)
    marker.unlink()
    for name in ("develop-red", "revise-red-1", "verify-pin", "verify-refactor", "verdict-red"):
        started.clear()
        answers[name] = answer(name)

    assert answers == {name: (0, True, False) for name in answers} and len(answers) == 7


def test_cli_gates_a_verify_red_or_verify_green_launch_given_the_step_as_its_ledger_text_on_that_texts_pass_marker_2206(
        monkeypatch, tmp_path, supervise, run_cli):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-2206.md").write_text("# Plan for #2206\n\n- [ ] first step\n")
    head = "0123456789abcdef0123456789abcdef01234567"
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    def answer(name):
        started.clear()
        code, out, err = run_cli(supervise, [name, str(stub)], cwd=tmp_path,
                                 env={"VERI_ISSUE": "2206", "VERI_STEP": "first step"})
        return code, bool(started), "check-earlier" in err

    unmarked = {name: answer(name) for name in ("verify-red", "verify-green")}
    write_pass_marker(tmp_path, "first step", head)
    marked = {name: answer(name) for name in ("verify-red", "verify-green")}

    assert unmarked == {name: (2, False, True) for name in unmarked}
    assert marked == {name: (0, True, False) for name in marked}


def test_cli_refuses_a_verify_red_or_verify_green_launch_whose_veri_step_is_unset_or_resolves_to_no_ledger_step_exit_2_naming_the_check_and_launching_nothing_2206(
        monkeypatch, tmp_path, supervise, run_cli):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-2206.md").write_text("# Plan for #2206\n\n- [ ] first step\n")
    head = "0123456789abcdef0123456789abcdef01234567"
    write_pass_marker(tmp_path, "first step", head)
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    answers = {}
    for name in ("verify-red", "verify-green"):
        for label, step in (("unset", None), ("no-such-text", "no such step"), ("past-the-end", "9")):
            env = {"VERI_ISSUE": "2206", **({} if step is None else {"VERI_STEP": step})}
            code, out, err = run_cli(supervise, [name, str(stub)], cwd=tmp_path, env=env)
            answers[name, label] = (code, out, "check-earlier" in err)

    assert answers == {(name, label): (2, "", True) for name in ("verify-red", "verify-green")
                       for label in ("unset", "no-such-text", "past-the-end")}
    assert not started


def test_cli_refuses_a_launch_while_a_stop_at_leaf_is_pending_exiting_2_starting_no_leaf_writing_no_pid_and_appending_one_launch_refused_event_2549(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "stop").write_text("at-leaf\n")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-red", str(stub)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert err.splitlines()[-1:] == ["supervise: refusing to launch develop-red: a stop (at-leaf) is pending"], err
    assert bool(started) is False, err
    assert (tmp_path / ".tdd" / "develop-red.exit").read_text() == "2\n"
    assert (tmp_path / ".tdd" / "develop-red.pid").exists() is False
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert "at-leaf" in records[0]["reason"], records


def test_cli_refuses_a_launch_while_a_stop_now_is_pending_exiting_2_starting_no_leaf_writing_no_pid_and_appending_one_launch_refused_event_2549(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "stop").write_text("now\n")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-red", str(stub)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert err.splitlines()[-1:] == ["supervise: refusing to launch develop-red: a stop (now) is pending"], err
    assert bool(started) is False, err
    assert (tmp_path / ".tdd" / "develop-red.exit").read_text() == "2\n"
    assert (tmp_path / ".tdd" / "develop-red.pid").exists() is False
    records = events.records(tmp_path)
    assert [r["event"] for r in records] == ["launch-refused"], records
    assert "now" in records[0]["reason"], records


def test_cli_launches_the_leaf_as_usual_while_a_stop_at_ledger_is_pending_refusing_nothing_2549(
        monkeypatch, tmp_path, supervise, run_cli, events):
    clean_env(monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "stop").write_text("at-ledger\n")
    stub = tmp_path / "claude"
    started = spy_leaf_start(monkeypatch, tmp_path, supervise)

    code, out, err = run_cli(supervise, ["develop-red", str(stub)], cwd=tmp_path)

    assert code == 0, err
    assert "refusing to launch" not in err, err
    assert bool(started) is True, err
    assert (tmp_path / ".tdd" / "develop-red.exit").read_text() == "0\n"
    assert [r for r in events.records(tmp_path) if r["event"] == "launch-refused"] == []
