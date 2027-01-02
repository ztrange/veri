"""In-process cases for veri/workqueue.py: the queue rewrites of `start`, `done`, `park` and `assign`."""
import importlib
import os
import time

import pytest
from workqueue_support import (
    PS_STARTED,
    USAGE,
    no_ambient_tunables,  # noqa: F401
    queue_tree,
)


@pytest.fixture
def workqueue():
    return importlib.import_module("veri.workqueue")


def test_start_done_park_rewrite_every_matching_line_in_place_as_four_tab_fields_and_rename_the_temp_file_with_mv(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    tmp = tmp_path / ".tdd" / ("workqueue.tmp.%d" % os.getpid())
    queue.parent.mkdir()
    moves = []
    mv_status = [0]

    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if list(args[:1]) == ["mv"]:
            moves.append(list(args))
            if mv_status[0] == 0:
                os.replace(args[1], args[2])
            return (mv_status[0], "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})

    def run(argv):
        moves.clear()
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    queue.write_bytes(b"alpha\t12\tqueued\t\nbeta\t12\tqueued\t\nalpha\t12\tqueued\told\n\n"
                      b"alpha\t13\trunning\t\nalpha\t14\trunning\tx\ty\tz\nalpha\t15\tqueued\t")
    assert run(["start", "alpha", "12", "junk"]) == (0, "", "")
    assert moves == [["mv", str(tmp), str(queue)]]
    assert queue.read_bytes() == (b"alpha\t12\trunning\t\nbeta\t12\tqueued\t\nalpha\t12\trunning\t\n\t\t\t\n"
                                  b"alpha\t13\trunning\t\nalpha\t14\trunning\tx\ty\tz\nalpha\t15\tqueued\t\n")
    assert run(["done", "alpha", "13", "abc123"]) == (0, "", "")
    assert run(["park", "alpha", "14", "flaky ci"]) == (0, "", "")
    after = (b"alpha\t12\trunning\t\nbeta\t12\tqueued\t\nalpha\t12\trunning\t\n\t\t\t\n"
             b"alpha\t13\tmerged\tabc123\nalpha\t14\tparked\tflaky ci\nalpha\t15\tqueued\t\n")
    assert queue.read_bytes() == after
    assert not tmp.exists()

    assert run(["park", "beta", "12", "flaky"]) == (1, "", "workqueue.sh: beta holds no running item for issue 12\n")
    assert moves == []
    assert not tmp.exists()
    assert queue.read_bytes() == after

    for status, code in ((5, 2), (1, 1)):
        mv_status[0] = status
        assert run(["done", "alpha", "12", "def456"]) == (code, "", "")
        assert moves == [["mv", str(tmp), str(queue)]]
        assert queue.read_bytes() == after
        assert tmp.read_bytes() == after.replace(b"alpha\t12\trunning\t\n", b"alpha\t12\tmerged\tdef456\n")
        tmp.unlink()


def test_the_rewrite_reads_fields_as_bash_read_does_and_a_signalled_mv_returns_2(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    tmp = tmp_path / ".tdd" / ("workqueue.tmp.%d" % os.getpid())
    queue.parent.mkdir()
    mv_status = [0]

    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if list(args[:1]) == ["mv"]:
            if mv_status[0] == 0:
                os.replace(args[1], args[2])
            return (mv_status[0], "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})
    queue.write_bytes(b"\talpha\t12\tqueued\tn\t\nalpha\t\t13\tqueued\tx\t\ty\t\nalpha\t14\tqueued\tc\rd\r\n")
    assert workqueue.main(["start", "alpha", "12"]) == 0
    assert queue.read_bytes() == b"alpha\t12\trunning\t\nalpha\t13\tqueued\tx\t\ty\nalpha\t14\tqueued\tc\rd\r\n"
    mv_status[0] = -15
    assert workqueue.main(["start", "alpha", "13"]) == 2
    assert tmp.read_bytes() == b"alpha\t12\trunning\t\nalpha\t13\trunning\t\nalpha\t14\tqueued\tc\rd\r\n"
    assert capsys.readouterr() == ("", "")


def test_start_done_park_refuse_a_tabbed_park_reason_before_the_lock_and_return_1_on_a_missing_argument_or_queue_file(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    lock = tmp_path / ".tdd" / "workqueue.lock"
    tmp = tmp_path / ".tdd" / ("workqueue.tmp.%d" % os.getpid())
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if list(args[:1]) == ["mv"]:
            os.replace(args[1], args[2])
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    assert run(["start", "alpha", "12"])[:2] == (1, "")
    assert (tmp_path / ".tdd").is_dir()
    assert not queue.exists()
    assert not lock.exists()

    before = b"alpha\t12\tqueued\t\nalpha\t13\trunning\t\n"
    queue.write_bytes(before)
    lock.mkdir()
    refused = (2, "", "workqueue.sh: a park reason may not hold a tab or a newline\n" + USAGE)
    assert run(["park", "alpha", "13", "a\tb"]) == refused
    assert run(["park", "alpha", "13", "a\nb"]) == refused
    assert run(["park", "alpha", "13"])[:2] == (2, "")
    assert queue.read_bytes() == before
    assert not tmp.exists()
    lock.rmdir()

    assert run(["start"])[:2] == (2, "")
    assert not tmp.exists()
    assert run(["start", "alpha"])[:2] == (2, "")
    assert not tmp.exists()
    assert run(["start", "beta"]) == (2, "", USAGE)
    assert not tmp.exists()
    assert queue.read_bytes() == before
    assert not lock.exists()
    queue.write_bytes(b"")
    assert run(["start"]) == (2, "", USAGE)
    assert not tmp.exists()
    queue.write_bytes(before)

    assert run(["done", "alpha", "13", "a\tb\nc"]) == (0, "", "")
    assert queue.read_bytes() == b"alpha\t12\tqueued\t\nalpha\t13\tmerged\ta\tb\nc\n"
    queue.write_bytes(before)
    assert run(["start", "alpha", "12"]) == (0, "", "")
    assert run(["park", "alpha", "12", ""]) == (0, "", "")
    assert queue.read_bytes() == b"alpha\t12\tparked\t\nalpha\t13\trunning\t\n"
    assert not tmp.exists()
    assert not lock.exists()


def test_start_done_park_keep_a_last_queue_line_that_has_no_trailing_newline_issue_777(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()

    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (0, "worktree %s\n" % tmp_path, "")
        if list(args[:1]) == ["mv"]:
            os.replace(args[1], args[2])
            return (0, "", "")
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    queue.write_bytes(b"alpha\t13\trunning\t\nalpha\t12\tqueued\t")
    assert run(["start", "alpha", "12"]) == (0, "", "")
    assert queue.read_bytes().splitlines() == [b"alpha\t13\trunning\t", b"alpha\t12\trunning\t"]

    queue.write_bytes(b"alpha\t12\tqueued\t\nalpha\t13\trunning\t")
    assert run(["done", "alpha", "13", "abc123"]) == (0, "", "")
    assert queue.read_bytes().splitlines() == [b"alpha\t12\tqueued\t", b"alpha\t13\tmerged\tabc123"]

    queue.write_bytes(b"alpha\t13\trunning\t\nbeta\t14\tqueued\t")
    assert run(["park", "alpha", "13", "flaky"]) == (0, "", "")
    assert queue.read_bytes().splitlines() == [b"alpha\t13\tparked\tflaky", b"beta\t14\tqueued\t"]


def test_assign_keeps_a_last_queue_line_that_has_no_trailing_newline_issue_777(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()

    def answer(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            return (0, "worktree %s\n" % tmp_path, "")
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": answer, **PS_STARTED})

    queue.write_bytes(b"alpha\t12\tqueued\t")
    assert workqueue.main(["assign", "alpha", "13", "14"]) == 0
    assert capsys.readouterr() == ("", "")
    assert queue.read_bytes().splitlines() == [b"alpha\t12\tqueued\t", b"alpha\t13\tqueued\t", b"alpha\t14\tqueued\t"]


def test_start_done_and_park_through_the_cli_rewrite_only_that_workers_line_moving_it_to_running_merged_or_parked(tmp_path, fake_processes, run_cli, workqueue):
    queue = queue_tree(tmp_path, fake_processes)
    queue.write_bytes(b"alpha\t12\tparked\tsecond bail\nbeta\t4\tqueued\t\nbeta\t12\tqueued\t\nalpha\t12\tqueued\t\nalpha\t7\tqueued\t\n")
    assert run_cli(workqueue, ["start", "alpha", "12"]) == (0, "", "")
    assert queue.read_bytes() == b"alpha\t12\tparked\tsecond bail\nbeta\t4\tqueued\t\nbeta\t12\tqueued\t\nalpha\t12\trunning\t\nalpha\t7\tqueued\t\n"

    queue.write_bytes(b"beta\t4\trunning\t\nbeta\t12\trunning\t\nalpha\t12\trunning\t\nalpha\t7\tqueued\t\n")
    assert run_cli(workqueue, ["done", "alpha", "12", "abc1234"]) == (0, "", "")
    assert queue.read_bytes() == b"beta\t4\trunning\t\nbeta\t12\trunning\t\nalpha\t12\tmerged\tabc1234\nalpha\t7\tqueued\t\n"

    queue.write_bytes(b"beta\t4\trunning\t\nbeta\t12\trunning\t\nalpha\t12\trunning\t\nalpha\t7\tqueued\t\n")
    assert run_cli(workqueue, ["park", "alpha", "12", "second bail"]) == (0, "", "")
    assert queue.read_bytes() == b"beta\t4\trunning\t\nbeta\t12\trunning\t\nalpha\t12\tparked\tsecond bail\nalpha\t7\tqueued\t\n"


@pytest.mark.parametrize("argv, stderr", [
    (["start", "beta", "12"], "workqueue.sh: beta holds no queued item for issue 12\n"),
    (["done", "beta", "13", "abc1234"], "workqueue.sh: beta holds no running item for issue 13\n"),
    (["park", "beta", "13", "second bail"], "workqueue.sh: beta holds no running item for issue 13\n"),
    (["start", "alpha", "13"], "workqueue.sh: alpha holds no queued item for issue 13\n"),
    (["done", "alpha", "12", "abc1234"], "workqueue.sh: alpha holds no running item for issue 12\n"),
    (["park", "alpha", "12", "second bail"], "workqueue.sh: alpha holds no running item for issue 12\n"),
])
def test_start_done_and_park_through_the_cli_naming_another_workers_item_or_an_item_in_the_wrong_state_exit_1_and_leave_the_queue_byte_identical(argv, stderr, tmp_path, fake_processes, run_cli, workqueue):
    queue = queue_tree(tmp_path, fake_processes)
    before = b"alpha\t12\tqueued\t\nalpha\t13\trunning\t\n"
    queue.write_bytes(before)
    assert run_cli(workqueue, argv) == (1, "", stderr)
    assert queue.read_bytes() == before
    assert sorted(path.name for path in queue.parent.iterdir()) == ["workqueue"]


def test_after_assign_start_done_park_and_refused_calls_through_the_cli_every_issue_ever_assigned_is_still_a_line(tmp_path, fake_processes, run_cli, workqueue):
    queue = queue_tree(tmp_path, fake_processes)
    for call in ("assign alpha 12 7", "assign beta 30", "assign beta 12", "start alpha 12",
                 "start beta 7", "done alpha 12 abc1234", "start alpha 7", "done alpha 7",
                 "park alpha 7 why", "park alpha 30 why", "start beta 30", "frobnicate beta 30"):
        run_cli(workqueue, call.split(" "))
    held = {line.split("\t")[1] for line in queue.read_text().splitlines()}
    assert {"12", "7", "30"} <= held
