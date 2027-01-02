"""In-process cases for veri/dispatch.py: issue states, parked issues and run PRs read through REST listings."""
import importlib
import json

import pytest
from dispatch_support import (
    _REAL,
    every_issue_open,  # noqa: F401
    no_open_run_prs,  # noqa: F401
    no_release_of_ready_parks,  # noqa: F401
    no_unfaked_process_listing,  # noqa: F401
    target_repo_o_r,  # noqa: F401
)


@pytest.fixture
def dispatch():
    return importlib.import_module("veri.dispatch")


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_issue_states_reads_the_seen_issues_states_through_the_rest_listing_issue_4663(
        fake_processes, monkeypatch, dispatch, driver):
    import importlib.util
    spec = importlib.util.spec_from_file_location("exp_dispatch_real_4663", dispatch.__file__)
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    path = "repos/{owner}/{repo}/issues?state=all&per_page=100&page="
    fake_processes.answers({
        "gh api " + path + "1": (0, '[{"number":5,"state":"open"},{"number":6,"state":"closed"},'
                                    '{"number":7,"state":"open","pull_request":{}}]', ""),
        "gh api " + path + "2": (0, "[]", ""),
    }, default=(1, "", "HTTP 403: GraphQL refused"), exact=True)

    assert real.issue_states(["5", "6", "7", "9"]) == {"5": "OPEN", "6": "CLOSED"}


@pytest.mark.parametrize("driver", [None, "rest", "auto"])
def test_parked_issues_reads_the_open_parked_issues_through_the_rest_listing_issue_4663(
        fake_processes, monkeypatch, dispatch, driver):
    import importlib.util
    spec = importlib.util.spec_from_file_location("exp_dispatch_parked_4663", dispatch.__file__)
    real = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(real)
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    if driver is None:
        monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    else:
        monkeypatch.setenv("VERI_GH_DRIVER", driver)
    path = "repos/{owner}/{repo}/issues?state=open&labels=parked&per_page=100&page="
    fake_processes.answers({
        "gh api " + path + "1": (0, '[{"number":5,"state":"open"},{"number":8,"state":"open"},'
                                    '{"number":9,"state":"open","pull_request":{}}]', ""),
        "gh api " + path + "2": (0, "[]", ""),
    }, default=(1, "", "HTTP 403: GraphQL refused"), exact=True)

    assert real.parked_issues() == {"5", "8"}


def test_run_prs_second_listing_of_an_unchanged_list_sends_its_tag_and_answers_the_same_over_a_304_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_DISPATCH_OVERLAP_POLL", "0")
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    pulls = [{"number": 90, "state": "open", "draft": True, "html_url": "https://github.com/o/r/pull/90", "labels": [],
              "head": {"ref": "tdd/80-other", "sha": "aaa", "repo": {"full_name": "o/r"}},
              "base": {"repo": {"full_name": "o/r"}}}]
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/pulls?"):
            head = "HTTP/2.0 %s\nContent-Type: application/json\nEtag: W/\"pulls\"\n\n"
            if 'If-None-Match: W/"pulls"' in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(pulls), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.run_prs()
    second = dispatch.run_prs()

    listed = [("https://github.com/o/r/pull/90", 90, "aaa")]
    assert (first, second, reads) == (listed, listed, [200, 304])


def test_run_prs_second_listing_has_a_run_pr_opened_since_the_first_from_a_read_answered_200_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VERI_DISPATCH_OVERLAP_POLL", "0")
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    older, opened = [{"number": number, "state": "open", "draft": True, "labels": [],
                      "html_url": "https://github.com/o/r/pull/%d" % number,
                      "head": {"ref": ref, "sha": sha, "repo": {"full_name": "o/r"}},
                      "base": {"repo": {"full_name": "o/r"}}}
                     for number, ref, sha in ((90, "tdd/80-other", "aaa"), (91, "tdd/81-new", "bbb"))]
    served = {"tag": 'W/"one"', "pulls": [older]}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/pulls?"):
            head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % served["tag"]
            if "If-None-Match: " + served["tag"] in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(served["pulls"]), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.run_prs()
    served.update(tag='W/"two"', pulls=[older, opened])
    second = dispatch.run_prs()

    listed = [("https://github.com/o/r/pull/90", 90, "aaa"), ("https://github.com/o/r/pull/91", 91, "bbb")]
    assert (first, second, reads) == (listed[:1], listed, [200, 200])


def test_parked_issues_second_listing_of_an_unchanged_list_sends_its_tag_and_answers_the_same_over_a_304_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"])
    parked = [{"number": 5, "state": "open"}, {"number": 8, "state": "open"}]
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/issues?state=open&labels=parked&"):
            head = "HTTP/2.0 %s\nContent-Type: application/json\nEtag: W/\"parked\"\n\n"
            if 'If-None-Match: W/"parked"' in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(parked), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.parked_issues()
    second = dispatch.parked_issues()

    assert (first, second, reads) == ({"5", "8"}, {"5", "8"}, [200, 304])


def test_parked_issues_second_listing_has_an_issue_labelled_parked_since_the_first_from_a_read_answered_200_6315(
        fake_processes, monkeypatch, dispatch):
    for name in ("VERI_GH_JSON", "VERI_GH_DRIVER"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(dispatch.github, "_TAGGED", {})
    monkeypatch.setattr(dispatch, "_reads", {})
    monkeypatch.setattr(dispatch, "parked_issues", _REAL["parked_issues"])
    served = {"tag": 'W/"one"', "parked": [{"number": 5, "state": "open"}]}
    reads = []

    def answer(line, *rest, **kwargs):
        args = [str(a) for a in fake.argvs[-1]]
        if args[:2] == ["gh", "api"] and args[-1].startswith("repos/{owner}/{repo}/issues?state=open&labels=parked&"):
            head = "HTTP/2.0 %%s\nContent-Type: application/json\nEtag: %s\n\n" % served["tag"]
            if "If-None-Match: " + served["tag"] in args:
                reads.append(304)
                return (1, head % "304 Not Modified", "gh: HTTP 304\n")
            reads.append(200)
            return (0, (head % "200 OK" if "-i" in args else "") + json.dumps(served["parked"]), "")
        raise AssertionError("unexpected command: %r" % (args,))

    fake = fake_processes.answers({"gh api -i ": answer}, default=answer)

    first = dispatch.parked_issues()
    served.update(tag='W/"two"', parked=[{"number": 5, "state": "open"}, {"number": 8, "state": "open"}])
    second = dispatch.parked_issues()

    assert (first, second, reads) == ({"5"}, {"5", "8"}, [200, 200])
