"""In-process cases for veri/ready_check.py: the tier run rows."""
import importlib
import json
import os

import pytest
from ready_check_support import (
    PROBE,
    TIERS,
    check,
    holding,
    outside_this_repository,  # noqa: F401
    probe_answer,
)


@pytest.fixture
def ready_check():
    return importlib.import_module("veri.ready_check")


def calls_in(fake, prefix):
    """(argv, cwd) of each call whose command line starts with <prefix>."""
    return [(argv, kwargs.get("cwd")) for argv, kwargs in fake.seen
            if " ".join([os.path.basename(argv[0]), *map(str, argv[1:])]).startswith(prefix)]


def test_issue_4088_each_resolved_tier_runs_in_a_detached_worktree_of_the_default_tip_through_detach_command_and_prints_an_ok_tier_run_row(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    lines = out.splitlines()

    for tier, command in (("fast", ["sh", "-c", "make unit"]), ("all", ["sh", "-c", "make test"])):
        wt = str(tmp_path / ".tdd" / f"ready-{tier}")
        assert any(row.startswith(f"ok    {tier} tier run") for row in lines), (tier, lines)
        added = [argv for argv, _ in calls_in(fake, "git worktree add") if wt in argv]
        assert added and "--detach" in added[0] and added[0][-1] == "c0ffee", fake.calls
        assert "git rev-parse --verify --quiet refs/remotes/origin/main^{commit}" in fake.calls, fake.calls
        starts = calls_in(fake, f"detach-command.sh start ready-{tier} ")
        assert [(argv[3:], cwd) for argv, cwd in starts] == [(command, wt)], fake.calls
        assert [cwd for _, cwd in calls_in(fake, f"detach-command.sh wait ready-{tier}")] == [wt], fake.calls
    assert (code, lines[-1]) == (0, "ready")


def writing_output(tier, text):
    """A detach-command.sh start answer that leaves <text> as ready-<tier>'s output in its working directory."""
    def start(line, cwd=None, **kwargs):
        with open(os.path.join(cwd, ".tdd", f"ready-{tier}.out"), "w") as out:
            out.write(text)
        return 0, "", ""
    return start


def tier_run_line(lines, tier):
    return next((line for line in lines if f"{tier} tier run" in line), None)


def test_issue_4088_a_tier_exiting_non_zero_fails_its_row_carrying_the_exit_code_and_the_outputs_last_non_empty_line(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **TIERS, **{
        "detach-command.sh start ready-fast": writing_output("fast", "collected 3 items\nFAILED tests/test_x.py::test_y\n\n  \n"),
        "detach-command.sh wait ready-fast": (1, "7\n", "")})

    row = tier_run_line(lines, "fast")
    assert row is not None and row.startswith("fail  fast tier run"), lines
    assert "exit 7" in row and row.endswith("FAILED tests/test_x.py::test_y"), row
    assert tier_run_line(lines, "all").startswith("ok    all tier run"), lines
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


def test_issue_4088_each_tier_run_row_carries_its_wall_time_in_whole_seconds_whether_it_passed_or_failed(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    import types
    clock = iter([1000.0, 1042.6, 2000.0, 2003.2])
    monkeypatch.setattr(ready_check, "time", types.SimpleNamespace(time=lambda: next(clock), monotonic=lambda: 0.0), raising=False)
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **TIERS, **{
        "detach-command.sh wait ready-all": (1, "1\n", "")})

    assert tier_run_line(lines, "fast") == "ok    fast tier run (42s)", lines
    assert tier_run_line(lines, "all").startswith("fail  all tier run (3s): exit 1"), lines
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


@pytest.mark.parametrize("unresolved", [3, 2])
def test_issue_4088_a_tier_that_resolves_to_nothing_prints_no_tier_run_row_and_starts_no_worktree_or_command(ready_check, run_cli, fake_processes, tmp_path, unresolved):
    fake = fake_processes.answers(holding(**{**TIERS, "detect-test-command.sh --tier all": (unresolved, "", "")}))
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    lines = out.splitlines()

    assert tier_run_line(lines, "all") is None, lines
    assert tier_run_line(lines, "fast").startswith("ok    fast tier run"), lines
    assert not [c for c in fake.calls if "ready-all" in c], fake.calls
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


def test_issue_4088_a_red_tiers_whole_output_is_kept_at_tdd_ready_tier_out_in_the_main_working_tree(ready_check, run_cli, fake_processes, tmp_path):
    output = "collected 3 items\n\nFAILED tests/test_x.py::test_y - assert 1 == 2\n1 failed\n"
    check(ready_check, run_cli, fake_processes, tmp_path, **TIERS, **{
        "detach-command.sh start ready-all": writing_output("all", output), "detach-command.sh wait ready-all": (1, "1\n", "")})

    assert (tmp_path / ".tdd" / "ready-all.out").read_text() == output
    assert not (tmp_path / ".tdd" / "ready-fast.out").exists()


def test_issue_4088_a_green_tier_leaves_no_tdd_ready_tier_out_in_the_main_working_tree_removing_an_older_one(ready_check, run_cli, fake_processes, tmp_path):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "ready-fast.out").write_text("an earlier red run\n")

    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **TIERS)

    assert (code, lines[-1]) == (0, "ready")
    assert not (tmp_path / ".tdd" / "ready-fast.out").exists()


