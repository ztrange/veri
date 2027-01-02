"""Pull request reads and writes through `github`, which it imports: the open and merged listings, one pull request,
the paths it changes, its body, and opening one."""
import json
import subprocess

import github
import json_documents
import tunables
from github import PER_PAGE, PULLS, NoAnswer, Pull, closed_issues, pulls_in

FIRST_PULL_URL = ".[0].html_url // empty"


def head_pulls_path(branch, query=""):
    return "repos/{owner}/{repo}/pulls?%shead={owner}:%s" % (query, branch)


def open_pulls_text(query, reader=None):
    """The pull request listing as text, REST pages concatenated, for a caller that decides over a
    partial answer (NoAnswer.answer) or a list that is not JSON; open_pulls reads it. <query> is a PullQuery.
    With VERI_GH_JSON set it is prs.json, filtered to the query's head by the REST shape's head.ref. <reader>,
    when given, reads the rest driver's pages."""
    fields, state, head, limit, repo = query
    path = "repos/%s/pulls?state=%s&%s" % (repo or "{owner}/{repo}", state, PER_PAGE)
    if head:
        path += "&head={owner}:" + head
    args = ["pr", "list", *(["--head", head] if head else []), "--state", state,
            *(["--limit", str(limit)] if limit else []), "--json", fields]
    if reader and github.rest_only("json"):
        answer = github.gh_rest_list(path, reader=reader)
    else:
        answer = github.gh_json("prs.json", path, *args)
    if head and tunables.read("VERI_GH_JSON"):
        answer = json.dumps([raw for raw in json_documents.items(answer) if (raw.get("head") or {}).get("ref") == head])
    return answer


def open_pulls(query, reader=None):
    """The open pull requests (<state> "all" adds the closed) as Pull records; arguments as open_pulls_text."""
    return pulls_in(open_pulls_text(query, reader=reader))


def pull(url_or_number, repo=None):
    """One pull request (its URL or number; <repo> owner/name, default this repository) as a Pull, read
    over REST under every driver. NoAnswer whose detail is gh's stderr, which it does not echo, when the
    read fails; ValueError when the answer is not JSON."""
    path = "repos/%s/pulls/%s" % (repo or "{owner}/{repo}", str(url_or_number).rsplit("/pull/", 1)[-1])
    run = github.gh_api_tagged(path, stderr=subprocess.PIPE)
    if run.returncode != 0:
        raise NoAnswer("", run.stderr or "")
    return Pull.from_record(json.loads(run.stdout))


def joined_issues(base, repo=None):
    """The issue numbers (ints) a `Closes #n` line names in the body of a pull request merged into <base>: closed pull
    requests against <base>, kept only when the answer itself names <base> as the base and says merged (GraphQL state
    MERGED, REST merged_at set), and its head is in this repository (Pull.cross_repository, PRD 022.14): the query's own
    filter is not trusted, and a fork's PR a collaborator merged is a stranger's text. The read is not bounded by the
    open issues it can matter to: it grows with every pull request merged into <base>. NoAnswer when GitHub gave none;
    ValueError when the answer is not JSON."""
    return {int(n) for pr in merged_pulls(base, repo) if not pr.cross_repository for n in closed_issues(pr.body)}


def merged_pulls(base, repo=None):
    """The pull requests merged into <base> as Pull records (number, body, url, cross_repository among them): closed
    pull requests against <base>, kept only when the answer itself names <base> as the base and says merged (GraphQL
    state MERGED, REST merged_at set); a fork's is kept too, its cross_repository True, for the caller to decide.
    NoAnswer when GitHub gave none; ValueError when the answer is not JSON."""
    path = "repos/%s/pulls?state=closed&base=%s&%s" % (repo or "{owner}/{repo}", base, PER_PAGE)
    answer = github.gh_json("stack-prs.json", path, "pr", "list", "--base", base, "--state", "merged",
                            "--limit", "10000",
                     "--json", "number,body,state,baseRefName,isCrossRepository,url",
                     *(["--repo", repo] if repo else []))
    return [Pull.from_record(raw) for raw in json_documents.items(answer)
            if (raw.get("baseRefName") or (raw.get("base") or {}).get("ref")) == base
            and (str(raw.get("state", "")).upper() == "MERGED" or raw.get("merged_at") or raw.get("mergedAt"))]


def pr_body_edit(number, body):
    """Replace the body of pull request <number> over REST; NoAnswer whose detail is gh's stderr, not echoed."""
    github.quiet_write("-X", "PATCH", "repos/{owner}/{repo}/pulls/%s" % number, "-f", "body=%s" % body)


def gh_pr_create(head, base, title, body):
    """Open a pull request from branch <head> against <base> (REST); its URL. NoAnswer whose detail is gh's stderr."""
    run = github.run_gh("api", "-X", "POST", PULLS, "-f", "head=%s" % head, "-f", "base=%s" % base,
                        "-f", "title=%s" % title, "-f", "body=%s" % body, "-q", ".html_url", stderr=subprocess.PIPE)
    if run.returncode != 0:
        raise NoAnswer("", run.stderr or "")
    return run.stdout.strip()


def gh_pr_diff_names(number):
    """The paths open PR <number> changes, from `gh api repos/{owner}/{repo}/pulls/<number>/files`, every page."""
    return [f["filename"] for f in github.rest_items("repos/{owner}/{repo}/pulls/%s/files" % number)]
