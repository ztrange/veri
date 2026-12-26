"""The routes a GitHub operation takes through gh, one adapter class each, and `select`, which picks one by
VERI_GH_JSON and VERI_GH_DRIVER. The helpers that reach gh are handed in as GhCalls.
"""
import json
import os
import re
import subprocess
import sys
from typing import Callable, NamedTuple

import tunables
from github_refusal import NoAnswer

ISSUES = "repos/{owner}/{repo}/issues"
EMPTY_PAGE = r"^\[\]$"
PER_PAGE = "per_page=100"
TOTAL_COUNT = "total_count"
LABEL_FIELD = "labels[]=%s"


def issue_path(number):
    return "%s/%s" % (ISSUES, number)


def sized(path):
    if re.search(r"[?&]per_page=", path):
        return path
    return "%s%s%s" % (path, "&" if "?" in path else "?", PER_PAGE)


def ends_list(path, page):
    return len(page) < int(re.search(r"[?&]per_page=(\d+)", sized(path)).group(1))


def page_paths(path):
    path = sized(path)
    page = 1
    while True:
        yield "%s&page=%d" % (path, page)
        page += 1


class GhCalls(NamedTuple):
    run_gh: Callable
    gh_api_tagged: Callable
    api_said: Callable
    pages: Callable
    echoed_api: Callable
    retry_refused: Callable
    comments: Callable


def stdout_or_no_answer(run):
    if run.returncode != 0:
        raise NoAnswer("", run.stderr)
    return run.stdout


class GraphQLAdapter:
    def __init__(self, calls):
        self.calls = calls

    def _run(self, *args):
        run = self.calls.retry_refused(lambda: self.calls.run_gh(*args, stderr=subprocess.PIPE), "stderr")
        return stdout_or_no_answer(run)

    def list(self, *args):
        return self._run(*args)

    def issue_view(self, number, field):
        if field == "comments":
            return self.calls.comments(number)
        queries = {"body": ".body", "labels": ".labels[].name", "state": ".state", "title": ".title"}
        if field not in queries:
            raise NoAnswer("")
        query = queries[field]
        return self._run("issue", "view", number, "--json", field, "-q", query)


class RestAdapter:
    def __init__(self, calls):
        self.calls = calls

    def list(self, path, empty=EMPTY_PAGE, reader=None):
        answer, read = "", 0
        for run in self.calls.pages(path, reader):
            if run.returncode != 0:
                raise NoAnswer(answer, run.stderr or "")
            body = run.stdout.rstrip("\n")
            if not body or re.search(empty, body):
                return answer
            answer += body
            try:
                page = json.loads(body)
            except ValueError:
                return answer
            if isinstance(page, list) and ends_list(path, page):
                return answer
            if isinstance(page, dict):
                lists = [value for value in page.values() if isinstance(value, list)]
                items = [item for value in lists for item in value]
                read += len(items)
                if lists and ends_list(path, items):
                    return answer
                if TOTAL_COUNT in page and read >= page[TOTAL_COUNT]:
                    return answer

    def issue_view(self, number, field):
        if field == "comments":
            return self.calls.comments(number)
        rest = self.calls.retry_refused(lambda: self.calls.api_said(issue_path(number)), "stderr")
        try:
            issue = json.loads(rest.stdout)
        except json.JSONDecodeError as error:
            print("json.decoder.JSONDecodeError: %s" % error, file=sys.stderr)
            raise NoAnswer("", rest.stderr or "") from error
        if rest.returncode != 0:
            raise NoAnswer("", rest.stderr or "")
        if field == "labels":
            return "".join(label["name"] + "\n" for label in issue["labels"])
        if field == "title":
            return (issue["title"] or "") + "\n"
        if field == "state":
            return (issue.get("state") or "") + "\n"
        if field != "body":
            raise NoAnswer("")
        return (issue["body"] or "") + "\n"

    def issue_edit(self, number, body_file):
        self.calls.echoed_api("-X", "PATCH", issue_path(number), "-F", "body=@%s" % body_file)

    def issue_comment(self, number, body):
        return self.calls.echoed_api(issue_path(number) + "/comments", "-f", "body=%s" % body, "-q", ".html_url")

    def issue_create(self, title, body, *labels):
        return self.calls.echoed_api(ISSUES, "-f", "title=%s" % title,
                                     "-f", "body=%s" % body,
                                     *[a for label in labels for a in ("-f", LABEL_FIELD % label)], "-q", ".html_url")


class RestOnlyAdapter:
    def __init__(self, calls):
        self.calls = calls
        self.rest = RestAdapter(calls)

    def list(self, path, *args):
        return self.rest.list(path)

    def rest_list(self, path, empty=EMPTY_PAGE, reader=None):
        return self.rest.list(path, empty, reader)

    def issue_view(self, number, field):
        return self.rest.issue_view(number, field)

    def issue_edit(self, number, body_file):
        self.rest.issue_edit(number, body_file)

    def issue_comment(self, number, body):
        return self.rest.issue_comment(number, body)

    def issue_create(self, title, body, *labels):
        return self.rest.issue_create(title, body, *labels)

    def json(self, fixture, path, *args):
        if args:
            return self.list(path, *args)
        return self.rest_list(path)

    def page(self, fixture, path, *args):
        run = self.calls.api_said(path, self.calls.gh_api_tagged if "?state=open&" in path else None)
        if run.returncode != 0:
            raise NoAnswer("")
        return run.stdout


class GraphQLOnlyAdapter(RestOnlyAdapter):
    def __init__(self, calls):
        super().__init__(calls)
        self.graphql = GraphQLAdapter(calls)

    def list(self, path, *args):
        return self.graphql.list(*args)

    def page(self, fixture, path, *args):
        if not args:
            return RestOnlyAdapter.page(self, fixture, path)
        return self.graphql.list(*args)

    def issue_view(self, number, field):
        return self.graphql.issue_view(number, field)


class FallbackAdapter(GraphQLOnlyAdapter):
    def _fallback(self, graphql, rest):
        try:
            return graphql()
        except NoAnswer:
            return rest()

    def list(self, path, *args):
        return self._fallback(lambda: GraphQLOnlyAdapter.list(self, path, *args),
                              lambda: RestOnlyAdapter.list(self, path))

    def page(self, fixture, path, *args):
        if not args:
            return RestOnlyAdapter.page(self, fixture, path)
        return self._fallback(lambda: GraphQLOnlyAdapter.page(self, fixture, path, *args),
                              lambda: RestOnlyAdapter.page(self, fixture, path, *args))

    def issue_view(self, number, field):
        return self._fallback(lambda: GraphQLOnlyAdapter.issue_view(self, number, field),
                              lambda: RestOnlyAdapter.issue_view(self, number, field))


class FixtureAdapter:
    def __init__(self, directory):
        self.directory = directory

    def json(self, fixture, path, *args):
        with open(os.path.join(self.directory, fixture)) as f:
            return f.read()

    def page(self, fixture, path, *args):
        return self.json(fixture, path, *args)


def select(operation, calls):
    fixtures = tunables.read("VERI_GH_JSON") or None
    if operation == "json" and fixtures:
        return FixtureAdapter(fixtures)
    driver = tunables.get("VERI_GH_DRIVER")
    if driver not in ("auto", "rest", "graphql"):
        print("VERI_GH_DRIVER is '%s': expected auto, rest or graphql" % driver, file=sys.stderr)
        raise NoAnswer("")
    if driver == "graphql":
        return GraphQLOnlyAdapter(calls)
    if driver == "auto":
        return FallbackAdapter(calls)
    return RestOnlyAdapter(calls)
