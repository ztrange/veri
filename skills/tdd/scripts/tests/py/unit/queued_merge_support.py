"""What the cases split from test_queued_merge.py share."""
import json
import os

PR = "https://github.com/o/r/pull/7"


ARGV = [PR, "/wt", "feature", "the capability"]


ORIGIN_SHA = "1111111"


PUSHED_HEAD = "abc1234"


MERGE_SHA = "fedcba9"


TAG_OID = "7a90000"


GUARDED_DELETE = "git -C /wt update-ref -d refs/tags/v0.11 %s" % TAG_OID


PID = str(os.getpid())


def make_fake_processes(fake_processes, monkeypatch):
    """conftest's fake in its legacy form, fake_processes(answer) -> calls, answering every entry point Popen included
    (the network calls run under github.bounded_group); os.killpg reaches the fake children by pid, never a real group."""
    fakes = []

    def every_entry(answer=None):
        fake = fake_processes.answers({}, default=answer or (lambda line, **_: (0, "", "")))
        fakes.append(fake)
        return fake.calls

    every_entry.answers = fake_processes.answers
    monkeypatch.setattr(os, "killpg", lambda group, sig: [c.send_signal(sig) for f in fakes for c in f.popens if c.pid == group])
    return every_entry


def scenario(fake_processes, take=0, ci=(0,), merged=None, gh_code=0, fail=(), diverged=False, lease_readable=True, behind=False, dirty=False, tags="v0.10\nv0.9\n"):
    """A queued merge's world: the lock, CI's answers in order, GitHub's merged answer, the clone's tags as
    `git tag --sort=-v:refname` lists them, and commands that fail."""
    if merged is None:
        merged = json.dumps({"merged": True, "merge_commit_sha": "fedcba9"})
    state = {"rebased": False, "ci": list(ci), "merged": False}

    def answer(line, **_):
        for needle in fail:
            if needle in line:
                return 1, "", "%s refused" % needle
        if line.startswith("merge-lock.sh take"):
            return take, "", ""
        if "rebase origin/main" in line:
            state["rebased"] = True
        if "pr merge" in line:
            state["merged"] = True
        is_put = "gh api" in line and "pulls/7/merge" in line
        if is_put and gh_code == 0:
            state["merged"] = True
        if "merge-base --is-ancestor" in line and "origin/main" in line:
            return 1, "", ""
        if behind and "merge-base --is-ancestor" in line:
            return (1 if line.endswith(" HEAD") else 0), "", ""
        if dirty and "status --porcelain" in line:
            return 0, " M file\n", ""
        if "merge-base --is-ancestor" in line and (ORIGIN_SHA in line or "origin/feature" in line):
            return (1 if diverged else 0), "", ""
        if "rev-parse --verify origin/main" in line or "rev-parse origin/main" in line:
            return 0, ("later00" if state["merged"] else "pre0000") + "\n", ""
        if "wait-ci.sh" in line:
            return state["ci"].pop(0), "", ""
        if "rev-parse --verify refs/remotes/origin/feature" in line and not lease_readable:
            return 1, "", "fatal: Needed a single revision"
        if "rev-parse --verify refs/remotes/origin/feature" in line:
            return 0, (ORIGIN_SHA if not state["rebased"] else "2222222") + "\n", ""
        if "rev-parse --verify HEAD" in line:
            return 0, (PUSHED_HEAD if state["rebased"] else "0000000") + "\n", ""
        if "--git-common-dir" in line:
            return 0, "/main/.git\n", ""
        if line.endswith("worktree list --porcelain"):
            return 0, "worktree /main\n", ""
        if "ls-remote --heads origin refs/heads/feature" in line:
            return 0, "9999999\trefs/heads/feature\n", ""  # origin still holds the branch unless a case says otherwise
        if line == "git -C /wt rev-parse --verify refs/tags/v0.11":
            return 0, TAG_OID + "\n", ""
        if "tag --sort=-v:refname" in line:
            return 0, tags, ""
        if "gh api" in line and "issues?labels=veri-owed" in line:
            return 0, "[]", ""
        if "gh api" in line and not is_put and not state["merged"]:
            return 0, json.dumps({"state": "open", "merged": False, "head": {"sha": "9999999"}}), ""
        if line.startswith("gh api"):
            return gh_code, merged, ""
        return 0, "", ""

    return fake_processes(answer)


def first(calls, needle):
    return next((i for i, c in enumerate(calls) if needle in c), None)


def cleaned(calls):
    return [c for c in calls if "--delete" in c or "worktree remove" in c or " tag -a " in c]
