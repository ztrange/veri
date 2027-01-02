"""In-process cases for veri/workqueue.py, the module workqueue.sh is a shim over."""
import importlib
import subprocess
import sys

import pytest
from workqueue_support import (
    USAGE,
    fake_git,
    no_ambient_tunables,  # noqa: F401
    queue_tree,
)


@pytest.fixture
def workqueue():
    return importlib.import_module("veri.workqueue")


def test_main_refuses_bad_arguments_with_2_and_the_usage_text_and_answers_next_with_nothing_launchable_as_3(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    queue.write_bytes(b"alpha\t12\tqueued\t\n")
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text('[{"number": 12, "state": "OPEN", "body": ""}]')

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    assert run([]) == (2, "", "workqueue.sh: unknown subcommand: \n" + USAGE)
    assert run(["done", "alpha", "12"]) == (2, "", USAGE)
    assert run(["assign", "alpha", "12", "12"]) == (2, "", "workqueue.sh: issue 12 is named twice\n" + USAGE)
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))
    code, out, _ = run(["next", "beta"])
    assert (code, out) == (3, "")


def test_start_naming_no_queued_item_of_the_worker_returns_1_and_leaves_the_main_working_tree_queue_unchanged(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    before = b"alpha\t12\tqueued\t\nalpha\t13\trunning\t\n"
    queue.write_bytes(before)

    code = workqueue.main(["start", "beta", "12"])
    _, err = capsys.readouterr()

    assert (code, err) == (1, "workqueue.sh: beta holds no queued item for issue 12\n")
    assert queue.read_bytes() == before


@pytest.mark.parametrize("answer", [
    subprocess.CompletedProcess([], 128, "", "fatal: not a git repository (or any of the parent directories): .git\n"),
    subprocess.CompletedProcess([], 0, "", ""),
], ids=["git-refused", "git-printed-nothing"])
def test_main_refuses_an_unknown_subcommand_with_2_and_writes_nothing_when_git_names_no_main_working_tree_and_ignores_extra_arguments(answer, tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    def respond(line, **kwargs):
        args = processes.argvs[-1]
        if list(args[:3]) == ["git", "worktree", "list"]:
            if not kwargs.get("capture_output") and kwargs.get("stderr") is None:
                sys.stderr.write(answer.stderr)
            return (answer.returncode, answer.stdout, answer.stderr)
        raise AssertionError("unexpected command: %r" % (args,))

    processes = fake_processes.answers({"": respond})
    monkeypatch.chdir(tmp_path)

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    assert run([]) == (2, "", "workqueue.sh: unknown subcommand: \n" + USAGE)
    assert run(["bogus"]) == (2, "", "workqueue.sh: unknown subcommand: bogus\n" + USAGE)
    assert run(["bogus", "next", "beta"]) == (2, "", "workqueue.sh: unknown subcommand: bogus\n" + USAGE)
    assert run(["alpha", "start", "12"]) == (2, "", "workqueue.sh: unknown subcommand: alpha\n" + USAGE)
    assert list(tmp_path.iterdir()) == []

    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    before = b"alpha\t12\tqueued\t\n"
    queue.write_bytes(before)
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))

    assert run(["start", "beta", "12", "extra"]) == (1, "", "workqueue.sh: beta holds no queued item for issue 12\n")
    assert run(["next", "beta", "extra"])[:2] == (3, "")
    assert queue.read_bytes() == before