def test_issue_4088_a_tier_still_running_at_waits_bound_prints_waiting_on_it_last_exits_3_and_leaves_its_worktree(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**TIERS, **{"detach-command.sh wait ready-fast": (3, "", "")}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})
    lines = out.splitlines()

    assert (code, lines[-1]) == (3, "waiting on ready-fast"), lines
    assert not [line for line in lines if line == "ready" or line.startswith("not ready")], lines
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(tmp_path / ".tdd" / "ready-fast") in argv], fake.calls


def test_issue_4088_a_re_run_while_a_tier_is_still_running_waits_on_that_run_and_reports_its_exit_and_wall_time(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    import types
    clock = iter([1000.0, 1100.4, 1100.4, 1105.0])
    monkeypatch.setattr(ready_check, "time", types.SimpleNamespace(time=lambda: next(clock), monotonic=lambda: 0.0), raising=False)
    fake_processes.answers(holding(**TIERS, **{"detach-command.sh wait ready-fast": (3, "", ""), "git worktree list": listing(tmp_path),
                                               "detach-command.sh start ready-fast": running_suite("fast")}))
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    first, _, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    fake = fake_processes.answers(holding(**TIERS, **{"detach-command.sh wait ready-fast": (1, "4\n", ""), "git worktree list": listing(tmp_path, "fast"),
                                                      LSTART: (0, STARTED + "\n", "")}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    lines = out.splitlines()

    assert first == 3
    assert not calls_in(fake, "detach-command.sh start ready-fast"), fake.calls
    assert not [argv for argv, _ in calls_in(fake, "git worktree add") if str(tmp_path / ".tdd" / "ready-fast") in argv], fake.calls
    assert calls_in(fake, "detach-command.sh wait ready-fast"), fake.calls
    assert tier_run_line(lines, "fast").startswith("fail  fast tier run (100s): exit 4"), lines
    assert tier_run_line(lines, "all") == "ok    all tier run (4s)", lines
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


def test_issue_4088_a_tier_whose_run_died_without_recording_an_exit_fails_its_row_saying_no_answer_was_obtained(ready_check, run_cli, fake_processes, tmp_path):
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **TIERS, **{"detach-command.sh wait ready-all": (2, "", "")})

    row = tier_run_line(lines, "all")
    assert row.startswith("fail  all tier run (") and row.endswith(
        "s): no answer was obtained (exit 2 from detach-command.sh wait ready-all)"), row
    assert (code, lines[-1]) == (1, "not ready — 1 rows to fix")


def test_issue_4088_both_tiers_share_one_wait_bound_per_call_the_second_waiting_only_what_the_first_left(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    import time
    import types
    ticks = iter([0.0, 0.0, 0.0, 0.0])
    monkeypatch.setattr(ready_check, "time", types.SimpleNamespace(time=time.time, monotonic=lambda: next(ticks, 400.0)), raising=False)
    fake = fake_processes.answers(holding(**TIERS))
    run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    assert [argv[3:] for argv, _ in calls_in(fake, "detach-command.sh wait ready-fast")] == [["560"]], fake.calls
    assert [argv[3:] for argv, _ in calls_in(fake, "detach-command.sh wait ready-all")] == [["160"]], fake.calls


def test_issue_4088_one_deadline_from_the_calls_start_bounds_the_permission_probe_and_both_tiers(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    import time
    import types
    ticks = iter([0.0])
    monkeypatch.setattr(ready_check, "time", types.SimpleNamespace(time=time.time, monotonic=lambda: next(ticks, 400.0)), raising=False)
    timeouts = []

    def probe(line, **kwargs):
        timeouts.append(kwargs.get("timeout"))
        return probe_answer()(line, **kwargs)
    fake = fake_processes.answers(holding(**TIERS, **{PROBE: probe}))
    run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    assert timeouts == [160], timeouts
    assert [argv[3:] for argv, _ in calls_in(fake, "detach-command.sh wait ready-fast")] == [["160"]], fake.calls
    assert [argv[3:] for argv, _ in calls_in(fake, "detach-command.sh wait ready-all")] == [["160"]], fake.calls


def test_issue_4088_a_tiers_wall_time_ends_when_its_command_recorded_its_exit_not_when_a_later_call_read_it(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    import types
    clock = iter([1000.0, 5000.0])
    monkeypatch.setattr(ready_check, "time", types.SimpleNamespace(time=lambda: next(clock, 5004.0), monotonic=lambda: 0.0), raising=False)

    def recorded_at_1030(line, cwd=None, **kwargs):
        exit_file = os.path.join(cwd, ".tdd", "ready-fast.exit")
        with open(exit_file, "w") as f:
            f.write("0\n")
        os.utime(exit_file, (1030.0, 1030.0))
        return 0, "", ""
    code, lines = check(ready_check, run_cli, fake_processes, tmp_path, **TIERS, **{"detach-command.sh wait ready-fast": recorded_at_1030})

    assert tier_run_line(lines, "fast") == "ok    fast tier run (30s)", lines
    assert tier_run_line(lines, "all") == "ok    all tier run (4s)", lines


@pytest.mark.parametrize("failing, said", [
    ({"git rev-parse --verify": (1, "", "")}, "refs/remotes/origin/main"),
    ({"git worktree add": (128, "", "fatal: invalid reference: c0ffee\n")}, "fatal: invalid reference: c0ffee")])
def test_issue_4088_a_default_tip_that_does_not_resolve_or_a_failing_worktree_add_fails_the_row_starting_and_creating_nothing(ready_check, run_cli, fake_processes, tmp_path, failing, said):
    fake = fake_processes.answers(holding(**TIERS, **failing))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})
    lines = out.splitlines()

    row = tier_run_line(lines, "fast")
    assert row is not None and row.startswith("fail  fast tier run: no answer was obtained") and said in row, lines
    assert not calls_in(fake, "detach-command.sh start"), fake.calls
    assert not (tmp_path / ".tdd" / "ready-fast").exists() and not (tmp_path / ".tdd" / "ready-all").exists()
    assert code == 1


def listing(tmp_path, *tiers):
    """`git worktree list --porcelain`'s answer: the main tree and a detached tier worktree per <tiers>."""
    text = f"worktree {tmp_path}\nHEAD c0ffee\nbranch refs/heads/main\n\n"
    for tier in tiers:
        text += f"worktree {tmp_path / '.tdd' / ('ready-' + tier)}\nHEAD c0ffee\ndetached\n\n"
    return 0, text, ""


def test_issue_4088_a_plain_directory_left_at_a_tier_worktrees_path_is_not_reused_and_fails_the_row_naming_it(ready_check, run_cli, fake_processes, tmp_path):
    left = tmp_path / ".tdd" / "ready-fast" / ".tdd"
    left.mkdir(parents=True)
    (left / "ready-fast.began").write_text("1000.0")
    (left / "ready-fast.exit").write_text("0\n")
    fake = fake_processes.answers(holding(**TIERS, **{"git worktree list": listing(tmp_path)}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})
    lines = out.splitlines()

    row = tier_run_line(lines, "fast")
    assert row.startswith("fail  fast tier run:") and str(tmp_path / ".tdd" / "ready-fast") in row, lines
    assert not calls_in(fake, "detach-command.sh start ready-fast") and not calls_in(fake, "detach-command.sh wait ready-fast"), fake.calls
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(tmp_path / ".tdd" / "ready-fast") in argv], fake.calls
    assert (left / "ready-fast.began").read_text() == "1000.0"
    assert code == 1


@pytest.mark.parametrize("changed", [{"git rev-parse --verify": (0, "beef00\n", "")},
                                     {"detect-test-command.sh --tier fast": (0, "make unit-fast\n", "")}])
def test_issue_4088_a_tier_worktree_left_for_another_tip_or_command_is_not_reused_but_replaced_by_a_fresh_run(ready_check, run_cli, fake_processes, tmp_path, changed):
    wt = str(tmp_path / ".tdd" / "ready-fast")
    fake_processes.answers(holding(**TIERS, **{"detach-command.sh wait ready-fast": (3, "", ""), "git worktree list": listing(tmp_path, "fast"),
                                               "detach-command.sh start ready-fast": ended_suite("fast")}))
    first, _, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})
    fake = fake_processes.answers(holding(**{**TIERS, "git worktree list": listing(tmp_path, "fast"), **changed}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    assert first == 3
    removed = [i for i, (argv, _) in enumerate(fake.seen) if argv[:3] == ["git", "worktree", "remove"] and wt in argv]
    added = [i for i, (argv, _) in enumerate(fake.seen) if argv[:3] == ["git", "worktree", "add"] and wt in argv]
    assert removed and added and removed[0] < added[0], fake.calls
    assert calls_in(fake, "detach-command.sh start ready-fast"), fake.calls
    assert tier_run_line(out.splitlines(), "fast").startswith("ok    fast tier run"), out


def test_issue_4092_ready_check_no_suites_is_accepted_prints_no_tier_run_row_and_runs_no_tier(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    code, out, err = run_cli(ready_check, ["--no-suites", str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    lines = out.splitlines()

    assert (code, lines[-1]) == (0, "ready"), (out, err)
    assert "ok    fast tier" in lines and "ok    all tier" in lines, lines
    assert not [line for line in lines if "tier run" in line], lines
    assert not [c for c in fake.calls if "detach-command.sh" in c or "git worktree" in c], fake.calls


def test_issue_4088_an_exception_after_a_tier_started_exits_2_leaving_its_worktree_and_record_for_the_re_run(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**TIERS, **{"detach-command.sh wait ready-fast": OSError(7, "no detach")}))
    code, _, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    wt = tmp_path / ".tdd" / "ready-fast"
    assert code == 2
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(wt) in argv], fake.calls
    assert (wt / ".tdd" / "ready-fast.record").exists()


def test_issue_4088_an_interrupt_during_a_tiers_start_leaves_its_worktree_and_record_since_the_suite_may_have_started(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**TIERS, **{"detach-command.sh start ready-fast": KeyboardInterrupt()}))
    with pytest.raises(KeyboardInterrupt):
        run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    wt = tmp_path / ".tdd" / "ready-fast"
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(wt) in argv], fake.calls
    assert (wt / ".tdd" / "ready-fast.record").exists()


STARTED = "Mon Nov 16 10:00:00 2026"


LSTART = "ps -o lstart= -p"


def leave_tier(tmp_path, tier="fast", tip="c0ffee", command="make unit", pid=None, started=STARTED, exit_code=None):
    """A tier worktree an earlier call left: its record, and the pid file and exit file detach-command.sh writes."""
    tdd = tmp_path / ".tdd" / f"ready-{tier}" / ".tdd"
    tdd.mkdir(parents=True)
    (tdd / f"ready-{tier}.record").write_text(f"1000.0\n{tip}\n{command}\n")
    if pid is not None:
        (tdd / f"ready-{tier}.pid").write_text(f"{pid}\n{started}\n")
    if exit_code is not None:
        (tdd / f"ready-{tier}.exit").write_text(f"{exit_code}\n")
    return tmp_path / ".tdd" / f"ready-{tier}"


def test_issue_4088_a_stale_tier_worktree_whose_run_still_goes_is_not_removed_and_fails_the_row_naming_it(ready_check, run_cli, fake_processes, tmp_path):
    wt = leave_tier(tmp_path, tip="0ld0ld", pid=os.getpid())
    fake = fake_processes.answers(holding(**TIERS, **{"git worktree list": listing(tmp_path, "fast"), LSTART: (0, STARTED + "\n", "")}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    row = tier_run_line(out.splitlines(), "fast")
    assert row.startswith("fail  fast tier run:") and str(wt) in row, out
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(wt) in argv], fake.calls
    assert not calls_in(fake, "detach-command.sh start ready-fast"), fake.calls


def running_suite(tier):
    """A detach-command.sh start answer that leaves a pid file naming a live process, as a suite still running would."""
    def start(line, cwd=None, **kwargs):
        with open(os.path.join(cwd, ".tdd", f"ready-{tier}.pid"), "w") as pid_file:
            pid_file.write(f"{os.getpid()}\n{STARTED}\n")
        return 0, "", ""
    return start


def ended_suite(tier):
    """A detach-command.sh start answer whose suite has since ended: its pid file names a pid no process holds."""
    def start(line, cwd=None, **kwargs):
        with open(os.path.join(cwd, ".tdd", f"ready-{tier}.pid"), "w") as pid_file:
            pid_file.write(f"999999\n{STARTED}\n")
        return 0, "", ""
    return start


def test_issue_4088_a_wait_answering_2_while_the_suite_still_runs_leaves_its_worktree_and_record(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**TIERS, **{"detach-command.sh start ready-fast": running_suite("fast"),
                                                      "detach-command.sh wait ready-fast": (2, "", ""), LSTART: (0, STARTED + "\n", "")}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    wt = tmp_path / ".tdd" / "ready-fast"
    assert tier_run_line(out.splitlines(), "fast").startswith("fail  fast tier run"), out
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(wt) in argv], fake.calls
    assert (wt / ".tdd" / "ready-fast.record").exists()


def test_issue_4088_a_started_tier_with_no_pid_file_and_no_exit_may_be_running_so_it_is_kept_and_its_row_fails_naming_it(ready_check, run_cli, fake_processes, tmp_path):
    wt = leave_tier(tmp_path)
    fake = fake_processes.answers(holding(**TIERS, **{"git worktree list": listing(tmp_path, "fast")}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    row = tier_run_line(out.splitlines(), "fast")
    assert row.startswith("fail  fast tier run:") and str(wt) in row, out
    assert not calls_in(fake, "detach-command.sh wait ready-fast"), fake.calls
    assert not [argv for argv, _ in calls_in(fake, "git worktree remove") if str(wt) in argv], fake.calls


def test_issue_4088_a_tier_whose_pid_was_reused_by_another_process_died_without_an_answer_and_its_worktree_is_removed(ready_check, run_cli, fake_processes, tmp_path):
    wt = leave_tier(tmp_path, pid=os.getpid(), started="Sun Nov 15 09:00:00 2026")
    fake = fake_processes.answers(holding(**TIERS, **{"git worktree list": listing(tmp_path, "fast"), LSTART: (0, STARTED + "\n", "")}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})

    row = tier_run_line(out.splitlines(), "fast")
    assert row.startswith("fail  fast tier run") and "no answer was obtained" in row, out
    assert not calls_in(fake, "detach-command.sh wait ready-fast"), fake.calls
    assert [argv for argv, _ in calls_in(fake, "git worktree remove") if str(wt) in argv], fake.calls


def test_issue_4088_a_deadline_passed_before_the_tiers_starts_none_and_exits_3_naming_the_tiers_not_started(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    import time
    import types
    ticks = iter([0.0])
    monkeypatch.setattr(ready_check, "time", types.SimpleNamespace(time=time.time, monotonic=lambda: next(ticks, 600.0)), raising=False)
    fake = fake_processes.answers(holding(**TIERS))
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5"})
    lines = out.splitlines()

    assert code == 3, out
    assert lines[-1].startswith("waiting on ready-fast") and "ready-fast" in lines[-1] and "ready-all" in lines[-1], lines
    assert not calls_in(fake, "detach-command.sh start") and not calls_in(fake, "git worktree add"), fake.calls


def test_4856_a_compound_tier_command_starts_through_sh_c_so_and_and_never_reaches_the_tool(ready_check, run_cli,
                                                                                            fake_processes, tmp_path):
    fake = fake_processes.answers(holding(**{"detect-test-command.sh --tier fast": (0, "make lint && make unit\n", ""),
                                             "detect-test-command.sh --tier all": (0, "make lint && make test\n", "")}))
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    for tier, command in (("fast", "make lint && make unit"), ("all", "make lint && make test")):
        starts = calls_in(fake, f"detach-command.sh start ready-{tier} ")
        assert [argv[3:] for argv, _ in starts] == [["sh", "-c", command]], fake.calls
