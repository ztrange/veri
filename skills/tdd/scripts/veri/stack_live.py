"""What keeps the stack live, for stack_land: the open pull requests onto it and the living conductors."""
import json
import subprocess

import github
import journal_files
import pid_file


def _pulls_onto(stack):
    """The urls of the open pull requests whose base is <stack>, kept only when the answer itself names <stack> as the
    base ref and the pull request's head is in this repository (Pull.cross_repository): a fork's, which anyone can open,
    keeps nothing live."""
    run = github.gh_api("repos/{owner}/{repo}/pulls?state=open&base=%s&per_page=100" % stack, stderr=subprocess.PIPE)
    raws = json.loads(run.stdout)
    return [pr.html_url for raw, pr in zip(raws, github.pulls_in(run.stdout), strict=True)
            if (raw.get("base") or {}).get("ref") == stack and not pr.cross_repository]


def _living_conductors():
    """The runs (`#<n>`) whose journal's last conductor-start names a living conductor, as status.sh's Running section
    reads them."""
    lives = []
    for path, events in journal_files.journals("stack-land.sh"):
        starts = [e for e in events if e.get("event") == "conductor-start"]
        if starts and pid_file.conductor_alive(starts[-1]):
            lives.append(journal_files.run_name(path))
    return lives


def live(stack):
    """What keeps <stack> live, said in a few words: the open pull requests onto it, else the living conductors; None
    when it is idle."""
    pulls = _pulls_onto(stack)
    if pulls:
        return "open pull requests onto %s: %s" % (stack, " ".join(pulls))
    conductors = _living_conductors()
    return "living conductors: %s" % " ".join(conductors) if conductors else None
