"""Characterization pins of run-step's wait on a live leaf owner, driven through veri.run_step.main from the main tree."""
import importlib
import os

import pytest

PID = 424242
STAGES = ["red-half.sh", "green-half.sh", "refactor-half.sh", "step-close.sh"]


@pytest.fixture
def wait(monkeypatch, run_cli, tmp_path):
    """wait(owner, polls=0, exits=(), on_nap=None) runs run-step for issue 12 with `.tdd/leaf.owner` holding <owner>
    (None: no file) and the owner's pid answering <polls> probes before it is gone (None: for ever); <exits> are the
    `.exit` files present at the start, as (root, name), and <on_nap> {nap number: (root, name)} those appearing during
    a nap; root is "wt" or "cwd". Returns (code, stdout, timeline)."""
    fused = importlib.import_module("veri.fused")
    run_step = importlib.import_module("veri.run_step")
    roots = {"wt": tmp_path / ".tdd" / "wt" / "12", "cwd": tmp_path}
    (roots["wt"] / ".tdd").mkdir(parents=True)
    (tmp_path / ".tdd" / "issue-12-preflight").write_text("worktree=%s\n" % roots["wt"])
    (roots["wt"] / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [ ] one thing works ⟦criterion 1⟧\n")

    def go(owner, polls=0, exits=(), on_nap=None):
        timeline, left = [], [polls]
        real_kill = os.kill

        def leave_exit(root, name):
            (roots[root] / ".tdd" / (name + ".exit")).write_text("0\n")

        def kill(pid, sig):
            if (pid, sig) != (PID, 0):
                return real_kill(pid, sig)
            if left[0] is not None:
                if left[0] == 0:
                    raise ProcessLookupError
                left[0] -= 1

        def nap(seconds):
            timeline.append(("nap", seconds))
            naps = sum(1 for kind, _ in timeline if kind == "nap")
            assert naps < 20, "the wait never ended"
            if naps in (on_nap or {}):
                leave_exit(*on_nap[naps])

        def stage(name, *args, **kw):
            base = os.path.basename(name)
            timeline.append(("stage", base))
            return 0, "next=cycle\n" if base == "step-close.sh" else "%s settled\n" % base, ""

        if owner is not None:
            (roots["wt"] / ".tdd" / "leaf.owner").write_text(owner)
        for root, name in exits:
            leave_exit(root, name)
        monkeypatch.setattr(os, "kill", kill)
        monkeypatch.setattr(run_step, "SLEEP", nap)
        monkeypatch.setattr(fused, "run_script", stage)
        code, out, err = run_cli(run_step, ["12"], cwd=str(tmp_path))
        assert err == ""
        return code, out, timeline

    return go


def timeline_of(naps):
    return [("nap", 5)] * naps + [("stage", name) for name in STAGES]


def waited(out, name, pid=str(PID)):
    line = "waited for leaf %s (pid %s)\n" % (name, pid)
    return out.startswith(line) and out.count("waited for leaf") == 1


def test_6679_an_owner_alive_over_several_polls_is_waited_for_before_any_stage(wait):
    code, out, timeline = wait("%d verify-green\n" % PID, polls=4)

    assert (code, timeline) == (0, timeline_of(3))
    assert waited(out, "verify-green"), out
    assert out.splitlines()[-1] == "next=cycle"


@pytest.mark.parametrize("owner, polls", [(None, 0), ("%d verify-green\n" % PID, 0), ("", None),
                                          ("abc verify-green\n", None)])
def test_6679_with_no_live_owner_the_stages_start_at_once_and_no_wait_is_said(wait, owner, polls):
    code, out, timeline = wait(owner, polls=polls)

    assert (code, timeline) == (0, timeline_of(0))
    assert "waited for leaf" not in out, out


def test_6679_an_owner_gone_between_the_first_ask_and_the_next_is_said_waited_for_with_no_nap(wait):
    code, out, timeline = wait("%d verify-green\n" % PID, polls=1)

    assert (code, timeline) == (0, timeline_of(0))
    assert waited(out, "verify-green"), out


def test_6679_the_first_ask_takes_an_exit_file_under_the_worktree_as_the_owner_finished(wait):
    code, out, timeline = wait("%d verify-green\n" % PID, polls=None, exits=[("wt", "verify-green")])

    assert (code, timeline) == (0, timeline_of(0))
    assert "waited for leaf" not in out, out


def test_6679_the_first_ask_ignores_an_exit_file_under_the_current_directory(wait):
    code, out, timeline = wait("%d verify-green\n" % PID, polls=3, exits=[("cwd", "verify-green")])

    assert (code, timeline) == (0, timeline_of(2))
    assert waited(out, "verify-green"), out


def test_6679_a_repeated_ask_ends_the_wait_on_an_exit_file_appearing_under_the_worktree(wait):
    code, out, timeline = wait("%d verify-green\n" % PID, polls=None, on_nap={2: ("wt", "verify-green")})

    assert (code, timeline) == (0, timeline_of(2))
    assert waited(out, "verify-green"), out


def test_6679_a_repeated_ask_ignores_an_exit_file_appearing_under_the_current_directory(wait):
    code, out, timeline = wait("%d verify-green\n" % PID, polls=4, on_nap={1: ("cwd", "verify-green")})

    assert (code, timeline) == (0, timeline_of(3))
    assert waited(out, "verify-green"), out


def test_6679_an_owner_file_giving_a_pid_and_no_name_is_waited_for_as_a_question_mark(wait):
    code, out, timeline = wait("%d\n" % PID, polls=2)

    assert (code, timeline) == (0, timeline_of(1))
    assert waited(out, "?"), out


def test_6679_the_line_gives_the_pid_as_written_and_the_whole_name(wait):
    code, out, timeline = wait("000%d  a leaf of two\n" % PID, polls=2)

    assert (code, timeline) == (0, timeline_of(1))
    assert waited(out, "a leaf of two", "000%d" % PID), out
