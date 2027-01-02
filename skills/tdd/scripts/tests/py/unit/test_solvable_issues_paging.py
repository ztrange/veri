"""In-process cases for veri/solvable_issues.py: listings read over several pages, or too long for one argument."""
import errno
import importlib
import json

import pytest
from solvable_issues_support import (
    blocked_by,
    cli_fixtures,
    labelled,
    no_ambient_tunables,  # noqa: F401
    open_read,
    opted_in,
)


@pytest.fixture
def solvable_issues():
    return importlib.import_module("veri.solvable_issues")


def fake_gh_paging(fake_processes, issues, prs):
    """subprocess.run answering the REST open-issue page with <issues>, `gh issue list`/`gh pr list` with the first --limit items, 30 when none is given, and git with nothing."""
    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[:2] == ["gh", "api"] and open_read(args[2]) == "repos/{owner}/{repo}/issues":
            return (0, json.dumps(issues) + "\n", "")
        if args[:1] != ["gh"] or args[2:3] != ["list"] or args[1] not in ("issue", "pr"):
            raise AssertionError("unexpected command: %r" % (args,))
        limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 30
        listing = issues if args[1] == "issue" else prs
        return (0, json.dumps(listing[:limit]) + "\n", "")

    fake = fake_processes.answers({}, default=fake_run)


def newest_first(numbers, overrides):
    return [overrides.get(n, labelled(n)) for n in numbers]


@pytest.mark.parametrize("issues, prs, answer", [
    (newest_first(range(140, 100, -1), {101: opted_in(101)}), [], (0, "101\n", "")),
    (newest_first(range(140, 100, -1), {140: blocked_by(140, "#101")}), [], (3, "", "")),
    ([opted_in(7)], [{"isCrossRepository": False, "state": "OPEN", "body": "Closes #7" if i == 39 else "Closes #%d" % (1000 + i)} for i in range(40)],
     (3, "", "")),
], ids=["opted-in-issue", "open-blocker", "closes-pr"])
def test_cli_honours_an_item_older_than_ghs_default_page_of_30(fake_processes, issues, prs, answer, tmp_path, monkeypatch, run_cli, solvable_issues):
    fake_gh_paging(fake_processes, issues, prs)

    assert run_cli(solvable_issues, [], env={"VERI_GH_DRIVER": "auto"}, cwd=tmp_path) == answer


def write_gh_fixtures(directory, issues):
    directory.mkdir()
    (directory / "issues.json").write_text(json.dumps(issues))
    (directory / "prs.json").write_text("[]")


ARG_MAX_STRLEN = 131072


def fake_git_refusing_long_arguments(fake_processes):
    """subprocess.run refusing any argument over 128 KiB the way Linux does, answering `git worktree list --porcelain` with nothing."""
    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if any(len(str(arg)) > ARG_MAX_STRLEN for arg in args):
            raise OSError(errno.E2BIG, "Argument list too long")
        if list(args[:4]) != ["git", "worktree", "list", "--porcelain"]:
            raise AssertionError("unexpected command: %r" % (args,))
        return (0, "", "")

    fake = fake_processes.answers({}, default=fake_run)


