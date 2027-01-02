"""rebase-onto-default.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import functools
import pathlib
import re
import subprocess
import sys
import typing

import entry
import event
import github_outage
import pinned_scripts
import run_dir
import run_pins
import skill_edit_rows
import stack_branch
from git import git

USAGE = "usage: rebase-onto-default.sh [--graded-only] | --resolved <onto-sha>"
MERGE_BASE = "merge-base"
IS_ANCESTOR = "--is-ancestor"
FETCH_ATTEMPTS = 3
NOTHING_TO_DO = 3
refuse = functools.partial(entry.refuse, prefix="rebase-onto-default: ")


def output(*args, **kwargs):
    return git(*args, text=True, stdout=subprocess.PIPE, **kwargs).stdout.rstrip("\n")


def git_file(name):
    return pathlib.Path(output("rev-parse", "--git-path", name)).resolve()


def kept_files():
    kept = git_file("kept-tdd-appends.diff")
    return sorted(kept.parent.glob(kept.name + "*"))


def saved_files(saved):
    return " ".join(str(p) for p in [saved, *kept_files()])


def rebase_in_progress():
    return any(pathlib.Path(path).is_dir() for path in output(
        "rev-parse", "--git-path", "rebase-merge", "--git-path", "rebase-apply").splitlines())


def unit_lines(text):
    return {line.split()[0]: line for line in text.splitlines()}


def union_graded(path):
    base, onto, branch = (unit_lines(output("show", f":{stage}:{path}")) for stage in (1, 2, 3))
    merged = onto | {unit: row for unit, row in branch.items() if row != base.get(unit)
                          and git("diff", "--quiet", "HEAD", "REBASE_HEAD", "--", unit.split("#")[0]).returncode != 0}
    pathlib.Path(path).write_text("".join(row + "\n" for row in merged.values()))
    git("add", path, text=True)


ROW_ID = re.compile(r"\|\s*([A-Za-z]+)(\d+)\s*\|")


def live_duplicates(commit, path):
    """The IDs <commit>'s <path> gives to more than one row whose Requirement cell is not `(dropped)`."""
    rows = git("show", f"{commit}:{path}", text=True, stdout=subprocess.PIPE,
               stderr=subprocess.DEVNULL).stdout.splitlines()
    ids = [m.group(1) + m.group(2) for m, row in ((ROW_ID.match(r), r) for r in rows)
           if m and row.split("|")[2].strip() != skill_edit_rows.DROPPED]
    return [i for i in sorted(set(ids), key=ids.index) if ids.count(i) > 1]


def held_duplicates(commit, base):
    """Each `<path>: <ID>` a REQUIREMENTS.md at <commit> holds on more than one live row and <base> did not (#5098).

    A duplicate <base> already held is not the branch's, and a `(dropped)` row beside a live one is the pair a rebase
    that kept a dropped row's ID leaves, so neither is refused."""
    held = []
    for path in output("ls-tree", "-r", "--name-only", commit).splitlines():
        if pathlib.PurePath(path).name == "REQUIREMENTS.md":
            had = set(live_duplicates(base, path))
            held += [f"{path}: {i}" for i in live_duplicates(commit, path) if i not in had]
    return held


def recorded_base():
    issue = run_dir.branch_issue(output("symbolic-ref", "--quiet", "--short", "HEAD"))
    return run_pins.branch_base(issue, run_dir.main_tree_from_files()) if issue else ""


def branch_base(onto):
    """The run's recorded branch base, else (no run, no record) HEAD's merge base with <onto>."""
    try:
        recorded = recorded_base()
    except OSError:
        recorded = ""
    if recorded and git(MERGE_BASE, IS_ANCESTOR, recorded, "HEAD", text=True,
                    stderr=subprocess.DEVNULL).returncode == 0:
        return recorded
    return output(MERGE_BASE, "HEAD", onto)


