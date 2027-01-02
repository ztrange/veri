"""In-process cases for veri/stack_land.py: after a landing, the merged records, the carry, the tag run and the closes check."""
import importlib
import json
import subprocess

import pytest
from stack_land_support import World
from veri import github_pulls


@pytest.fixture
def stack_land():
    return importlib.import_module("veri.stack_land")


def test_on_a_landing_exits_0_printing_the_slice_pull_requests_url_the_merge_commit_and_the_issues_closed_then_carries_the_stack_with_stack_carry_sh_at_the_cut_the_lock_freed_first(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    landed = "0a1b2c3d4e5f60718293a4b5c6d7e8f9a0b1c2d3"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects="feat: one (#11)\nfeat: two (#12)\n",
                  merged=[(101, "Closes #11\n\nthe first"), (102, "Closes #12\n\nthe second")])
    github = importlib.import_module("veri.github")
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        said = {"state": "closed", "merged": True, "merge_commit_sha": landed, "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, out.splitlines(), [ran[:2] for ran in world.scripts[-4:]]) == (
        0, ["pull request: " + url, "merge commit: " + landed, "issues closed: #11 #12"],
        [("merge-lock.sh", "take"), ("merge-lock.sh", "release"), ("stack-carry.sh", cut), ("stack-tag.sh", url)]), err


def test_5211_a_landing_records_one_merged_per_run_pull_request_through_record_merged_with_its_issue_and_url(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    landed = "0a1b2c3d4e5f60718293a4b5c6d7e8f9a0b1c2d3"
    pulls = {101: ("Closes #11", "https://github.com/owner/repo/pull/101"),
             102: ("Closes #12", "https://github.com/owner/repo/pull/102"),
             103: ("Closes #99", "https://github.com/owner/repo/pull/103")}
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects="feat: one (#11)\nfeat: two (#12)\n",
                  merged=[(101, "Closes #11\n"), (102, "Closes #12\n")])
    github = importlib.import_module("veri.github")
    listing = github.gh_api
    monkeypatch.setattr(github_pulls, "merged_pulls", lambda base, repo=None: github.pulls_in(json.dumps(
        [{"number": n, "body": body + "\n", "state": "MERGED", "baseRefName": base,
          "isCrossRepository": False, "url": u, "html_url": u} for n, (body, u) in pulls.items()])))

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        said = {"state": "closed", "merged": True, "merge_commit_sha": landed, "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)
    seen = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "record_merged",
                        lambda directory, issue, pr, release=None:
                        seen.append((str(issue), pr)) or 0, raising=False)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, sorted(seen)) == (0, [("11", pulls[101][1]), ("12", pulls[102][1])]), err


def _5340_pulls(pulls):
    return lambda github: github.pulls_in(json.dumps(
        [{"number": n, "body": body + "\n", "state": "MERGED", "baseRefName": "stack", "isCrossRepository": False,
          "url": url, "html_url": html_url} for n, (body, url, html_url) in pulls.items()]))


def test_5340_record_merged_skips_a_pull_request_whose_urls_match_no_pull_url_and_names_it_on_stderr(
        monkeypatch, run_cli, stack_land):
    good = "https://github.com/owner/repo/pull/102"
    world, cut, url, seen = _landing(monkeypatch, _5340_pulls({
        101: ("Closes #11", "https://example.com/owner/repo/issues/101", "not a url"),
        102: ("Closes #12", good, good)}), subjects="feat: one (#11)\nfeat: two (#12)\n",
        merged=((101, "Closes #11\n"), (102, "Closes #12\n")))

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, seen, "run pull request #101 names no pull request url; no merged event recorded for #11"
            in err) == (0, [("12", good)], True), err


def test_5340_record_merged_prefers_html_url_and_falls_back_to_url_when_html_url_is_malformed(
        monkeypatch, run_cli, stack_land):
    api, html = "https://github.com/owner/repo/pull/101", "https://github.com/owner/repo/pull/201"
    world, cut, url, seen = _landing(monkeypatch, _5340_pulls({
        101: ("Closes #11", api, html),
        102: ("Closes #12", "https://github.com/owner/repo/pull/102", "https://github.com/owner/repo")}),
        subjects="feat: one (#11)\nfeat: two (#12)\n",
        merged=((101, "Closes #11\n"), (102, "Closes #12\n")))

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, sorted(seen)) == (0, [("11", html), ("12", "https://github.com/owner/repo/pull/102")]), err


def test_5340_record_merged_says_nothing_on_stderr_for_a_pull_request_closing_no_issue_of_the_slice(
        monkeypatch, run_cli, stack_land):
    world, cut, url, seen = _landing(monkeypatch, _5340_pulls({101: ("Closes #99", "bad", "bad")}))

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, seen, err) == (0, [], "")


