"""issue-worktree.sh's worktree handling, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass

import entry
import event_log
import git as git_module
import github
import github_outage
import paths
import pinned_scripts
import run_dir
import stack_branch
import tunables
from git import default_branch, git, symref_default
from github import NoAnswer
from pid_file import ancestors, live_conductor

USAGE = "usage: issue-worktree.sh [--take-over] <n> <slug> | --remove <n>"
PREFIX = "issue-worktree: "
HEADS = "refs/heads/"


class UnknownDefaultBranch(Exception):
    """The default branch cannot be told; str() says why."""


@dataclass(frozen=True)
class Checkout:
    """The worktree a run asks for: <branch> checked out at <path>, for the repository whose main tree is <root>."""
    path: str
    branch: str
    root: str


def positive_whole(n):
    return entry.whole_number(n) is not None


def checkout_holder(registry, branch):
    seen = ""
    for line in registry.split("\n"):
        key, _, value = line.partition(" ")
        if key == "worktree":
            seen = value
        elif key == "branch" and value == HEADS + branch:
            return seen
    return ""


def ref_exists(ref):
    return subprocess.run(["git", "show-ref", "--verify", "--quiet", ref]).returncode == 0


def origin_url():
    got = subprocess.run(["git", "remote", "get-url", "origin"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return got.stdout if got.returncode == 0 else None


def origin_default_branch():
    """The default branch of a clone with an origin; UnknownDefaultBranch when it cannot be told."""
    name = default_branch(remote=False)
    if not name:
        answer = git("ls-remote", "--symref", "origin", "HEAD",
                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        name = symref_default(answer.stdout) or ""
    if not name:
        raise UnknownDefaultBranch("cannot determine origin's default branch"
                                   " (no refs/remotes/origin/HEAD, and the remote did not name one)")
    return name


def local_default_branch():
    """The default branch of a clone with no origin; UnknownDefaultBranch when it cannot be told."""
    name = default_branch(remote=False) or next(
        (name for name in ("main", "master") if ref_exists(HEADS + name)), "")
    if not name:
        raise UnknownDefaultBranch("cannot determine the default branch (no origin/HEAD, no local main or master)")
    return name


def remote_issue_branch(issue):
    answer = git("ls-remote", "--heads", "origin", HEADS + "%s-*" % issue,
                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if answer.returncode != 0:
        return None
    for line in answer.stdout.split("\n"):
        name = line.partition("\t" + HEADS)[2]
        if name:
            return name
    return ""


def github_origin(url):
    """Whether GitHub can be asked about origin's pull requests:
    a fixture directory is set, or <url> is a remote URL."""
    return bool(tunables.read("VERI_GH_JSON") or re.match(r"^(\w+://(?!/)|[^/@]+@[^/]+:)", url.strip()))


def claiming_pr(issue, url):
    if not github_origin(url):
        return ""
    try:
        prs = github.open_pulls("body,state,url,isCrossRepository")
    except (NoAnswer, OSError):
        return None
    for pr in prs:
        if pr.state == "OPEN" and not pr.cross_repository and issue in github.closed_issues(pr.body):
            return pr.url or "an open PR"
    return ""


def joined_claim(issue, url, stack):
    """True when a pull request merged into <stack> closes <issue> (its run joined the stack), False when none does or
    origin is not one GitHub can be asked about, None when GitHub gave no answer."""
    if not github_origin(url):
        return False
    try:
        return int(issue) in github.joined_issues(stack)
    except (NoAnswer, OSError, ValueError):
        return None


def worktree_add(*args):
    return subprocess.run(["git", "worktree", "add", "-q", *args], stdout=sys.stderr).returncode


def recorded_snapshot(path):
    try:
        with open(run_dir.run_file(path, "pinned-scripts/.snapshot-dir")) as where:
            return where.read()
    except OSError:
        return ""


def remove_worktree(path):
    status = subprocess.run(["git", "-C", path, "status", "--porcelain"],
                            stdout=subprocess.PIPE, stderr=sys.stderr, text=True)
    if status.stdout:
        sys.stderr.write("issue-worktree: %s has uncommitted changes — refusing to remove it\n" % path)
        return 2
    snapshot = recorded_snapshot(path)
    ours = pinned_scripts.snapshot_made_for(snapshot, path)
    removed = subprocess.run(["git", "worktree", "remove", path], stdout=sys.stderr, stderr=sys.stderr)
    if removed.returncode == 0 and ours:
        try:
            pinned_scripts.remove_tree(snapshot)
        except OSError as error:
            sys.stderr.write("issue-worktree: could not remove the snapshot %s: %s\n" % (snapshot, error))
            return 2
    elif removed.returncode == 0 and snapshot and not pinned_scripts.snapshot_gone(snapshot):
        sys.stderr.write("issue-worktree: %s is not a snapshot veri made for %s — left in place\n"
                         % (snapshot, path))
    return entry.to_contract(removed.returncode)


def hand_back(path):
    pid = live_conductor(path)
    if pid is not None and int(pid) not in ancestors():
        sys.stderr.write("issue-worktree: %s is held by a live conductor (pid %s)"
                         " — refusing to hand back a run in flight\n" % (path, pid))
        return 2
    if os.path.isdir(path + "/.tdd"):
        open(run_dir.run_file(path, "handed-back"), "w").close()
    give_to_leaf_user(path)
    sys.stdout.write(path + "\n")
    return 0


def give_to_leaf_user(path):
    pinned_scripts.hand_to_leaf_user(path)
    if pinned_scripts.cloud_root():
        common = git("rev-parse", "--git-common-dir", stdout=subprocess.PIPE, text=True).stdout.strip()
        git("config", "core.sharedRepository", "group")
        create_commit_message_file(path)
        pinned_scripts.share_with_leaf_user(common)


def create_commit_message_file(path):
    if not os.path.isfile(path + "/.git"):
        return
    with open(path + "/.git") as pointer:
        own = pointer.read().removeprefix("gitdir: ").rstrip("\n")
    open(own + "/COMMIT_EDITMSG", "a").close()


def main(argv):
    take_over = argv[:1] == ["--take-over"]
    if take_over:
        argv = argv[1:]
    if take_over and argv[:1] == ["--remove"]:
        return entry.refuse(usage=USAGE)
    if len(argv) < 2 or not argv[0] or not argv[1] or not positive_whole(argv[1] if argv[0] == "--remove" else argv[0]):
        return entry.refuse(usage=USAGE)
    if paths.inside_scripts(__file__):
        return entry.refuse("type this from the repository the issue belongs to,"
                            " not from the skill's own scripts directory", prefix=PREFIX)
    registry = subprocess.run(["git", "worktree", "list", "--porcelain"], stdout=subprocess.PIPE, text=True)
    if registry.returncode != 0:
        return entry.to_contract(registry.returncode)
    main_tree = registry.stdout.split("\n", 1)[0].removeprefix("worktree ")
    if argv[0] == "--remove":
        return remove_worktree(run_dir.worktree(main_tree, argv[1]))
    path = run_dir.worktree(main_tree, argv[0])
    if "worktree " + path in registry.stdout.split("\n"):
        return hand_back(path)
    branch = "tdd/%s-%s" % (argv[0], argv[1])
    holder = checkout_holder(registry.stdout, branch)
    if holder:
        sys.stderr.write("issue-worktree: branch %s is already checked out in %s"
                         " — another conductor owns it\n" % (branch, holder))
        return 2
    with seeded_log_set_aside(path):
        code = (guarded_take_over if take_over else ordinary_cut)(Checkout(path, branch, main_tree))
    if code == 0:
        give_to_leaf_user(path)
    return code


@contextlib.contextmanager
def seeded_log_set_aside(path):
    tdd = path + "/.tdd"
    found = os.listdir(tdd) if os.path.isdir(tdd) and os.listdir(path) == [".tdd"] else None
    # A launch may seed the run directory with its journal, its pid and the timeout pin it restored from origin.
    if found is None or not all(name in ("events.jsonl", "conductor.pid") or re.fullmatch(r"issue-\d+-timeout", name)
                                for name in found):
        yield
        return
    aside = tempfile.mkdtemp()
    for name in found:
        shutil.move(tdd + "/" + name, aside + "/" + name + ".kept")
    os.rmdir(tdd)
    os.rmdir(path)
    try:
        yield
    finally:
        os.makedirs(tdd, exist_ok=True)
        for name in found:
            if name != "events.jsonl":
                shutil.move(aside + "/" + name + ".kept", tdd + "/" + name)
                continue
            with open(aside + "/" + name + ".kept", "rb") as src:
                event_log.append_bytes(tdd + "/" + name, src.read())
        shutil.rmtree(aside)


def issue_of(branch):
    return branch.split("-", 1)[0].removeprefix("tdd/")


def took_by_this_lane(issue):
    opt_in = tunables.get("VERI_LABEL")
    return tunables.taken_label(opt_in) in github.gh_issue_view(issue, "labels").split("\n")


def issue_branches(issue, *ref_dir):
    root = "refs/" + "/".join(ref_dir) + "/"
    listed = git("for-each-ref", "--format=%(refname)", root + "tdd/%s-*" % issue,
                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True).stdout
    return sorted(line.removeprefix(root) for line in listed.splitlines())


def local_issue_branches(issue):
    return issue_branches(issue, "heads")


def origin_issue_branches(issue):
    return issue_branches(issue, "remotes", "origin")


def handed_out(code, path):
    if code != 0:
        return entry.to_contract(code)
    sys.stdout.write(path + "\n")
    return 0


def resume_local(path, branch):
    return handed_out(worktree_add(path, branch), path)


def resume_from_origin(path, branch):
    return handed_out(worktree_add("--no-track", "-b", branch, path, "origin/" + branch), path)


def add_taken_over(path, branch):
    remote_ref = "refs/remotes/origin/" + branch
    if not ref_exists(HEADS + branch):
        return resume_from_origin(path, branch)
    local, remote = (git("rev-parse", "--verify", "-q", ref, stdout=subprocess.PIPE, text=True).stdout.strip()
                     for ref in (HEADS + branch, remote_ref))
    if local != remote:
        return entry.refuse("the local branch %s is at %s but origin's is at %s — run git branch -f %s origin/%s to"
                            " take origin's run, or push the local branch first to keep it, then run again"
                            % (branch, local, remote, branch, branch), prefix=PREFIX)
    return resume_local(path, branch)


def take_over_cut(path, branch):
    """--take-over: ask origin which `tdd/<n>-*` branch it holds (the requested one, else its only one), fetch it, and
    cut the worktree on a local branch from origin's tip as just fetched; a local branch of that name is used only when
    it is at that same tip. Every network call is bounded by VERI_GIT_NETWORK_TIMEOUT."""
    issue = issue_of(branch)
    listed = git_module.network("ls-remote", "--heads", "origin", HEADS + "tdd/%s-*" % issue)
    if listed.returncode != 0:
        return entry.refuse("git ls-remote origin got no answer (%s) — cannot tell which branch to take over"
                            % " ".join((listed.stderr or "").split()), prefix=PREFIX)
    names = sorted(line.partition("\t" + HEADS)[2] for line in listed.stdout.splitlines() if "\t" + HEADS in line)
    if branch not in names:
        if len(names) != 1:
            return entry.refuse("origin holds %s — nothing to take over as %s"
                                % (", ".join(names) or "no tdd/%s-* branch" % issue, branch), prefix=PREFIX)
        branch = names[0]
    fetched = git_module.network("fetch", "-q", "origin", "+" + HEADS + "%s:refs/remotes/origin/%s" % (branch, branch))
    if fetched.returncode != 0:
        return entry.refuse("git fetch origin %s got no answer (%s) — refusing to take over a run from a stale "
                            "origin/%s"
                            % (branch, " ".join((fetched.stderr or "").split()), branch), prefix=PREFIX)
    return add_taken_over(path, branch)


def created_meanwhile(stack):
    """True when origin now holds refs/heads/<stack>: a push of it was refused because another machine created it."""
    listed = git_module.network("ls-remote", "--heads", "origin", HEADS + stack)
    return listed.returncode == 0 and bool(listed.stdout.strip())


def create_stack_branch(stack):
    """None once origin holds <stack>, created at origin's default branch, else the refusal's code."""
    default = origin_default_branch()
    fetched = git_module.network("fetch", "-q", "origin",
                                 "+" + HEADS + "%s:refs/remotes/origin/%s" % (default, default))
    if fetched.returncode != 0:
        return entry.refuse("git fetch origin %s got no answer (%s) — refusing to create the stack branch %s from a"
                            " stale origin/%s"
                            % (default, " ".join((fetched.stderr or "").split()), stack, default),
                            prefix=PREFIX)
    pushed = git_module.network("push", "origin", "refs/remotes/origin/%s:%s%s" % (default, HEADS, stack))
    if pushed.returncode != 0 and not created_meanwhile(stack):
        return entry.refuse("pushing the stack branch %s to origin at origin/%s was refused or got no answer (%s)"
                            " — no branch and no worktree made"
                            % (stack, default, " ".join((pushed.stderr or "").split())), prefix=PREFIX)
    return None


def add_and_record(path, branch, start, base):
    code = worktree_add("--no-track", "-b", branch, path, start)
    if code == 0:
        record_base(path, issue_of(branch), *base)
    return code


def stack_cut(path, branch, stack):
    """Cut <branch> at <path> from origin/<stack> as just fetched. Every network call is bounded by
    VERI_GIT_NETWORK_TIMEOUT."""
    listed = git_module.network("ls-remote", "--heads", "origin", HEADS + stack)
    if listed.returncode != 0:
        return entry.refuse("git ls-remote origin %s got no answer (%s) — cannot tell whether the stack branch exists"
                            % (stack, " ".join((listed.stderr or "").split())), prefix=PREFIX)
    if not listed.stdout.strip() and (refused := create_stack_branch(stack)) is not None:
        return refused
    fetched = git_module.network("fetch", "-q", "origin", "+" + HEADS + "%s:refs/remotes/origin/%s" % (stack, stack))
    if fetched.returncode != 0:
        return entry.refuse("git fetch origin %s got no answer (%s) — refusing to cut %s from a stale origin/%s"
                            % (stack, " ".join((fetched.stderr or "").split()), branch, stack), prefix=PREFIX)
    read = git_module.git("rev-parse", "--verify", "--quiet", "refs/remotes/origin/%s^{commit}" % stack,
                          capture_output=True, text=True)
    base_sha = read.stdout.strip() if read.returncode == 0 else ""
    if not base_sha:
        return entry.refuse("git rev-parse origin/%s got no answer (exit %d) — no branch and no worktree made"
                            % (stack, read.returncode), prefix=PREFIX)
    return add_and_record(path, branch, "origin/" + stack, (stack, base_sha))


def local_stack_cut(path, branch, stack):
    """Cut <branch> at <path> from the local <stack> branch, asking origin nothing: `.tdd/github-outage` names Git
    Operations and neither Issues nor API Requests, so a fetch or ls-remote of origin would get no answer."""
    read = git_module.git("rev-parse", "--verify", "--quiet", HEADS + "%s^{commit}" % stack,
                          capture_output=True, text=True)
    base_sha = read.stdout.strip() if read.returncode == 0 else ""
    if not base_sha:
        return entry.refuse("GitHub reports a Git Operations outage and this clone holds no local %s branch to cut"
                            " from — no branch and no worktree made" % stack, prefix=PREFIX)
    return add_and_record(path, branch, stack, (stack, base_sha))


def record_base(path, issue, stack, base_sha):
    """Record in the run's own state the base its branch was cut from: `.tdd/issue-<n>-base`, the stack's name, written
    once at the cut, never rewritten, read by stack_branch.run_base; and `.tdd/issue-<n>-base-sha`, origin/<stack>'s sha
    as read for the cut, the `<old-base>` a join's `git rebase --onto` starts from (D27), rewritten by the join."""
    record = run_dir.issue_file(path, issue, "-base")
    os.makedirs(os.path.dirname(record), exist_ok=True)
    if not os.path.exists(record):
        with open(record, "w") as f:
            f.write(stack + "\n")
    with open(run_dir.issue_file(path, issue, "-base-sha"), "w") as f:
        f.write(base_sha + "\n")


