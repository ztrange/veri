"""dispatch_live.release_ready_parks: a parked issue whose blockers have all closed is released in-process, faking only gh;
and dispatch.step asks for it once per poll (a FakeWorld)."""
import importlib
import json
import subprocess
import types
import urllib.parse

import pytest

from dispatch_world import FakeWorld

PARKED_COMMENT = {
    "body": "### ⏸ Parked\n\nCause: waiting on #9\nUnblock: close #9\nBlocked by: #9\n",
    "author_association": "OWNER",
    "user": {"login": "owner"},
}


@pytest.fixture
def gh(monkeypatch, tmp_path):
    """Fakes github.run_gh, and the release's origin ref delete (git): issue #7 is parked with its blocker #9 closed
    unless the case sets `blockers` or the parked `comment`; returns the DELETE paths gh was asked (`deleted`) and the blockers' states."""
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    github = importlib.import_module("veri.github")
    deleted = []
    fake = types.SimpleNamespace(deleted=deleted, blockers={"9": "closed"}, comment=dict(PARKED_COMMENT))

    def answer(stdout, code=0):
        return subprocess.CompletedProcess([], code, stdout, "")

    def run_gh(*args, stderr=None):
        if "DELETE" in args:
            deleted.append(args[-1])
            return answer("")
        if "-f" in args or "POST" in args:
            return answer("{}")
        path = args[-1]
        if int(urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("page", ["1"])[-1]) > 1:
            return answer("[]")
        if "/comments" in path:
            return answer(json.dumps([fake.comment]))
        if "labels=parked" in path:
            return answer(json.dumps([{"number": 7, "title": "A", "labels": [{"name": "parked"}, {"name": "taken:main"}]}]))
        blocker = path.rsplit("/issues/", 1)[-1]
        if blocker in fake.blockers:
            return answer(json.dumps({"number": int(blocker), "state": fake.blockers[blocker]}))
        if path.endswith("/issues/7"):
            return answer(json.dumps({"number": 7, "state": "open", "labels": [{"name": "parked"}, {"name": "taken:main"}]}))
        return answer("[]")

    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "delete", lambda issue, cwd: None)
    return fake


def test_5215_a_parked_issue_whose_every_blocker_is_closed_is_released_by_a_dispatch_pass(gh):
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()

    assert sorted(path.rsplit("/labels/", 1)[1] for path in gh.deleted if "/issues/7/labels/" in path) == [
        "bailed", "parked", "taken:main"]


def test_5215_a_parked_issue_with_one_blocker_still_open_keeps_its_labels_through_a_dispatch_pass(gh):
    gh.blockers["9"] = "open"
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()

    assert [path for path in gh.deleted if "/issues/7/labels/" in path] == []


def test_5215_a_question_park_with_no_blocker_keeps_its_labels_through_a_dispatch_pass(gh):
    gh.comment["body"] = "### ⏸ Parked\n\nCause: a question for the human\nUnblock: answer it\n"
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()

    assert [path for path in gh.deleted if "/issues/7/labels/" in path] == []


def test_5215_one_dispatch_poll_releases_the_ready_parks_once():
    dispatch = importlib.import_module("veri.dispatch")
    world = FakeWorld({})

    dispatch.step(dispatch.State(target=1), world)

    assert world.parks_released == 1