@pytest.mark.parametrize("tagged, code", [((0, "v0.2 #11 c1\n"), 0), ((3, ""), 0), ((2, ""), 2), ((1, ""), 2)])
def test_after_a_landing_stack_tag_sh_runs_on_the_slice_and_an_exit_but_0_or_3_is_exit_2_naming_the_command_owed(
        monkeypatch, run_cli, stack_land, tagged, code):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n"),
                                         "stack-tag.sh": tagged}, ahead=7, opens=url, subjects="feat: one (#11)\n",
                  merged=[(101, "Closes #11\n")])
    github = importlib.import_module("veri.github")
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        said = {"state": "closed", "merged": True, "merge_commit_sha": cut, "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)

    said, out, err = run_cli(stack_land, ["--now"])

    owed = [line for line in err.splitlines() if "stack-tag.sh %s" % url in line and "landed" in line]
    assert (said, len(owed), tagged[1] in out, world.scripts[-1], world.scripts[-2]) == (
        code, 1 if code else 0, True, ("stack-tag.sh", url), ("stack-carry.sh", cut)), err


def test_an_issue_of_the_slice_bodys_closes_lines_still_open_after_the_settle_window_exits_2_naming_each_such_issue_the_landing_left_as_done(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    landed = "0a1b2c3d4e5f60718293a4b5c6d7e8f9a0b1c2d3"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects="feat: one (#11)\nfeat: two (#12)\nfeat: three (#13)\n",
                  merged=[(101, "Closes #11\n"), (102, "Closes #12\n"), (103, "Closes #13\n")], open_issues=(11, 13))
    github = importlib.import_module("veri.github")
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        said = {"state": "closed", "merged": True, "merge_commit_sha": landed, "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"])

    named = [line for line in err.splitlines() if "still open" in line]
    assert (code, out.splitlines(), len(named), [n in "".join(named) for n in ("#11", "#12", "#13")], len(world.gh),
            "Traceback" in err, [ran[:2] for ran in world.scripts[-3:]]) == (
        2, ["pull request: " + url, "merge commit: " + landed, "issues closed: #11 #12 #13"], 1, [True, False, True], 1,
        False, [("merge-lock.sh", "release"), ("stack-carry.sh", cut), ("stack-tag.sh", url)]), err


@pytest.mark.parametrize("carried, code", [(0, 0), (1, 2), (2, 2), (3, 0)])
def test_after_a_landing_a_stack_carry_sh_exit_but_0_or_3_exits_2_naming_the_landed_slice_and_the_command_owed_and_runs_it_under_no_bound(
        monkeypatch, run_cli, stack_land, carried, code):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n"),
                                         "stack-carry.sh": (carried, "")}, ahead=7, opens=url)

    said, out, err = run_cli(stack_land, ["--now"])

    owed = [line for line in err.splitlines() if url in line and "owed: stack-carry.sh %s" % cut in line]
    assert (said, len(owed), ("stack-carry.sh", None) in world.limits) == (code, 1 if code else 0, True), err


def test_a_failed_carry_over_still_runs_stack_tag_sh_and_the_closes_check_naming_each_command_or_issue_owed(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n"),
                                         "stack-carry.sh": (1, ""), "stack-tag.sh": (2, "")}, ahead=7, opens=url,
                  subjects="feat: one (#11)\n", merged=[(101, "Closes #11\n")], open_issues=(11,))
    github = importlib.import_module("veri.github")
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        said = {"state": "closed", "merged": True, "merge_commit_sha": cut, "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"])

    landed = [line for line in err.splitlines() if line.startswith("stack-land: %s landed, but " % url)]
    assert (code, [ran[:2] for ran in world.scripts[-2:]], len(landed),
            ["owed: stack-carry.sh " + cut in "".join(landed), "run stack-tag.sh " + url in "".join(landed),
             "still open" in "".join(landed) and "#11" in "".join(landed)]) == (
        2, [("stack-carry.sh", cut), ("stack-tag.sh", url)], 3, [True, True, True]), err


@pytest.mark.parametrize("interrupt", [KeyboardInterrupt, SystemExit])
def test_an_interrupt_after_the_merge_lock_was_taken_frees_the_lock_before_it_ends_the_land(
        monkeypatch, run_cli, stack_land, interrupt):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7)
    git = importlib.import_module("veri.git")

    def interrupted(*args, cwd=None):
        raise interrupt()

    monkeypatch.setattr(git, "network", interrupted)

    with pytest.raises(interrupt):
        stack_land.main(["--now"])

    assert [ran[:2] for ran in world.scripts if ran[0] == "merge-lock.sh"] == [
        ("merge-lock.sh", "take"), ("merge-lock.sh", "release")]