def resumable(branch):
    """(<(resume_local or resume_from_origin, the branch) to resume, or None>, <the issue's branch names>,
    <whether this clone tracks origin's <branch>>)."""
    if ref_exists(HEADS + branch):
        return (resume_local, branch), [], False
    on_origin = ref_exists("refs/remotes/origin/" + branch)
    if on_origin and took_by_this_lane(issue_of(branch)):
        return (resume_from_origin, branch), [], on_origin
    names = sorted({*(own := local_issue_branches(issue_of(branch))), *origin_issue_branches(issue_of(branch))})
    if len(names) == 1 and own:
        return (resume_local, names[0]), names, on_origin
    if len(names) == 1 and took_by_this_lane(issue_of(branch)):
        return (resume_from_origin, names[0]), names, on_origin
    return None, names, on_origin


def outage_held_refusal(held):
    """During a Git Operations outage: None when <held>, the issue's branches this clone tracks, is empty, else the
    refusal's code."""
    if held:
        return entry.refuse("GitHub reports a Git Operations outage and this clone already tracks origin/%s"
                            " — another run holds the issue; origin cannot be asked until the outage ends"
                            % held[0], prefix=PREFIX)
    return None


def held_refusal(branch):
    """None when origin does not hold the issue of <branch>, a branch this clone tracks, else the refusal's code."""
    if remote_issue_branch("tdd/" + issue_of(branch)):
        sys.stderr.write("issue-worktree: %s is already on origin — another run holds it;"
                         " to take it over run: issue-worktree.sh --take-over %s\n"
                         % (branch, " ".join(branch.removeprefix("tdd/").split("-", 1))))
        return 2
    return None