def renumber_requirement_ids(onto):
    """Renumber each row the rebase left sharing its ID in a REQUIREMENTS.md with a row of <onto>'s file (#4922).

    Only a duplicated ID moves, and only the copy <onto> does not hold: a row the branch reworded keeps its ID."""
    paths = [p for p in output("diff", "--name-only", "--diff-filter=AM", onto, "HEAD").splitlines()
             if pathlib.PurePath(p).name == "REQUIREMENTS.md"]
    changed = []
    for path in paths:
        old = git("show", f"{onto}:{path}", text=True, stdout=subprocess.PIPE,
                  stderr=subprocess.DEVNULL).stdout.splitlines()
        lines = pathlib.Path(path).read_text().splitlines(keepends=True)
        ids = [m.groups() for m in map(ROW_ID.match, lines) if m]
        used = set(ids)
        for n, line in enumerate(lines):
            m = ROW_ID.match(line)
            if m and ids.count(m.groups()) > 1 and line.rstrip("\n") not in old \
                    and line.split("|")[2].strip() != skill_edit_rows.DROPPED:
                top = max(int(d) for p, d in used if p == m.group(1))
                used.add((m.group(1), str(top + 1)))
                lines[n] = line.replace(m.group(0), f"| {m.group(1)}{top + 1} |", 1)
                changed.append(path)
        pathlib.Path(path).write_text("".join(lines))
    if changed:
        git("commit", "-q", "-m", "docs: renumber requirement rows the rebase base already holds",
            "--", *sorted(set(changed)), text=True, stdout=subprocess.DEVNULL, check=True)


def record_branch_base(onto, done, doing=None):
    """Re-record a run branch's base as <onto>, the record a resume reads its fast command at (#4374).

    Returns `done`, or the refusal, led by `doing` (else what the rebase did), when the write fails; a branch that
    is no run's records nothing."""
    issue = run_dir.branch_issue(output("symbolic-ref", "--quiet", "--short", "HEAD"))
    if issue:
        main = run_dir.main_tree_from_files()
        record = run_dir.issue_file(main, issue, run_pins.BRANCH_BASE)
        try:
            run_pins.write_branch_base(main, issue, onto)
        except OSError as error:
            doing = doing or f"{'up to date with' if done == NOTHING_TO_DO else 'rebased onto'} {onto}, but"
            return refuse(f"{doing} could not re-record"
                          f" the branch base {record}: {error.strerror}")
    return done


def main(argv):
    if argv[:1] == ["--resolved"]:
        return resolved(argv[1:])
    try:
        return event.stage("rebase", lambda: rebase(argv), event.RunPlace("", None, True))
    finally:
        tree = run_dir.worktree_root_from_files()
        if run_dir.main_of_worktree(tree):
            pinned_scripts.hand_to_leaf_user(tree)


def resolved(args):
    """A conflicted rebase resolved onto <onto-sha> by hand: re-record the base, rebase nothing."""
    if len(args) != 1:
        return refuse("--resolved takes one <onto-sha>", usage=USAGE)
    onto = args[0]
    if not re.fullmatch(r"[0-9a-f]{7,40}", onto):
        return refuse(f"--resolved {onto} is not a hex commit name")
    if git(MERGE_BASE, IS_ANCESTOR, onto, "HEAD", text=True).returncode != 0:
        return refuse(f"HEAD does not contain {onto}; nothing to re-record")
    # The replaced base, printed so a reset to the pre-rebase sha can put it back.
    try:
        replaced = recorded_base()
    except FileNotFoundError:
        replaced = ""
    if record_branch_base(onto, 0, doing=f"--resolved {onto}"):
        return 2
    if replaced:
        sys.stdout.write(f"{replaced}\n")
    return 0


