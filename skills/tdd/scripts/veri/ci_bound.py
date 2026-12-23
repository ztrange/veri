"""The wait bound wait_ci takes when no total is given: twice the mean of the pull_request workflow's latest runs."""
import os
import subprocess
import sys
from datetime import datetime

from ci_on_pr import WORKFLOWS, pull_request_trigger, triggers_on_pull_request, workflow_files, workflow_reference
from github import run_gh
from json_documents import documents

SLICE_CAP = 540
CEILING = 600


def warn(message):
    print("wait-ci.sh: %s" % message, file=sys.stderr)


class WorkflowNotFound(Exception):
    pass


def fall_back(why, ceiling=CEILING):
    bound = SLICE_CAP if ceiling == CEILING else ceiling
    warn("%s; bounding the wait at %s s" % (why, bound))
    return str(bound)


def pull_request_workflow_name():
    """The one workflow triggered on pull_request, as `gh run list --workflow` names it; WorkflowNotFound when none or
    more than one is, since the mean of another workflow's runs would bound this one's wait."""
    named = []
    for file in workflow_files("."):
        with open(os.path.join(WORKFLOWS, file)) as workflow:
            text = workflow.read()
        if pull_request_trigger(text):
            named.append((file, workflow_reference(text, file)))
    if len(named) != 1:
        raise WorkflowNotFound("%d workflows are triggered on pull_request (%s), not one"
                               % (len(named), ", ".join(file for file, _ in named) or "none"))
    return named[0][1]


def ci_bound(repo, ceiling=CEILING, n=5):
    if not triggers_on_pull_request():
        return fall_back("no workflow is triggered on pull_request", ceiling)
    workflow = pull_request_workflow_name()
    pages = ""
    for c in ("success", "failure"):
        run = run_gh("run", "list", "--repo", repo, "--workflow", workflow, "--status", c,
                  "--limit", str(n), "--json", "databaseId,conclusion,startedAt,updatedAt", stderr=subprocess.PIPE)
        if run.returncode != 0:
            if "could not find any workflows named" in (run.stderr or ""):
                raise WorkflowNotFound(run.stderr.strip())
            sys.stderr.write(run.stderr or "")
            return fall_back("gh run list could not answer", ceiling)
        pages += run.stdout.rstrip("\n")
    def at(s):
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").timestamp()
    runs = sorted((r for page in documents(pages) for r in page),
                  key=lambda r: r["databaseId"], reverse=True)[:n]
    if len(runs) < n:
        return fall_back("fewer than %d success or failure runs of workflow %s found" % (n, workflow), ceiling)
    twice_mean = round(2 * sum(at(r["updatedAt"]) - at(r["startedAt"]) for r in runs) / len(runs))
    return str(twice_mean)