def claim_refusal(claim, lookup, claimed):
    """None when <lookup> found no <claim> (""), else the refusal's code: <claimed> for a claim, no answer for None."""
    if claim is None:
        return entry.refuse("%s got no answer — cannot tell whether another run claimed the issue" % lookup,
                            prefix=PREFIX)
    return entry.refuse("%s %s" % (claim, claimed), prefix=PREFIX) if claim else None


def branch_claim_refusal(issue):
    """None when origin holds no branch of the issue, else the refusal's code."""
    return claim_refusal(remote_issue_branch("tdd/" + issue), "git ls-remote origin",
                         "is already on origin — another run claimed the issue")


def pr_claim_refusal(issue, url):
    """None when no open pull request closes the issue, else the refusal's code."""
    return claim_refusal(claiming_pr(issue, url), "the open-PR lookup", "claims the issue (Closes #%s)" % issue)


def join_refusal(branch, url, stack):
    """None when no pull request merged into <stack> claims the issue, else the refusal's code."""
    joined = joined_claim(issue_of(branch), url, stack)
    if joined is None:
        return entry.refuse("the lookup of pull requests merged into %s got no answer"
                            " — cannot tell whether a joined run claims the issue" % stack, prefix=PREFIX)
    if joined:
        return entry.refuse("a pull request merged into the stack branch %s claims the issue (Closes #%s):"
                            " its run has joined and the issue stays claimed until it lands"
                            % (stack, issue_of(branch)), prefix=PREFIX)
    return None


