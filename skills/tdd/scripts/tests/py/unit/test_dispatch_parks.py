"""dispatch_live.release_ready_parks: a parked issue whose blockers have all closed is released in-process, faking only gh;
and dispatch.step asks for it once per poll (a FakeWorld)."""
import importlib
import json
import subprocess
import types
import urllib.parse

import pytest

from dispatch_world import FakeWorld


def real_release_world(*ticks):
    """A FakeWorld whose release_ready_parks is the real World's, so a dispatch poll reaches dispatch_live through it."""
    dispatch_live = importlib.import_module("veri.dispatch_live")

    class RealRelease(FakeWorld):
        release_ready_parks = dispatch_live.World.release_ready_parks

    return RealRelease(*ticks)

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
    fake = types.SimpleNamespace(deleted=deleted, blockers={"9": "closed"}, comment=dict(PARKED_COMMENT),
                                 labels=["parked", "taken:main"], issue_fails=False, issue_reads=0)

    def answer(stdout, code=0):
        return subprocess.CompletedProcess([], code, stdout, "")

    def run_gh(*args, stderr=None):
        run = plain(args)
        if "-i" in args:
            status = "200 OK" if run.returncode == 0 else "404 Not Found"
            run.stdout = "HTTP/2.0 %s\r\nContent-Type: application/json\r\n\r\n%s" % (status, run.stdout)
        return run

    def plain(args):
        if "DELETE" in args:
            deleted.append(args[-1])
            return answer("")
        if "-f" in args or "POST" in args:
            return answer("{}")
        path = next(arg for arg in args if arg.startswith("repos/"))
        if int(urllib.parse.parse_qs(urllib.parse.urlsplit(path).query).get("page", ["1"])[-1]) > 1:
            return answer("[]")
        if "/comments" in path:
            return answer(json.dumps([fake.comment]))
        if "labels=parked" in path:
            return answer(json.dumps([{"number": 7, "title": "A", "labels": [{"name": "parked"}, {"name": "taken:main"}]}]))
        blocker = path.rsplit("/issues/", 1)[-1]
        if blocker in fake.blockers:
            if fake.blockers[blocker] is None:
                return answer("", 1)
            return answer(json.dumps({"number": int(blocker), "state": fake.blockers[blocker]}))
        if path.endswith("/issues/7"):
            fake.issue_reads += 1
            if fake.issue_fails:
                return answer("", 1)
            return answer(json.dumps({"number": 7, "state": "open", "labels": [{"name": n} for n in fake.labels]}))
        return answer("[]")

    monkeypatch.setattr(github, "run_gh", run_gh)
    monkeypatch.setattr(importlib.import_module("veri.run_records"), "delete", lambda issue, cwd: None)
    return fake


def test_5215_a_parked_issue_whose_every_blocker_is_closed_is_released_by_a_dispatch_pass(gh):
    dispatch_live = importlib.import_module("veri.dispatch_live")

    assert dispatch_live.release_ready_parks() == []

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

    assert world.parks_released == [set()]


def test_5215_a_blocker_read_gh_fails_counts_as_waiting_and_the_park_keeps_its_labels(gh):
    gh.blockers["9"] = None
    dispatch_live = importlib.import_module("veri.dispatch_live")

    assert dispatch_live.release_ready_parks() == []

    assert [path for path in gh.deleted if "/issues/7/labels/" in path] == []


def test_5215_a_release_that_exits_non_zero_is_one_stderr_line_retried_at_the_next_release(gh):
    gh.issue_fails = True
    dispatch = importlib.import_module("veri.dispatch")
    world = real_release_world({"clock": 0}, {"clock": 300})
    state = dispatch.State(target=0)

    for _ in range(2):
        state, _ = dispatch.step(state, world)
        world.wait()

    failed = [line for line in world.complained if "release-issue.sh 7" in line]
    assert [line.startswith("dispatch.sh: release-issue.sh 7 exited 2, retried at the next release: ")
            for line in failed] == [True, True]
    assert [line.count("\n") for line in failed] == [1, 1]
    assert gh.issue_reads == 2


def test_5215_a_dispatch_poll_releases_a_ready_park_through_the_real_world(gh):
    dispatch = importlib.import_module("veri.dispatch")
    world = real_release_world({})

    dispatch.step(dispatch.State(target=0), world)

    assert sorted(path.rsplit("/labels/", 1)[1] for path in gh.deleted if "/issues/7/labels/" in path) == [
        "bailed", "parked", "taken:main"]


def test_5215_the_release_runs_at_the_first_poll_then_once_per_release_parks_interval(monkeypatch):
    monkeypatch.setenv("VERI_RELEASE_PARKS_INTERVAL", "100")
    dispatch = importlib.import_module("veri.dispatch")
    world = FakeWorld({"clock": 1000}, {"clock": 1099}, {"clock": 1100}, {"clock": 1150}, {"clock": 1200})
    state = dispatch.State(target=0)
    released = []

    for _ in range(5):
        state, _ = dispatch.step(state, world)
        released.append(len(world.parks_released))
        world.wait()

    assert released == [1, 1, 2, 2, 3]


def test_5215_an_interval_that_is_not_a_whole_number_makes_dispatch_exit_2_naming_it(monkeypatch):
    monkeypatch.setenv("VERI_RELEASE_PARKS_INTERVAL", "5m")
    dispatch = importlib.import_module("veri.dispatch")
    world = FakeWorld({})

    assert dispatch.main(["--target", "0"], world) == 2
    assert world.complained == ["dispatch.sh: VERI_RELEASE_PARKS_INTERVAL must be a whole number of seconds\n"]
    assert world.parks_released == []


