"""In-process cases for what veri/preflight.py does alike on the fresh and the resume path (#4023)."""
import importlib
import json
import os
import re

import pytest
from preflight_resume_support import (
    Fake,
    _further_setup,
    _settled,
    default_branch_is_main,  # noqa: F401
    make_drive,
)

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def drive(monkeypatch, run_cli, tmp_path):
    return make_drive(monkeypatch, run_cli, tmp_path)


BOTH=pytest.mark.parametrize("ledger", [True, False], ids=["resume", "fresh"])


EXPECTED_EXIT_LINES = {
    True: {
        4: 'leaf-launchable.sh exit 0',
        6: 'ready-check.sh --no-suites exit 0',
        8: 'stop-requested.sh --clear exit 0',
        9: 'worktree-setup.sh 12 exit 0',
        10: 'resume-clean.sh exit 0',
        13: 'event.sh resume-rebase from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa rebased=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb exit 0',
        14: 'tests-frozen.sh rerecord-rebased .tdd/issue-12.md aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        16: 'requirements-preflight.sh <body> .tdd/issue-12.md exit 0',
        17: 'git merge-base --is-ancestor cccccccccccccccccccccccccccccccccccccccc HEAD exit 0',
        24: 'detach-command.sh start preflight-fast-12 sh -c make unit exit 0',
        25: 'detach-command.sh wait preflight-fast-12 --alone make test TESTS=$1 exit 0',
        27: 'push-branch.sh --rebased-from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        30: 'detach-command.sh start preflight-full-12 sh -c make test exit 0',
        31: 'detach-command.sh wait preflight-full-12 --alone make test TESTS=$1 exit 0',
        32: 'full-tier-time.sh --record 0 make test exit 0',
        36: 'refactor-budget.sh 0 exit 0',
        37: 'refactor-budget.sh --issue 0 exit 0',
        38: 'step-budget.sh exit 0',
        39: 'adjudicate.sh --check-budget exit 0',
        40: 'leaf-model.sh develop-red exit 0',
        41: 'leaf-model.sh revise-green exit 0',
        42: 'leaf-model.sh verify-green exit 0',
        43: 'leaf-timeout.sh 1 --full 1 exit 0',
    },
    False: {
        4: 'leaf-launchable.sh exit 0',
        6: 'ready-check.sh --no-suites exit 0',
        8: 'stop-requested.sh --clear exit 0',
        9: 'unlabel-issue.sh 12 exit 0',
        10: 'worktree-setup.sh 12 exit 0',
        11: 'resume-clean.sh exit 0',
        14: 'event.sh resume-rebase from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa rebased=bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb exit 0',
        15: 'tests-frozen.sh rerecord-rebased .tdd/issue-12.md aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        17: 'requirements-preflight.sh <body> exit 0',
        18: 'git merge-base HEAD origin/HEAD exit 0',
        25: 'detach-command.sh start preflight-fast-12 sh -c make unit exit 0',
        26: 'detach-command.sh wait preflight-fast-12 --alone make test TESTS=$1 exit 0',
        28: 'push-branch.sh --rebased-from=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa exit 0',
        31: 'detach-command.sh start preflight-full-12 sh -c make test exit 0',
        32: 'detach-command.sh wait preflight-full-12 --alone make test TESTS=$1 exit 0',
        33: 'full-tier-time.sh --record 0 make test exit 0',
        37: 'refactor-budget.sh 0 exit 0',
        38: 'refactor-budget.sh --issue 0 exit 0',
        39: 'step-budget.sh exit 0',
        40: 'adjudicate.sh --check-budget exit 0',
        41: 'leaf-model.sh develop-red exit 0',
        42: 'leaf-model.sh revise-green exit 0',
        43: 'leaf-model.sh verify-green exit 0',
        44: 'leaf-timeout.sh 1 --full 1 exit 0',
    },
}