def local_default_cut(path, branch):
    return worktree_add("--no-track", "-b", branch, path, local_default_branch())


def origin_default_cut(path, branch):
    name = origin_default_branch()
    if subprocess.run(["git", "fetch", "-q", "origin", name], stdout=sys.stderr).returncode != 0:
        return entry.refuse("git fetch origin %s failed — refusing to cut %s from a stale origin/%s"
                            % (name, branch, name), prefix=PREFIX)
    return worktree_add("--no-track", "-b", branch, path, "origin/" + name)


def unclaimed_stack(branch, url, read_stack):
    """(<the stack branch <read_stack> names, or None>, <None when no pull request claims the issue, else the refusal's
    code>)."""
    if url is not None and (refused := pr_claim_refusal(issue_of(branch), url)) is not None:
        return None, refused
    try:
        stack = read_stack()
    except stack_branch.Refused as refused:
        return None, entry.refuse(str(refused), prefix=PREFIX)
    return stack, join_refusal(branch, url, stack) if stack and url is not None else None


def new_cut(checkout):
    """Cut a new branch for <checkout> once origin's claims allow it: from the stack branch CLAUDE.md names, else the
    default branch."""
    url = origin_url()
    if url is not None and (refused := branch_claim_refusal(issue_of(checkout.branch))) is not None:
        return refused
    stack, refused = unclaimed_stack(checkout.branch, url, lambda: stack_branch.named(checkout.root))
    if refused is not None:
        return refused
    default_cut = local_default_cut if url is None else origin_default_cut
    try:
        code = (stack_cut(checkout.path, checkout.branch, stack) if stack
                else default_cut(checkout.path, checkout.branch))
    except UnknownDefaultBranch as unknown:
        return entry.refuse(str(unknown), prefix=PREFIX)
    return handed_out(code, checkout.path)