def test_an_issue_state_read_with_no_answer_after_a_landing_runs_last_the_carry_and_the_tag_run_and_exits_2_naming_the_closes_check_owed(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects="feat: one (#11)\n", merged=[(101, "Closes #11\n")])
    github = importlib.import_module("veri.github")
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path == "repos/owner/repo/issues/11":
            raise github.NoAnswer("", "HTTP 502 Bad Gateway")
        if path == "repos/owner/repo/pulls/90":
            said = {"state": "closed", "merged": True, "merge_commit_sha": cut, "body": world.bodies[-1]}
            return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")
        return listing(path, stderr=stderr)

    monkeypatch.setattr(github, "gh_api", gh_api)

    code, out, err = run_cli(stack_land, ["--now"])

    landed = [line for line in err.splitlines() if line.startswith("stack-land: %s landed, but " % url)]
    assert (code, "Traceback" in err, [ran[:2] for ran in world.scripts[-3:]], len(landed),
            "owed: check that #11 is closed" in "".join(landed), "HTTP 502 Bad Gateway" in "".join(landed),
            [ran[:2] for ran in world.scripts if ran[0] == "merge-lock.sh"]) == (
        2, False, [("merge-lock.sh", "release"), ("stack-carry.sh", cut), ("stack-tag.sh", url)], 1, True, True,
        [("merge-lock.sh", "take"), ("merge-lock.sh", "release")]), err


def test_5211_a_landing_whose_merge_does_not_read_merged_by_the_end_of_the_settle_window_makes_no_record_merged_call(
        monkeypatch, run_cli, stack_land):
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects="feat: one (#11)\n", merged=[(101, "Closes #11\n")])
    github = importlib.import_module("veri.github")
    listing = github.gh_api

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        said = {"state": "open", "merged": False, "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(importlib.import_module("veri.merge_common").time, "sleep", lambda seconds: None)
    seen = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "record_merged",
                        lambda directory, issue, pr, release=None:
                        seen.append((str(issue), pr)) or 0, raising=False)

    code, out, err = run_cli(stack_land, ["--now"], env={"VERI_MERGE_SETTLE_READS": "2"})

    assert (code, seen) == (2, []), err


def _landing(monkeypatch, merged_pulls, subjects="feat: one (#11)\n", merged=((101, "Closes #11\n"),)):
    """A World whose slice pull request 90 lands at the cut; github_pulls.merged_pulls answers <merged_pulls>(read), <read>
    True once the landed merge has been read, so a fake can fail only the listing made after the merge."""
    cut, url = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "https://github.com/owner/repo/pull/90"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  opens=url, subjects=subjects, merged=list(merged))
    github = importlib.import_module("veri.github")
    listing, before, read = github.gh_api, github_pulls.merged_pulls, []

    def gh_api(path, stderr=None):
        if path != "repos/owner/repo/pulls/90":
            return listing(path, stderr=stderr)
        read.append(path)
        said = {"state": "closed", "merged": True, "merge_commit_sha": "0a1b2c3d", "body": world.bodies[-1]}
        return subprocess.CompletedProcess(["gh", "api", path], 0, json.dumps(said), "")

    monkeypatch.setattr(github, "gh_api", gh_api)
    monkeypatch.setattr(github_pulls, "merged_pulls", lambda base, repo=None: (
        merged_pulls(github) if read else before(base, repo)))
    seen = []
    monkeypatch.setattr(importlib.import_module("veri.event"), "record_merged",
                        lambda directory, issue, pr, release=None:
                        seen.append((str(issue), pr)) or 0, raising=False)
    return world, cut, url, seen


def test_5211_a_landing_whose_merged_pulls_listing_fails_after_the_merge_exits_0_with_one_stderr_line_and_still_carries_and_tags(
        monkeypatch, run_cli, stack_land):
    def refused(github):
        raise github.NoAnswer("", "gh pr list: HTTP 502")

    world, cut, url, seen = _landing(monkeypatch, refused)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, err.count("\n"), "HTTP 502" in err, "merged" in err, seen,
            [ran[:2] for ran in world.scripts[-4:]]) == (
        0, 1, True, True, [],
        [("merge-lock.sh", "take"), ("merge-lock.sh", "release"), ("stack-carry.sh", cut), ("stack-tag.sh", url)]), err


def test_5211_a_landing_records_merged_with_the_graphql_url_and_names_on_stderr_a_run_pull_request_with_no_url(
        monkeypatch, run_cli, stack_land):
    def graphql(github):
        return github.pulls_in(json.dumps([
            {"number": 101, "body": "Closes #11\n", "state": "MERGED", "baseRefName": "stack",
             "isCrossRepository": False, "url": "https://github.com/owner/repo/pull/101"},
            {"number": 102, "body": "Closes #11\n", "state": "MERGED", "baseRefName": "stack",
             "isCrossRepository": False}]))

    world, cut, url, seen = _landing(monkeypatch, graphql)

    code, out, err = run_cli(stack_land, ["--now"])

    assert (code, seen, err.count("\n"), "#102" in err) == (
        0, [("11", "https://github.com/owner/repo/pull/101")], 1, True), err