def test_cli_reads_an_issues_document_over_256_kib_to_the_same_answer_as_short_bodies_under_a_128_kib_argument_limit(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    def issues(pad):
        return [dict(opted_in(n), labels=[{"name": "ready-for-agent"}] if n % 2 == 0 else [],
                     body="## What to build\n\n" + pad + "\n\n## Blocked by\n\nNone.\n") for n in range(1, 41)]

    short, long, cwd = tmp_path / "short", tmp_path / "long", tmp_path / "cwd"
    for fixtures, pad in ((short, "short"), (long, "x" * 8192)):
        write_gh_fixtures(fixtures, issues(pad))
    cwd.mkdir()
    fake_git_refusing_long_arguments(fake_processes)
    want = (0, "".join("%d\n" % n for n in range(2, 41, 2)), "")

    answers = [run_cli(solvable_issues, [], env={"VERI_GH_JSON": str(fixtures)}, cwd=cwd) for fixtures in (short, long)]

    assert ((long / "issues.json").stat().st_size > 262144, answers) == (True, [want, want])


def rest_page(request, items):
    """The page of `items` a `gh api` listing request path asks for: filtered by its state, sorted by its direction, cut by its per_page and page."""
    params = dict(pair.split("=") for pair in request.partition("?")[2].split("&"))
    items = [item for item in items if params["state"] == "all" or item["state"].lower() == params["state"]]
    items.sort(key=lambda item: item["number"], reverse=params.get("direction", "desc") == "desc")
    size, page = int(params["per_page"]), int(params.get("page", 1))
    return items[(page - 1) * size:page * size]


def fake_gh_api_shifting(fake_processes, listings):
    """subprocess.run answering `gh api <path>` from `listings` (endpoint -> items), closing the first item a listing serves once its first page has gone out; records the gh api paths and answers git with nothing."""
    requests, closed = [], {}

    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[:2] != ["gh", "api"] or len(args) != 3:
            raise AssertionError("unexpected command: %r" % (args,))
        requests.append(args[2])
        endpoint = args[2].partition("?")[0].rsplit("/", 1)[1]
        shut = closed.setdefault(endpoint, set())
        served = rest_page(args[2], [dict(item, state="closed") if item["number"] in shut else item for item in listings[endpoint]])
        if served and not shut:
            shut.add(served[0]["number"])
        return (0, json.dumps(served) + "\n", "")

    fake = fake_processes.answers({}, default=fake_run)
    return requests


@pytest.mark.parametrize("endpoint", ["issues", "pulls"])
def test_cli_reads_the_open_listing_in_one_request_under_100_open_items_and_the_grow_only_listing_at_100_or_more_even_as_pages_shift(fake_processes, endpoint, tmp_path, monkeypatch, run_cli, solvable_issues):
    def answer(count):
        if endpoint == "issues":
            listings = {"issues": [opted_in(n) if 1 < n < count else labelled(n) for n in range(1, count + 1)], "pulls": []}
            solvable = range(2, count)
        else:
            claim = {40: 230, 100: 250, 130: 205}[count]
            listings = {"issues": [opted_in(n) for n in range(1, 11)],
                        "pulls": [{"number": n, "isCrossRepository": False, "state": "open", "body": "Closes #5" if n == claim else "Tidies something."}
                                  for n in range(201, 201 + count)]}
            solvable = [n for n in range(1, 11) if n != 5]
        requests = fake_gh_api_shifting(fake_processes, listings)
        code, out, err = run_cli(solvable_issues, [], cwd=tmp_path)
        return (code, out, err), [open_read(path) for path in requests], "".join("%d\n" % n for n in solvable)

    observed = {count: answer(count) for count in (40, 100, 130)}

    assert {count: got for count, (got, _, _) in observed.items()} == {
        count: (0, wanted, "") for count, (_, _, wanted) in observed.items()}
    assert observed[40][1] == ["repos/{owner}/{repo}/issues", "repos/{owner}/{repo}/pulls"]
    paged = "repos/{owner}/{repo}/" + endpoint
    for count, most in ((100, 3), (130, 5)):
        assert set(observed[count][1]) == set(observed[40][1])
        assert observed[count][1].count(paged) <= most
    assert [len(wanted.splitlines()) for _, _, wanted in observed.values()] == (
        [38, 98, 128] if endpoint == "issues" else [9, 9, 9])


def test_cli_withholds_a_blocked_issue_whose_open_blocker_moves_up_to_the_first_page_as_an_issue_closes_after_the_first_call(fake_processes, tmp_path, run_cli, solvable_issues):
    # #101 opens the second page of 130 read oldest first, #30 read newest first.
    issues = {n: labelled(n) for n in range(1, 131)}
    issues.update({64: blocked_by(64, "#101"), 65: blocked_by(65, "#30"), 66: opted_in(66)})
    fake_gh_api_shifting(fake_processes, {"issues": list(issues.values()), "pulls": []})

    answer = run_cli(solvable_issues, [], cwd=tmp_path)

    assert answer == (0, "66\n", "")


@pytest.mark.parametrize("count", [130, 250])
def test_cli_withholds_the_issues_claimed_by_open_prs_that_move_up_a_page_as_a_pr_closes_after_the_first_call(fake_processes, tmp_path, run_cli, solvable_issues, count):
    # PR 1101 opens the second page read oldest first, PR 1000+count-100 read newest first.
    claims = {1101: "Closes #5", 1000 + count - 100: "Closes #6"}
    pulls = [{"number": n, "isCrossRepository": False, "state": "open", "body": claims.get(n, "Tidies something.")}
             for n in range(1001, 1001 + count)]
    fake_gh_api_shifting(fake_processes, {"issues": [opted_in(n) for n in range(1, 11)], "pulls": pulls})

    answer = run_cli(solvable_issues, [], cwd=tmp_path)

    assert answer == (0, "1\n2\n3\n4\n7\n8\n9\n10\n", "")


def fake_gh_api_closing_after_every_call(fake_processes, issues, start):
    """subprocess.run answering `gh api <path>` from `issues` (and no PRs), then closing the first open issue of the first, middle and last open page in turn, beginning at the `start`th of those, after every issue call; records the numbers it closed and answers git with nothing."""
    closed = []

    def fake_run(line, *rest, **kwargs):
        args = list(fake.argvs[-1])
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[:2] != ["gh", "api"] or len(args) != 3:
            raise AssertionError("unexpected command: %r" % (args,))
        if args[2].partition("?")[0].endswith("/pulls"):
            return (0, "[]\n", "")
        served = rest_page(args[2], [dict(item, state="closed") if item["number"] in closed else item for item in issues])
        still_open = [item["number"] for item in issues if item["number"] not in closed]
        starts = range(0, len(still_open), 100)
        closed.append(still_open[(starts[0], starts[len(starts) // 2], starts[-1])[(start + len(closed)) % 3]])
        return (0, json.dumps(served) + "\n", "")

    fake = fake_processes.answers({}, default=fake_run)
    return closed


@pytest.mark.parametrize("start", [0, 1, 2], ids=["first", "middle", "last"])
def test_cli_prints_every_opted_in_issue_that_stays_open_exactly_once_of_250_as_an_issue_closes_after_every_call_on_the_first_middle_and_last_page_in_turn(fake_processes, tmp_path, run_cli, solvable_issues, start):
    closed = fake_gh_api_closing_after_every_call(fake_processes, [opted_in(n) for n in range(1, 251)], start)

    code, out, err = run_cli(solvable_issues, [], cwd=tmp_path)

    printed = [int(line) for line in out.split()]
    stayed = [n for n in range(1, 251) if n not in closed]
    assert (code, err) == (0, "")
    assert [n for n in printed if n not in closed] == stayed
    assert len(printed) == len(set(printed))
    assert len(closed) >= 3


def bounded(call, limit=20):
    """`call`, failing the case on the call after the `limit`th."""
    calls = []

    def counted(*args, **kwargs):
        calls.append(args)
        if len(calls) > limit:
            raise AssertionError("the listing read does not end")
        return call(*args, **kwargs)

    return counted


@pytest.mark.parametrize("route", ["fixtures", "graphql"])
def test_cli_ends_and_prints_each_issue_once_when_a_route_answers_a_list_of_130_whole_whatever_page_is_asked_for(fake_processes, route, tmp_path, monkeypatch, run_cli, solvable_issues):
    count = 130 if route == "fixtures" else 10
    issues = [opted_in(n) for n in range(1, count + 1)]
    pulls = [{"number": n, "isCrossRepository": False, "state": "OPEN", "body": "Closes #5" if n == 1130 else "Tidies something."}
             for n in range(1001, 1131)]
    if route == "fixtures":
        fixtures, cwd = cli_fixtures(tmp_path, fake_processes, issues)
        (fixtures / "prs.json").write_text(json.dumps(pulls))
        adapter = importlib.import_module("github_adapters").FixtureAdapter
        monkeypatch.setattr(adapter, "json", bounded(adapter.json))
        env = {"VERI_GH_JSON": str(fixtures)}
    else:
        def fake_run(line, *rest, **kwargs):
            args = list(fake.argvs[-1])
            if args[:4] == ["git", "worktree", "list", "--porcelain"]:
                return (0, "", "")
            if args[:3] == ["gh", "pr", "list"]:
                return (0, json.dumps(pulls), "")
            if args[:2] == ["gh", "api"] and "/issues?" in args[2]:
                return (0, json.dumps(rest_page(args[2], [dict(issue, state="open") for issue in issues])), "")
            raise AssertionError("unexpected command: %r" % (args,))

        fake = fake_processes.answers({}, default=bounded(fake_run))
        cwd, env = tmp_path, {"VERI_GH_DRIVER": "graphql"}

    answer = run_cli(solvable_issues, [], env=env, cwd=cwd)

    assert answer == (0, "".join("%d\n" % n for n in range(1, count + 1) if n != 5), "")


def fake_gh_refusing_graphql_serving_rest(fake_processes, listings):
    """subprocess.run failing `gh issue`/`gh pr` with the 403 and answering `gh api repos/{owner}/{repo}/<endpoint>?...` a page at a time from `listings` (endpoint -> items); git answers nothing."""
    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        args = list(args)
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[:1] != ["gh"]:
            raise AssertionError("unexpected command: %r" % (args,))
        if args[1] in ("issue", "pr", "repo"):
            return (1, "", "HTTP 403: GitHub GraphQL is not available from Claude Code sessions\n")
        if args[1] != "api" or len(args) != 3 or not args[2].startswith("repos/{owner}/{repo}/"):
            raise AssertionError("unexpected command: %r" % (args,))
        served = rest_page(args[2], listings[args[2].partition("?")[0].rsplit("/", 1)[1]])
        return (0, json.dumps(served) + "\n", "")

    fake = fake_processes.answers({}, default=fake_run)


def test_cli_against_a_gh_that_refuses_graphql_with_the_403_and_answers_rest_under_repos_owner_repo_a_page_at_a_time_prints_the_same_issue_numbers_and_exit_code_with_empty_stderr_across_more_than_one_100_item_page(fake_processes, tmp_path, monkeypatch, run_cli, solvable_issues):
    issues = [labelled(100 + k) for k in range(110)] + [
        opted_in(270), dict(opted_in(271), body="## Blocked by\n\n#272\n"), labelled(272), opted_in(273),
        dict(opted_in(274), labels=[{"name": "ready-for-agent"}, {"name": "priority"}])]
    pulls = [{"number": 1 + k, "state": "OPEN", "body": ""} for k in range(105)] + [
        {"number": 900, "isCrossRepository": False, "state": "OPEN", "body": "Draft PR opened by a /tdd run.\n\nCloses #273\n"}]
    fake_gh_refusing_graphql_serving_rest(fake_processes, {"issues": issues, "pulls": pulls})

    answer = run_cli(solvable_issues, [], env={"VERI_GH_DRIVER": "auto"}, cwd=tmp_path)

    assert answer == (0, "274\n270\n", "")


def fake_gh_api_serving(fake_processes, listings):
    """subprocess.run answering `gh api <path>` a page at a time from `listings` (endpoint -> items); records the gh api paths and answers git with nothing."""
    requests = []

    def fake_run(line, *rest, **kwargs):
        args = list(fake.argvs[-1])
        if args[:4] == ["git", "worktree", "list", "--porcelain"]:
            return (0, "", "")
        if args[:2] != ["gh", "api"] or len(args) != 3:
            raise AssertionError("unexpected command: %r" % (args,))
        requests.append(args[2])
        served = rest_page(args[2], listings[args[2].partition("?")[0].rsplit("/", 1)[1]])
        return (0, json.dumps(served) + "\n", "")

    fake = fake_processes.answers({}, default=bounded(fake_run))
    return requests


@pytest.mark.parametrize("count", [130, 250])
@pytest.mark.parametrize("endpoint", ["issues", "pulls"])
def test_cli_reads_100_or_more_open_items_asking_for_open_ones_only_in_at_most_twice_their_pages_plus_one_calls(fake_processes, endpoint, count, tmp_path, run_cli, solvable_issues):
    issue_count = count if endpoint == "issues" else 10
    pull_count = count if endpoint == "pulls" else 1
    pulls = [{"number": n, "isCrossRepository": False, "state": "open", "body": "Closes #5" if n == 1000 + pull_count else "Tidies something."}
             for n in range(1001, 1001 + pull_count)]
    requests = fake_gh_api_serving(fake_processes, {"issues": [opted_in(n) for n in range(1, issue_count + 1)], "pulls": pulls})

    answer = run_cli(solvable_issues, [], env={"VERI_GH_DRIVER": "rest"}, cwd=tmp_path)

    assert answer == (0, "".join("%d\n" % n for n in range(1, issue_count + 1) if n != 5), "")
    asked = {name: [dict(pair.split("=") for pair in path.partition("?")[2].split("&"))
                    for path in requests if path.partition("?")[0].endswith("/" + name)]
             for name in ("issues", "pulls")}
    assert {params["state"] for calls in asked.values() for params in calls} == {"open"}
    assert ["page" in calls[0] for calls in asked.values()] == [False, False]
    other = "pulls" if endpoint == "issues" else "issues"
    assert len(asked[other]) == 1
    assert len(asked[endpoint]) <= 2 * -(-count // 100) + 1
