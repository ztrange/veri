"""The adapters github._select chooses among. Each takes the github module that selected it, since `github` and
`veri.github` load as separate copies, and calls it at call time."""
import json
import os
import re
import subprocess
import sys

EMPTY_PAGE = r"^\[\]$"


def _stdout_or_no_answer(gh, run):
    if run.returncode != 0:
        raise gh.NoAnswer("", run.stderr)
    return run.stdout


class GraphQLAdapter:
    def __init__(self, gh):
        self.gh = gh

    def _run(self, *args):
        run = self.gh._retry_refused(lambda: self.gh.run_gh(*args, stderr=subprocess.PIPE), "stderr")
        return _stdout_or_no_answer(self.gh, run)

    def list(self, *args):
        return self._run(*args)

    def issue_view(self, number, field):
        if field == "comments":
            return self.gh._comments(number)
        queries = {"body": ".body", "labels": ".labels[].name", "state": ".state", "title": ".title"}
        if field not in queries:
            raise self.gh.NoAnswer("")
        query = queries[field]
        return self._run("issue", "view", number, "--json", field, "-q", query)


class RestAdapter:
    def __init__(self, gh):
        self.gh = gh

    def list(self, path, empty=EMPTY_PAGE):
        answer = ""
        for run in self.gh._pages(path):
            if run.returncode != 0:
                raise self.gh.NoAnswer(answer, run.stderr or "")
            body = run.stdout.rstrip("\n")
            if not body or re.search(empty, body):
                return answer
            answer += body

    def issue_view(self, number, field):
        if field == "comments":
            return self.gh._comments(number)
        rest = self.gh._retry_refused(lambda: self.gh._gh_api_said(self.gh._issue(number)), "stderr")
        try:
            issue = json.loads(rest.stdout)
        except json.JSONDecodeError as error:
            print("json.decoder.JSONDecodeError: %s" % error, file=sys.stderr)
            raise self.gh.NoAnswer("", rest.stderr or "") from error
        if rest.returncode != 0:
            raise self.gh.NoAnswer("", rest.stderr or "")
        if field == "labels":
            return "".join(label["name"] + "\n" for label in issue["labels"])
        if field == "title":
            return (issue["title"] or "") + "\n"
        if field == "state":
            return (issue.get("state") or "") + "\n"
        if field != "body":
            raise self.gh.NoAnswer("")
        return (issue["body"] or "") + "\n"

    def issue_edit(self, number, body_file):
        run = self.gh.run_gh("api", "-X", "PATCH", self.gh._issue(number), "-F", "body=@%s" % body_file)
        if run.returncode != 0:
            raise self.gh.NoAnswer("")

    def issue_comment(self, number, body):
        run = self.gh.run_gh("api", self.gh._issue(number) + "/comments", "-f", "body=%s" % body, "-q", ".html_url",
                             stderr=subprocess.PIPE)
        sys.stderr.write(run.stderr or "")
        return _stdout_or_no_answer(self.gh, run)

    def issue_create(self, title, body, *labels):
        run = self.gh.run_gh("api", self.gh._ISSUES, "-f", "title=%s" % title,
                             "-f", "body=%s" % body,
                             *[a for label in labels for a in ("-f", "labels[]=%s" % label)], "-q", ".html_url")
        if run.returncode != 0:
            raise self.gh.NoAnswer("")
        return run.stdout


class RestOnlyAdapter:
    def __init__(self, gh):
        self.gh = gh
        self.rest = RestAdapter(gh)

    def list(self, path, *args):
        return self.rest.list(path)

    def rest_list(self, path, empty=EMPTY_PAGE):
        return self.rest.list(path, empty)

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
        run = self.gh.gh_api(path)
        if run.returncode != 0:
            raise self.gh.NoAnswer("")
        return run.stdout


class GraphQLOnlyAdapter(RestOnlyAdapter):
    def __init__(self, gh):
        super().__init__(gh)
        self.graphql = GraphQLAdapter(gh)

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
        except self.gh.NoAnswer:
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