@BOTH
def test_4023_every_inner_call_prints_its_name_and_exit_then_its_stdout_and_its_stderr_on_both_paths(
        drive, ledger):
    clean = ("status", "--porcelain")
    valued = {"issue-worktree.sh", "rebase-onto-default.sh", "detect-test-command.sh", "baseline-full-tier.sh"}

    class Marked(Fake):
        def __call__(self, name, *args, cwd=None, env=None):
            code, out, _ = super().__call__(name, *args, cwd=cwd, env=env)
            if out or args == clean:
                return code, out, ""
            return code, "OUT<%d>\n" % len(self.calls), "ERR<%d>\n" % len(self.calls)

    fake = Marked(drive.wt)
    code, out, _ = drive(ledger=ledger, handed_back=True, fake=fake)

    lines = out.splitlines()
    # The permission record's two reads (git worktree list, git remote get-url; #4093) are made unprinted, as on 027.1.
    further = _further_setup(fake)
    marked = [i for i, c in enumerate(fake.calls, 1)
              if i != further and c[1] != clean and c[1][:1] not in (("worktree",), ("remote",), ("rev-parse",), ("api",))
              and c[0] not in valued]
    heads = [lines.index("OUT<%d>" % i) for i in marked]
    assert (code, further is not None) == (0, True)
    assert heads == sorted(heads)
    for k, i in enumerate(marked):
        between = lines[(heads[k - 1] + 1 if k else 0):heads[k]]
        shown = [line for line in between if line.endswith(" exit 0")][-1]
        assert EXPECTED_EXIT_LINES[ledger][i - (i > further)] == re.sub(r"\S*veri-preflight-body-\w+", "<body>", shown)
    assert all("ERR<%d>" % i in drive.err for i in marked)


@BOTH
def test_4023_no_detached_runs_output_file_is_printed_on_either_path(drive, ledger):
    for name in ("preflight-fast-12", "preflight-full-12"):
        (drive.wt / ".tdd" / (name + ".out")).write_text("SENTINEL-OUTPUT\n")

    code, out, _ = drive(ledger=ledger, handed_back=True)

    assert (code, "SENTINEL-OUTPUT" in out) == (0, False)


@BOTH
def test_4023_a_wait_whose_slice_ran_out_exits_3_on_a_waiting_on_line_on_either_path(drive, ledger):
    code, out, _ = drive(ledger=ledger, answers={("detach-command.sh", "wait"): (3, "")})

    assert (code, out.splitlines()[-1]) == (3, "waiting on preflight-fast-12")


@BOTH
def test_4023_a_reused_full_tier_time_starts_no_full_tier_run_on_either_path(drive, ledger):
    code, out, fake = drive(ledger=ledger, answers={("baseline-full-tier.sh", None): (0, "reuse 40\n")})

    settled = dict(line.split("=", 1) for line in _settled(drive) if not line.startswith("stray="))
    assert (code, settled["full"], settled["full_tier_mode"]) == (0, "40", "reuse")
    assert [c[1][1] for c in fake.calls if c[0] == "detach-command.sh" and c[1][0] == "start"] == ["preflight-fast-12"]


@BOTH
def test_4023_the_settled_file_is_run_state_the_ignore_rule_keeps_out_of_every_commit(drive, tmp_path, ledger):
    import fnmatch
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    drive(ledger=ledger)

    settled = "run=resume" if ledger else "run=fresh"
    written = [os.path.relpath(path, drive.wt) for path in tmp_path.rglob("*")
               if path.is_file() and settled in path.read_text().splitlines()]
    assert written == [".tdd/issue-12-preflight"]
    assert fnmatch.fnmatch(written[0], rule[0]) and not fnmatch.fnmatch(written[0], rule[1].lstrip("!"))


@BOTH
def test_4023_a_stop_handles_no_refusal_on_either_path(drive, ledger):
    code, out, fake = drive(ledger=ledger, handed_back=True, answers={("baseline-full-tier.sh", None): (1, "")})

    assert (code, out.splitlines()[-1]) == (1, "stopped at 3 baseline-full-tier.sh 12 make test")
    assert not {"preflight-refused.sh", "classify-bail.sh", "comment.sh"} & set(fake.names())
    assert not [c for c in fake.calls if c[0] == "event.sh" and c[1][:1] == ("bail",)]
    assert not [c for c in fake.calls if c[0] == "gh" and "comments" in " ".join(c[1])]
    assert not [c for c in fake.calls if c[0] == "git" and c[1][:1] in (("reset",), ("checkout",))]


@BOTH
def test_4023_the_stage_events_are_written_in_the_same_order_on_either_path(drive, ledger):
    code, _, fake = drive(ledger=ledger, handed_back=True)

    lines = [json.loads(line) for line in (drive.wt / ".tdd" / "events.jsonl").read_text().splitlines()]
    assert code == 0
    assert [(line["event"], line["stage"]) for line in lines] == [
        ("stage-start", "preflight"), ("stage-start", "baseline"), ("stage-end", "baseline"),
        ("stage-end", "preflight")]
    assert [c[1][0] for c in fake.calls if c[0] == "event.sh"] == ["resume-rebase"]