def failed_rebase(callers, graded_only):
    """The outcome of an unfinished `git rebase`: union GRADED-only conflicts under --graded-only, else abort."""
    if callers:
        return refuse("a rebase was already in progress; git rebase refused to start")
    if not rebase_in_progress():
        return refuse("git rebase was refused without a conflict")
    while True:
        conflicts = output("diff", "--name-only", "--diff-filter=U")
        paths = conflicts.splitlines()
        if not (graded_only and paths and all(pathlib.PurePath(c).name == "GRADED" for c in paths)):
            break
        for c in paths:
            union_graded(c)
        git("-c", "core.editor=true", "rebase", "--continue", text=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if rebase_in_progress():
        git("rebase", "--abort", text=True)
        sys.stdout.write(f"{conflicts}\n")
        return 1
    return 0


def keep_appends(saved, appends):
    """Keep the set-aside appends that would not re-apply under a fresh kept-tdd-appends.diff name, and refuse."""
    files = re.findall(r"^\+\+\+ b/(.+)$", appends, re.M)
    base = git_file("kept-tdd-appends.diff")
    kept = next(k for k in (base.with_name(f"{base.name}.{n}") for n in range(1, 10**6))
                if not k.exists())
    saved.rename(kept)
    return refuse(f"could not re-apply the uncommitted appends to"
                  f" {' '.join(files)}; kept at"
                  f" {' '.join(str(p) for p in kept_files())}")


def resolve_onto():
    down = github_outage.git_operations_down(run_dir.main_tree_from_files())
    try:
        default = stack_branch.run_base(remote=not down)[0] or ""
    except stack_branch.Refused as refused:
        return None, refuse(str(refused))
    if not default:
        return None, refuse("refs/remotes/origin/HEAD is not set — no default branch to rebase onto")
    if down:
        onto = output("rev-parse", default)
    else:
        for attempt in range(FETCH_ATTEMPTS):
            if git("fetch", "-q", "origin", text=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0 and attempt == 0:
                return None, refuse("git fetch of origin failed")
            remote = git("ls-remote", "origin", f"refs/heads/{default}", text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            if remote.returncode != 0 and attempt == 0:
                return None, refuse(f"git ls-remote of refs/heads/{default} on origin failed")
            onto = output("rev-parse", f"origin/{default}")
            if onto == re.match(r"\S*", remote.stdout).group():
                break
        else:
            return None, refuse(f"origin/{default} is stale — it is not the sha origin reports")
    return onto, 0


def reapply_set_aside(saved):
    if saved.is_file():
        if git("apply", text=True, input=saved.read_text(), stderr=subprocess.DEVNULL).returncode != 0:
            return refuse(f"could not re-apply the set-aside appends; kept at"
                          f" {saved_files(saved)}")
        saved.unlink()
    return 0


def set_aside_appends(saved):
    changed = [line[3:] for line in output("status", "--porcelain", "--untracked-files=no").splitlines()]
    outside = [path for path in changed if not path.startswith(".tdd/")]
    if outside:
        return "", refuse("tracked changes outside .tdd would block the rebase: " + " ".join(outside))
    dirty = bool(changed)
    appends = output("diff", "HEAD", "--", ".tdd") if dirty else ""
    if appends:
        saved.write_text(appends + "\n")
        git("checkout", "HEAD", "--", ".tdd", text=True)
    return appends, 0


class RebaseRequest(typing.NamedTuple):
    onto: str
    callers: bool
    graded_only: bool


def run_rebase(request):
    if git("rebase", "-q", request.onto, text=True, stdout=subprocess.DEVNULL).returncode == 0:
        return 0
    return failed_rebase(request.callers, request.graded_only)


def record_rebased(pre, onto):
    renumber_requirement_ids(onto)
    # A run's branch now sits on <onto>: re-record its branch base.
    if record_branch_base(onto, 0):
        return 2
    sys.stdout.write(f"{pre}\n{onto}\n")
    return 0


def restore_appends(saved, appends, reapplied):
    if reapplied:
        saved.unlink()
        return 0
    return keep_appends(saved, appends)


def rebase_keeping_appends(saved, appends, request):
    outcome = 0
    try:
        outcome = run_rebase(request)
    finally:
        if appends:
            reapplied = git("apply", text=True, input=appends + "\n",
                            stderr=subprocess.DEVNULL).returncode == 0
    if appends:
        refused = restore_appends(saved, appends, reapplied)
        if refused:
            return refused
    return outcome


def rebase(argv):
    graded_only = "--graded-only" in argv
    onto, refused = resolve_onto()
    if refused:
        return refused
    saved =git_file("set-aside-tdd-appends.diff")
    refused = reapply_set_aside(saved)
    if refused:
        return refused
    if git(MERGE_BASE, IS_ANCESTOR, onto, "HEAD", text=True).returncode == 0:
        # Up to date still re-records: a rebase whose record write failed must not leave the old base behind.
        return record_branch_base(onto, NOTHING_TO_DO)
    pre = output("rev-parse", "HEAD")
    held = held_duplicates(pre, branch_base(onto))
    if held:
        return refuse("the branch already holds a duplicate requirement ID, so no rebase renumbers it: "
                      + "; ".join(held))
    callers = rebase_in_progress()
    appends, refused = set_aside_appends(saved)
    if refused:
        return refused
    outcome = rebase_keeping_appends(saved, appends, RebaseRequest(onto, callers, graded_only))
    if outcome:
        return outcome
    return record_rebased(pre, onto)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