def test_show_groups_items_by_worker_in_first_appearance_order_reading_the_worker_with_awks_backslash_escapes(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    assert run(["show"])[:2] == (2, "")

    before = (b"alpha\t12\trunning\t\nbeta\t4\tqueued\t\nalpha\t7\tqueued\tx\n"
              b"a\\tb\t5\tqueued\t\na\\b\t6\tqueued\t\n")
    queue.write_bytes(before)
    grouped = "alpha\n\t12\trunning\n\t7\tqueued\nbeta\n\t4\tqueued\na\\tb\n\t5\tqueued\na\\b\n\t6\tqueued\n"
    assert run(["show"]) == (0, grouped, "")
    assert run(["show", ""]) == (0, grouped, "")
    assert run(["show", "alpha", "extra"]) == (0, "alpha\n\t12\trunning\n\t7\tqueued\n", "")
    assert run(["show", "delta"]) == (0, "", "")
    assert run(["show", "a\\tb"]) == (0, "", "")
    assert run(["show", "a\\\\b"]) == (0, "a\\b\n\t6\tqueued\n", "")
    assert queue.read_bytes() == before


def test_show_reads_short_lines_an_empty_queue_and_every_escape_as_macos_awk_does(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    assert run(["show"]) == (2, "", "awk: can't open file %s\n source line number 1\n" % queue)

    queue.write_bytes(b"")
    assert run(["show"]) == (0, "", "")

    queue.write_bytes(b"alpha\n\nbeta\t4\n")
    assert run(["show"]) == (0, "alpha\n\t\t\n\n\t\t\nbeta\n\t4\t\n", "")

    queue.write_bytes(b"alpha\r\t3\tqueued\n")
    assert run(["show"]) == (0, "alpha\r\n\t3\tqueued\n", "")

    letters = "abfnrtvq"
    queue.write_bytes(b"".join(b"%s\t%d\tqueued\n" % (c.encode(), i) for i, c in enumerate(letters))
                      + b"AB\t20\tqueued\n\x08\t21\tqueued\n\x01\t22\tqueued\n")
    for letter in "afnrtv":
        assert run(["show", "\\" + letter]) == (0, "", ""), letter
    assert run(["show", "\\b"]) == (0, "\x08\n\t21\tqueued\n", "")
    assert run(["show", "\\q"]) == (0, "q\n\t7\tqueued\n", "")
    assert run(["show", "\\101B"]) == (0, "AB\n\t20\tqueued\n", "")
    assert run(["show", "\\8"]) == (0, "\x08\n\t21\tqueued\n", "")
    assert run(["show", "\\010"]) == (0, "\x08\n\t21\tqueued\n", "")
    assert run(["show", "\\401"]) == (0, "\x01\n\t22\tqueued\n", "")
    everything = run(["show"])
    assert run(["show", "\\0"]) == everything
    assert run(["show", "\\400"]) == everything


def test_assign_refuses_short_empty_repeated_or_held_issues_appends_one_queued_line_per_issue_unvalidated_and_fails_outside_a_repository(tmp_path, monkeypatch, capsys, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    lock = tmp_path / ".tdd" / "workqueue.lock"
    queue.parent.mkdir()
    before = b"alpha\t12\tqueued\t\nalpha\t13\trunning\t\nalpha\t14\tmerged\tabc\n\t15\tqueued\t\n"
    queue.write_bytes(before)
    monkeypatch.setenv("VERI_WORKQUEUE_LOCK_WAIT", "0")

    def run(argv):
        code = workqueue.main(argv)
        out, err = capsys.readouterr()
        return code, out, err

    assert run(["assign"]) == (2, "", USAGE)
    assert run(["assign", "beta"]) == (2, "", USAGE)
    assert queue.read_bytes() == before

    lock.mkdir()
    assert run(["assign", "beta", "16", ""]) == (2, "", "workqueue.sh: an issue argument is empty\n" + USAGE)
    assert run(["assign", "beta", "16", "16"]) == (2, "", "workqueue.sh: issue 16 is named twice\n" + USAGE)
    assert lock.is_dir()
    lock.rmdir()

    assert run(["assign", "beta", "16", "12"]) == (2, "", "workqueue.sh: issue 12 is already queued\n")
    assert run(["assign", "beta", "13"]) == (2, "", "workqueue.sh: issue 13 is already running\n")
    assert queue.read_bytes() == before
    assert not lock.exists()

    assert run(["assign", "beta", "012", "14", "15", "foo"]) == (0, "", "")
    assert run(["assign", "", "5"]) == (0, "", "")
    assert queue.read_bytes() == before + (b"beta\t012\tqueued\t\nbeta\t14\tqueued\t\nbeta\t15\tqueued\t\n"
                                           b"beta\tfoo\tqueued\t\n\t5\tqueued\t\n")
    queue.write_bytes(b"alpha\t12\tmerged\tabc")
    assert run(["assign", "beta", "7", "8"]) == (0, "", "")
    assert queue.read_bytes() == b"alpha\t12\tmerged\tabc\nbeta\t7\tqueued\t\nbeta\t8\tqueued\t\n"
    assert not lock.exists()
    queue.write_bytes(b"alpha\t12\tqueued\t")
    assert run(["assign", "beta", "12"]) == (0, "", "")
    assert queue.read_bytes() == b"alpha\t12\tqueued\t\nbeta\t12\tqueued\t\n"
    queue.write_bytes(b"alpha\t12\tqueued\r\n")
    assert run(["assign", "beta", "12"]) == (0, "", "")
    assert queue.read_bytes() == b"alpha\t12\tqueued\r\nbeta\t12\tqueued\t\n"
    queue.unlink()
    assert run(["assign", "beta", "7"]) == (0, "", "")
    assert queue.read_bytes() == b"beta\t7\tqueued\t\n"
    assert not lock.exists()

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / ".tdd").write_bytes(b"")
    fake_git(fake_processes, outside)
    fixture = tmp_path / "gh"
    fixture.mkdir()
    (fixture / "issues.json").write_text("[]")
    monkeypatch.setenv("VERI_GH_JSON", str(fixture))
    code, out, err = run(["assign", "beta", "7"])
    assert (code, out, err.startswith("mkdir: %s/.tdd: " % outside)) == (1, "", True)
    code, out, err = run(["start", "beta", "7"])
    assert (code, out, err.startswith("mkdir: %s/.tdd: " % outside)) == (1, "", True)
    fake_git(fake_processes, "")
    assert run(["show"])[:2] == (2, "")
    assert run(["next", "beta"])[:2] == (2, "")


def test_every_argument_refusal_through_the_cli_exits_2_with_its_usage_text_and_leaves_the_queue_byte_identical_creating_no_queue_file_or_temp_file(tmp_path, monkeypatch, run_cli, workqueue, fake_processes):
    refusals = [
        ([], "workqueue.sh: unknown subcommand: \n" + USAGE),
        (["bogus"], "workqueue.sh: unknown subcommand: bogus\n" + USAGE),
        (["assign"], USAGE),
        (["assign", "alpha"], USAGE),
        (["assign", "alpha", ""], "workqueue.sh: an issue argument is empty\n" + USAGE),
        (["assign", "alpha", "12", "12"], "workqueue.sh: issue 12 is named twice\n" + USAGE),
        (["start"], USAGE),
        (["start", "alpha"], USAGE),
        (["done", "alpha"], USAGE),
        (["done", "alpha", "12"], USAGE),
        (["done", "alpha", "12", ""], USAGE),
        (["park", "alpha"], USAGE),
        (["park", "alpha", "12"], USAGE),
        (["park", "alpha", "12", "a\tb"], "workqueue.sh: a park reason may not hold a tab or a newline\n" + USAGE),
        (["park", "alpha", "12", "a\nb"], "workqueue.sh: a park reason may not hold a tab or a newline\n" + USAGE),
    ]
    queued, bare = tmp_path / "queued", tmp_path / "bare"
    (queued / ".tdd").mkdir(parents=True)
    (bare / ".tdd").mkdir(parents=True)
    queue = queued / ".tdd" / "workqueue"
    before = b"alpha\t12\trunning\t\nbeta\t4\tqueued\t\n"
    queue.write_bytes(before)

    for tree in (queued, bare):
        fake_git(fake_processes, tree)
        for argv, usage in refusals:
            assert run_cli(workqueue, argv) == (2, "", usage), argv

    assert queue.read_bytes() == before
    assert sorted(path.name for path in (queued / ".tdd").iterdir()) == ["workqueue"]
    assert list((bare / ".tdd").iterdir()) == []


def test_assign_through_the_cli_takes_an_issue_held_only_as_merged_parked_or_skipped(tmp_path, monkeypatch, run_cli, workqueue, fake_processes):
    fake_git(fake_processes, tmp_path)
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()
    before = b"beta\t4\tmerged\tabc1234\ngamma\t9\tparked\tsecond bail\nbeta\t11\tskipped\t\n"
    queue.write_bytes(before)

    assert run_cli(workqueue, ["assign", "alpha", "4", "9", "11"]) == (0, "", "")
    assert queue.read_bytes() == before + b"alpha\t4\tqueued\t\nalpha\t9\tqueued\t\nalpha\t11\tqueued\t\n"


def test_show_through_the_cli_groups_every_item_by_worker_and_show_worker_prints_one_group_or_nothing_with_exit_0(tmp_path, fake_processes, run_cli, workqueue):
    queue = queue_tree(tmp_path, fake_processes)
    before = b"alpha\t12\trunning\t\nbeta\t4\tqueued\t\nalpha\t7\tqueued\t\n"
    queue.write_bytes(before)
    assert run_cli(workqueue, ["show"]) == (0, "alpha\n\t12\trunning\n\t7\tqueued\nbeta\n\t4\tqueued\n", "")
    assert run_cli(workqueue, ["show", "alpha"]) == (0, "alpha\n\t12\trunning\n\t7\tqueued\n", "")
    assert run_cli(workqueue, ["show", "beta"]) == (0, "beta\n\t4\tqueued\n", "")
    assert run_cli(workqueue, ["show", "gamma"]) == (0, "", "")
    assert queue.read_bytes() == before