def test_5215_a_park_another_lane_holds_is_reported_once_and_never_retried_by_the_same_dispatch(gh):
    gh.labels = ["parked", "taken:other"]
    dispatch = importlib.import_module("veri.dispatch")
    world = real_release_world({"clock": 0}, {"clock": 300}, {"clock": 600})
    state = dispatch.State(target=0)

    for _ in range(3):
        state, _ = dispatch.step(state, world)
        world.wait()

    assert [line for line in world.complained if "taken:other" in line] == [
        "release-issue.sh: #7 carries taken:other, another lane's claim; not released\n"]
    assert gh.issue_reads == 1
    assert [path for path in gh.deleted if "/issues/7/labels/" in path] == []


def test_the_second_release_pass_of_an_unchanged_parked_listing_sends_its_tag_and_releases_the_same_over_a_304_6315(
        gh, monkeypatch):
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "_TAGGED", {})
    answer = github.run_gh
    reads = []

    def run_gh(*args, stderr=None):
        run = answer(*args, stderr=stderr)
        if any("labels=parked" in arg for arg in args):
            if 'If-None-Match: W/"parked"' in args:
                reads.append(304)
                return subprocess.CompletedProcess([], 1, "HTTP/2.0 304 Not Modified\n\n", "gh: HTTP 304\n")
            reads.append(200)
            run.stdout = run.stdout.replace("\r\n", "\n").replace("200 OK\n", '200 OK\nEtag: W/"parked"\n')
        return run

    monkeypatch.setattr(github, "run_gh", run_gh)
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()
    dispatch_live.release_ready_parks()

    assert (reads, gh.issue_reads) == ([200, 304], 2)


def test_an_issue_parked_between_two_release_passes_is_released_by_the_second_over_a_200_6315(gh, monkeypatch):
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "_TAGGED", {})
    answer = github.run_gh
    parked, reads = [], []

    def run_gh(*args, stderr=None):
        run = answer(*args, stderr=stderr)
        if any("labels=parked" in arg for arg in args):
            tag = 'W/"%d"' % len(parked)
            if "If-None-Match: " + tag in args:
                reads.append(304)
                return subprocess.CompletedProcess([], 1, "HTTP/2.0 304 Not Modified\n\n", "gh: HTTP 304\n")
            reads.append(200)
            head, body = run.stdout.split("\r\n\r\n", 1)
            run.stdout = "%s\r\nEtag: %s\r\n\r\n%s" % (head, tag, body if parked else "[]")
        return run

    monkeypatch.setattr(github, "run_gh", run_gh)
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()
    assert gh.deleted == []

    parked.append(7)
    dispatch_live.release_ready_parks()

    assert reads == [200, 200]
    assert sorted(path.rsplit("/labels/", 1)[1] for path in gh.deleted if "/issues/7/labels/" in path) == [
        "bailed", "parked", "taken:main"]


def test_the_second_release_pass_of_unchanged_waiting_parks_has_every_read_answered_304_6335(gh, monkeypatch):
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "_TAGGED", {})
    gh.comment["body"] = PARKED_COMMENT["body"].replace("Blocked by: #9", "Blocked by: #9, #12")
    gh.blockers["9"] = "open"
    pull_blocker = {"issues/12": {"number": 12, "state": "closed", "pull_request": {}}, "pulls/12": {"merged": False}}
    answer = github.run_gh
    requests = []

    def run_gh(*args, stderr=None):
        path = next(arg for arg in args if arg.startswith("repos/"))
        short = path.split("repos/{owner}/{repo}/", 1)[1].split("?")[0]
        tag = 'W/"%s"' % short
        if "If-None-Match: " + tag in args:
            requests.append((short, 304))
            return subprocess.CompletedProcess([], 1, "HTTP/2.0 304 Not Modified\n\n", "gh: HTTP 304\n")
        requests.append((short, 200))
        run = answer(*args, stderr=stderr)
        if short in pull_blocker:
            head = run.stdout.split("\r\n\r\n", 1)[0] + "\r\n\r\n" if "-i" in args else ""
            run.stdout = head + json.dumps(pull_blocker[short])
        if "-i" in args:
            run.stdout = run.stdout.replace("\r\n\r\n", '\r\nEtag: %s\r\n\r\n' % tag, 1)
        return run

    monkeypatch.setattr(github, "run_gh", run_gh)
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()
    first = len(requests)
    dispatch_live.release_ready_parks()

    assert requests[first:] == [("issues", 304), ("issues/7/comments", 304), ("issues/9", 304), ("issues/12", 304),
                                ("pulls/12", 304)]
    assert gh.deleted == []


def test_a_park_whose_last_blocker_closed_since_the_last_pass_is_released_by_the_next_6335(gh, monkeypatch):
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "_TAGGED", {})
    gh.blockers["9"] = "open"
    answer = github.run_gh

    def run_gh(*args, stderr=None):
        run = answer(*args, stderr=stderr)
        if "-i" not in args:
            return run
        head, body = run.stdout.split("\r\n\r\n", 1)
        tag = 'W/"%d"' % hash(body)
        if "If-None-Match: " + tag in args:
            return subprocess.CompletedProcess([], 1, "HTTP/2.0 304 Not Modified\n\n", "gh: HTTP 304\n")
        run.stdout = "%s\r\nEtag: %s\r\n\r\n%s" % (head, tag, body)
        return run

    monkeypatch.setattr(github, "run_gh", run_gh)
    dispatch_live = importlib.import_module("veri.dispatch_live")

    dispatch_live.release_ready_parks()
    assert gh.deleted == []

    gh.blockers["9"] = "closed"
    dispatch_live.release_ready_parks()

    assert "parked" in [path.rsplit("/labels/", 1)[1] for path in gh.deleted if "/issues/7/labels/" in path]
