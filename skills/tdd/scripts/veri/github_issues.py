"""Listing issues through `github`, which it imports: by state and label over REST, by a search over GitHub's
search API, or through `gh issue list` on the GraphQL route."""
import json
import subprocess
import urllib.parse

import github
from github import ISSUES, TOTAL_COUNT, NoAnswer, ends_list, issue_path


def _search_row(issue, wanted):
    row = {"state": (issue.get("state") or "").upper(),
           "labels": [{"name": label["name"]} for label in issue.get("labels") or []],
           "closedAt": issue.get("closed_at"), "updatedAt": issue.get("updated_at"),
           "createdAt": issue.get("created_at"), "body": issue.get("body")}
    if "comments" in wanted:
        row["comments"] = [{"body": c["body"]} for c in github.rest_items("%s/comments" % issue_path(issue["number"]))]
    return {"number": issue["number"], "title": issue["title"], "url": issue["html_url"],
            **{k: row[k] for k in wanted if k in row}}


def _search_issues(args):
    issues = []
    state = args[args.index("--state") + 1]
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else None
    wanted = args[args.index("--json") + 1].split(",") if "--json" in args else []
    words, order = [], ""
    for word in args[args.index("--search") + 1].split():
        if word.startswith("sort:"):
            field, _, direction = word[5:].partition("-")
            order = "&sort=%s&order=%s" % (field, direction)
        else:
            words.append(word)
    # gh api substitutes only a literal {owner}/{repo}: encoded, it reaches GitHub as is and the search is HTTP 422.
    # GitHub search has no state:all and answers it with no rows: all states is no state qualifier.
    q = "is:issue %s%s" % ("" if state == "all" else "state:%s " % state, " ".join(words))
    path = "search/issues?q=repo:{owner}/{repo}+%s%s" % (urllib.parse.quote_plus(q.strip()), order)
    for run in github.pages(path):
        if run.returncode != 0:
            raise NoAnswer("", run.stderr or "")
        found = json.loads(run.stdout)
        items = found["items"]
        issues += [_search_row(i, wanted) for i in items]
        if limit is not None and len(issues) >= limit:
            issues = issues[:limit]
            break
        if ends_list(path, items) or len(issues) >= found[TOTAL_COUNT]:
            break
    return json.dumps(issues)


def gh_issue_list(*args, reader=None):
    if not github.graphql_only("list"):
        if "--search" in args:
            return _search_issues(args)
        issues = []
        query = "state=%s" % (args[args.index("--state") + 1] if "--state" in args else "all")
        if "--label" in args:
            query += "&labels=%s" % args[args.index("--label") + 1]
        path = "%s?%s" % (ISSUES, query)
        for run in github.pages(path, reader):
            if run.returncode != 0:
                raise NoAnswer("", run.stderr or "")
            page = json.loads(run.stdout)
            issues += [{"number": i["number"], "state": i["state"].upper()}
                       for i in page if "pull_request" not in i]
            if ends_list(path, page):
                break
        return json.dumps(issues)
    run = github.retry_refused(lambda: github.run_gh("issue", "list", *args, stderr=subprocess.PIPE), "stderr")
    if run.returncode != 0:
        raise NoAnswer(" ".join(run.stderr.split()))
    return run.stdout