def outage_cut(checkout):
    """new_cut during a Git Operations outage: from the local stack branch alone, asking origin nothing."""
    stack, refused = unclaimed_stack(checkout.branch, origin_url(),
                                     lambda: stack_branch.named(checkout.root, remote=False))
    if refused is not None:
        return refused
    if not stack:
        return entry.refuse("GitHub reports a Git Operations outage and CLAUDE.md names no stack branch, so there"
                            " is no local branch to cut from without fetching origin — no branch and no worktree"
                            " made", prefix=PREFIX)
    return handed_out(local_stack_cut(checkout.path, checkout.branch, stack), checkout.path)


def guarded_take_over(checkout):
    """take_over_cut, refused during a Git Operations outage."""
    if github_outage.git_operations_down(checkout.root):
        return entry.refuse("GitHub reports a Git Operations outage, so origin's branch for the issue can be neither"
                            " listed nor fetched — nothing to take over until it ends", prefix=PREFIX)
    return take_over_cut(checkout.path, checkout.branch)


def ordinary_cut(checkout):
    """Resume the issue's own branch when there is one, else cut a new one."""
    found,names, on_origin = resumable(checkout.branch)
    if found:
        resume, resumed = found
        return resume(checkout.path, resumed)
    if len(names) > 1:
        return entry.refuse("%s exist for the issue — cannot pick one for the requested %s"
                            % (", ".join(names), checkout.branch), prefix=PREFIX)
    if github_outage.git_operations_down(checkout.root):
        refused = outage_held_refusal(names or ([checkout.branch] if on_origin else []))
        return outage_cut(checkout) if refused is None else refused
    refused = held_refusal(checkout.branch) if on_origin else None
    return new_cut(checkout) if refused is None else refused


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
