"""dispatch_live.release_ready_parks: a parked issue whose blockers have all closed is released in-process, faking only gh."""
import importlib
import json
import subprocess
import urllib.parse

import pytest

PARKED_COMMENT = {
    "body": "### ⏸ Parked\n\nCause: waiting on #9\nUnblock: close #9\nBlocked by: #9\n",
    "author_association": "OWNER",
    "user": {"login": "owner"},
}


@pytest.fixture
def gh(monkeypatch, tmp_path):
    """Fakes github.run_gh, and the release's origin ref delete (git): issue #7 is parked with its blocker #9 closed; returns the list of DELETE paths."""
    (tmp_path / ".tdd").mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    github = importlib.import_module("veri.github")
    deleted = []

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
            return answer(json.dumps([PARKED_COMMENT]))
        if "labels=parked" in path:
            return answer(json.dumps([{"number": 7, "title": "A", "labels": [{"name": "parked"}, {"name": "taken:main"}]}]))
        if path.endswith("/issues/9"):
            return answer(json.dumps({"number": 9, "state": "closed"}))
        if path.endswith("/issues/7"):
            return answer(json.dumps({"number": 7, "state": "open", "labels": [{"name": "parked"}, {"name": "taken:main"}]}))
        return answer("[]")

    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "delete", lambda issue, cwd: None)
    return deleted


def test_5215_a_parked_issue_whose_every_blocker_is_closed_is_released_by_a_dispatch_pass(gh):
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()

    assert sorted(path.rsplit("/labels/", 1)[1] for path in gh if "/issues/7/labels/" in path) == [
        "bailed", "parked", "taken:main"]
