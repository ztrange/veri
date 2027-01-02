"""In-process cases for veri/supervise.py, the module supervise.sh is a shim over."""
import importlib
import os
import pathlib
import subprocess

import pytest
from supervise_unit_support import (
    clean_env,
    leaf_launched,
    work_tree_hashes_to_tree,  # noqa: F401
)
from veri import launch_gates, leaf_watch

SCRIPTS = pathlib.Path(__file__).resolve().parents[3]


USAGE = b"usage: supervise.sh <name> <cmd> [args...]\n"


@pytest.fixture
def supervise():
    return importlib.import_module("veri.supervise")


def test_cli_refuses_no_argument_an_empty_name_and_a_name_alone_through_run_cli_with_exit_2_its_usage_line_nothing_on_stdout_and_no_tdd(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    usage = USAGE.decode()

    answers = [(argv, run_cli(supervise, argv, cwd=tmp_path)) for argv in ([], [""], ["develop-red"])]

    assert answers == [
        ([], (2, "", usage)),
        ([""], (2, "", usage)),
        (["develop-red"], (2, "", "supervise: missing <cmd>\n" + usage)),
    ]
    assert calls == []
    assert sorted(os.listdir(tmp_path)) == []


def test_cli_refuses_a_kill_poll_that_is_not_a_number_through_run_cli_with_exit_2_one_stderr_line_naming_it_and_its_value_starting_nothing(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    calls = fake_processes()
    clean_env(monkeypatch, VERI_TIMEOUT="900")

    answers = [run_cli(supervise, ["develop-red", "true"], env={"VERI_KILL_POLL": value}, cwd=tmp_path)
               for value in ("fast", "1e3")]

    assert answers == [
        (2, "", "supervise: VERI_KILL_POLL must be a non-negative number: fast\n"),
        (2, "", "supervise: VERI_KILL_POLL must be a non-negative number: 1e3\n"),
    ]
    assert calls == []
    assert sorted(os.listdir(tmp_path)) == []


def test_header_names_the_watchdogs_clock_source_and_why_it_pauses_while_the_machine_is_suspended_for_macos_and_linux_472():
    import re
    header = []
    for line in (SCRIPTS / "supervise.sh").read_text().splitlines()[1:]:
        if not line.startswith("#"):
            break
        header.append(re.sub(r"^# ?", "", line))
    text = " ".join(header)
    claims = {
        "clock-source": r"monotonic",
        "macos": r"macOS.{0,200}(suspend|sleep)|(suspend|sleep).{0,200}macOS",
        "linux": r"Linux.{0,200}(suspend|sleep)|(suspend|sleep).{0,200}Linux",
        "pauses-in-suspend": r"(not advance|stop[a-z]* advancing|pause[a-z]*|stand[a-z]* still|stop[a-z]*).{0,160}(suspend|asleep|sleep)",
    }
    assert [name for name, pattern in claims.items() if not re.search(pattern, text)] == []


def test_cli_refuses_a_develop_green_launch_on_a_step_whose_red_launch_has_no_pass_verdict_after_it_reading_past_an_invalid_utf_8_byte_in_the_events_log(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    fake_processes()
    monkeypatch.setattr(importlib.import_module("process_tree"), "captured", lambda *args: subprocess.CompletedProcess(list(args), 128, "", ""))
    clean_env(monkeypatch, VERI_TIMEOUT="900", VERI_STEP="1")
    log = tmp_path / ".tdd" / "events.jsonl"
    launch = b'{"event": "launch", "phase": "red", "step": 1}\n'
    verdict = b'{"event": "verdict", "phase": "red", "step": 1, "verdict": "PASS"}\n'

    log.write_bytes(b'{"note": "bad \xff byte"}\n' + launch)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)
    assert (code, err) == (2, "supervise: refusing to launch develop-green: step 1 has no verify-red PASS after its latest red leaf\n")

    log.write_bytes(b'{"note": "bad \xff byte"}\n' + launch + verdict)
    leaf_launched(monkeypatch, fake_processes, {}, lambda: (tmp_path / ".tdd" / "develop-green.rc").write_text("0\n"))
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    code, _, err = run_cli(supervise, ["develop-green", "true"], cwd=tmp_path)
    assert (code, err.splitlines()[-1]) == (0, "supervise[develop-green]: success"), "the green launch after a PASS"


def test_a_red_leafs_edit_to_the_pytest_leg_is_restored_with_a_production_file_restored_event_like_a_veri_module_in_veris_own_tree_4262(
        monkeypatch, tmp_path, supervise, run_cli, fake_processes):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    leg, module = "skills/tdd/scripts/tests/leg/pytest_leg.py", "skills/tdd/scripts/veri/full_run_lock.py"
    for path in (leg, module):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(b"before\n")

    def edit_and_finish():
        for path in (leg, module):
            (tmp_path / path).write_bytes(b"the red leaf's edit\n")
        (tmp_path / ".tdd" / "develop-red.rc").write_text("0\n")

    leaf_launched(monkeypatch, fake_processes, {"git ls-files -m -z": (0, f"{leg}\0{module}\0", "")}, edit_and_finish)
    events = []
    monkeypatch.setattr(launch_gates, "mark", lambda role, env, *fields: events.append(fields))
    monkeypatch.setattr(launch_gates, "answered", lambda *_args: None)
    monkeypatch.setattr(supervise, "drop_records", lambda *_args: None)
    monkeypatch.setattr(os, "killpg", lambda *_: None)
    monkeypatch.setattr(os, "kill", lambda *_: None)
    monkeypatch.setattr(leaf_watch.time, "sleep", lambda _s: None)

    run_cli(supervise, ["develop-red", "true"], cwd=tmp_path)

    assert [(tmp_path / path).read_bytes() for path in (leg, module)] == [b"before\n", b"before\n"]
    assert [e for e in events if e[0] == "production-file-restored"] == [
        ("production-file-restored", "name=develop-red", f"file={leg}"),
        ("production-file-restored", "name=develop-red", f"file={module}")]
