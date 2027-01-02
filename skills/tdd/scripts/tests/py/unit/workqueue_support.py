"""Shared constants and helpers for the in-process cases of veri/workqueue.py."""
import os

import pytest

USAGE = """workqueue.sh: usage: workqueue.sh assign <worker> <issue>...
                     workqueue.sh next <worker>
                     workqueue.sh start <worker> <issue>
                     workqueue.sh done <worker> <issue> <merge-sha>
                     workqueue.sh park <worker> <issue> <reason>
                     workqueue.sh show [<worker>]
"""


STARTED = "Sun Nov 15 22:00:00 2026"


PS_STARTED = {"ps -o lstart= -p": (0, STARTED + "\n", "")}


@pytest.fixture(autouse=True)
def no_ambient_tunables(monkeypatch):
    for name in ("VERI_GH_JSON", "VERI_WORKQUEUE_LOCK_WAIT"):
        monkeypatch.delenv(name, raising=False)


def fake_git(fake_processes, main_tree, origin=None, gh_api=None, extra=None):
    """fake_processes answering `git worktree list` with <main_tree> and `git remote get-url origin` with <origin>, or no origin; `gh api` goes to <gh_api>(args) -> (code, stdout, stderr) when given; <extra> maps further command-line prefixes to answers."""
    def answer(line, **kwargs):
        if gh_api is not None and line.startswith("gh api "):
            return gh_api(processes.argvs[-1])
        if line.startswith("git worktree list"):
            return 0, "worktree %s\nHEAD abc\nbranch refs/heads/main\n\n" % main_tree, ""
        if line.startswith("git remote get-url"):
            if origin is not None:
                return 0, origin + "\n", ""
            return 2, "", "error: No such remote 'origin'\n"
        raise AssertionError("unexpected command: %s" % line)

    processes = fake_processes.answers({"": answer, **PS_STARTED, **(extra or {})})


def queue_tree(tmp_path, fake_processes, mv_status=0):
    queue = tmp_path / ".tdd" / "workqueue"
    queue.parent.mkdir()

    def answer(line, **kwargs):
        if line.startswith("git worktree list"):
            return 0, "worktree %s\n" % tmp_path, ""
        if line.startswith("mv "):
            _, source, target = line.split(" ")
            if mv_status == 0:
                os.replace(source, target)
            return mv_status, "", ""
        if line.startswith("ps -o lstart= -p "):
            return 0, STARTED + "\n", ""
        raise AssertionError("unexpected command: %s" % line)

    fake_processes(answer)
    return queue
