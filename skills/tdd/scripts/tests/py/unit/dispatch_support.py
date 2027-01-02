"""Helpers and autouse fixtures the test_dispatch*.py files split from test_dispatch.py share."""
import json

import pytest
from veri import github_pulls

from dispatch_world import FakeWorld


def _tick(live, gone=True, alive=()):
    """One poll of a world whose run 7 closes with a Done comment; <gone>: it has no worktree (yet or any more)."""
    return {"live": live, "queue": ["12"], "closing": {"7": "done 7 https://github.com/o/r/pull/9"},
            "alive": list(alive), **({"no_worktree": ["7"]} if gone else {})}


# The author fields of a comment author_trust.trusted_comment trusts: veri's own exit comments carry them (#3969).
_OWNER = {"author_association": "OWNER", "user": {"login": "veri-operator"}}


@pytest.fixture(autouse=True)
def no_unfaked_process_listing(monkeypatch, dispatch):
    real_run = dispatch.subprocess.run

    def run(argv, *args, **kw):
        if list(argv) == ["ps", "-axo", "args="]:
            raise AssertionError("unfaked queued_merges call: the case reads the real process table")
        return real_run(argv, *args, **kw)

    monkeypatch.setattr(dispatch.subprocess, "run", run)


@pytest.fixture(autouse=True)
def target_repo_o_r(monkeypatch, dispatch):
    """The dispatch's target repo is o/r, the owner/repo every case's PR urls name unless it says otherwise (#3877).
    Returns the real target_repo, for the case that pins where it reads the repo."""
    real = dispatch.target_repo
    monkeypatch.setattr(dispatch, "target_repo", lambda: "o/r")
    return real


@pytest.fixture(autouse=True)
def no_release_of_ready_parks(monkeypatch, dispatch):
    monkeypatch.setattr(dispatch, "release_ready_parks", lambda *args, **kw: [], raising=False)


@pytest.fixture(autouse=True)
def every_issue_open(monkeypatch, dispatch):
    monkeypatch.setattr(dispatch, "issue_states", lambda issues: {issue: "OPEN" for issue in issues}, raising=False)


class _StopWaiting(Exception):
    pass


_REAL = {}


@pytest.fixture(autouse=True)
def no_open_run_prs(monkeypatch, dispatch):
    _REAL.update({name: getattr(dispatch, name, None) for name in ("run_pr_paths", "issue_paths", "parked_issues")})
    monkeypatch.setattr(dispatch, "run_pr_paths", lambda: {}, raising=False)
    monkeypatch.setattr(dispatch, "parked_issues", lambda: set(), raising=False)
    monkeypatch.setattr(dispatch, "issue_paths", lambda issue: [], raising=False)


def _overlap_case(monkeypatch, tmp_path, dispatch, solvable, named, prs, waits_before_stop=1, notified=()):
    (tmp_path / ".tdd").mkdir(exist_ok=True)
    if notified:
        (tmp_path / ".tdd" / "dispatch-notified").write_text("".join(line + "\n" for line in notified))
    launches = []
    waits = []

    def wait():
        waits.append(list(launches))
        if len(waits) == waits_before_stop:
            raise _StopWaiting

    monkeypatch.setattr(dispatch.layout, "main_tree", lambda **_: str(tmp_path))
    monkeypatch.setattr(dispatch, "now", lambda: "2026-11-09T10:00:00", raising=False)
    monkeypatch.setattr(dispatch, "live_conductors", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "queued_merges", lambda: [], raising=False)
    monkeypatch.setattr(dispatch, "solvable_issues", solvable, raising=False)
    monkeypatch.setattr(dispatch, "issue_paths", lambda issue: named.get(issue, []), raising=False)
    monkeypatch.setattr(dispatch, "run_pr_paths", prs, raising=False)
    monkeypatch.setattr(dispatch, "launch", launches.append, raising=False)
    monkeypatch.setattr(dispatch, "wait", wait, raising=False)
    return launches, waits


def _serve_pulls(monkeypatch, dispatch, read):
    """github_pulls.open_pulls answering the raw pull requests <read>(fields, reader=...) returns, as the records the code reads."""
    def serve(query, reader=None):
        return dispatch.github.pulls_in(json.dumps(read(query.fields, reader=reader)))

    monkeypatch.setattr(github_pulls, "open_pulls", serve)


def _auto_poll(dispatch, tick, role_state=("n=auto",)):
    """One poll of dispatch following a role state; (exit code, the target it left, the world)."""
    world = FakeWorld(tick, role_state=role_state)
    state, code = dispatch.step(dispatch.State(0, follows_role_state=True), world)
    return code, state.target, world
