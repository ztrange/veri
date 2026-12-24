"""How long wait-ci.sh waits: the bound on a wait, and what it shares with the waiting loop."""
import os
import re
import subprocess
import sys
from datetime import datetime

import tunables
from ci_on_pr import (
    WORKFLOW_LOOKUP_REFUSAL,
    WORKFLOWS,
    pull_request_trigger,
    triggers_on_pull_request,
    workflow_files,
    workflow_reference,
)
from github import run_gh
from json_documents import documents

SLICE_CAP = 540
CEILING = 600


def print_crash():
    import traceback
    traceback.print_exc()


def warn(message):
    print("wait-ci.sh: %s" % message, file=sys.stderr)


class WorkflowNotFound(Exception):
    pass


class ArithError(ValueError):
    pass


def arith(text, scope):
    word = str(text).strip()
    if not word:
        return 0
    sign = -1 if word[0] == "-" else 1
    body = word[1:] if word[0] == "-" else word
    if re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", body):
        if body not in scope:
            raise NameError("%s: unbound variable" % body)
        value = arith(scope[body], scope)
    elif re.fullmatch(r"0[xX][0-9a-fA-F]+", body):
        value = int(body, 16)
    elif re.fullmatch(r"0[0-7]*", body):
        value = int(body, 8)
    elif re.fullmatch(r"0[0-9]+", body):
        raise ArithError('%s: value too great for base (error token is "%s")' % (word, body))
    elif re.fullmatch(r"[1-9][0-9]*", body):
        value = int(body)
    else:
        raise ArithError('%s: syntax error: invalid arithmetic operator (error token is "%s")' % (word, body))
    return sign * value


def capped(value, cap, scope):
    return cap if arith(value, scope) > cap else value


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


def wait_total(repo, total, ceiling, span):
    """The wait's total seconds: <total> capped at <ceiling>, else ci_bound's, <span> when that crashes; None,
    with a warning, when the pull_request workflow cannot be looked up."""
    if total:
        total = capped(total, ceiling, {})
    else:
        try:
            total = ci_bound(repo, ceiling)
            if tunables.read("VERI_CI_CEILING"):
                total = str(min(ceiling, int(total)))
        except WorkflowNotFound as lookup:
            warn("%s: %s" % (WORKFLOW_LOOKUP_REFUSAL, lookup))
            return None
        except Exception:
            print_crash()
            total = span
    return total
