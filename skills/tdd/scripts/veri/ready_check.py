"""ready-check.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import contextlib
import functools
import io
import json
import operator
import os
import secrets
import shlex
import shutil
import sys
import tempfile
import time
import urllib.parse

import ci_on_pr
import ensure_run_state_ignored
import git
import github
import launch_floor
import paths
import permission_probe
import run_dir
import tunables
from case_reader import is_test_path
from github import gh_probe as gh
from github import push_dry_run
from tier_run import TierRuns, default_tip, resolved_tier
from wait_ci import trigger_lines

USAGE = "usage: ready-check.sh [--no-suites] [--no-permissions] [repo-root]"
WAIT_BOUND = 590  # detach-command.sh wait's own default
CALL_BOUND = WAIT_BOUND - 30  # one call's whole run, probe and tiers together, inside a 600 s tool call
PUSH_FLAG_PATH = "permissions.push".split(".")
call_deadline = None  # time.monotonic() at which this call's waiting must end; main sets it


def remaining(cap):
    """Whole seconds left before call_deadline, at most <cap>; <cap> when no deadline is set."""
    if call_deadline is None:
        return cap
    return max(0, min(cap, int(call_deadline - time.monotonic())))


def workflow_names(tip):
    """The paths under .github/workflows/ at <tip>."""
    return git.git("ls-tree", "--name-only", tip, ".github/workflows/", capture_output=True, text=True).stdout.split()


def triggers_on(event):
    tip = default_tip()
    for name in workflow_names(tip):
        text = git.git("show", tip + ":" + name, capture_output=True, text=True).stdout
        if any(event in line for line in trigger_lines(text)):
            return True
    return False


def detect_tier(tier):
    """detect-test-command.sh --tier <tier>'s exit code."""
    return resolved_tier(tier)[0]


def tier_row(tier):
    def check():
        code = detect_tier(tier)
        if code == 2:
            return f"{tier} tier", f"no answer was obtained (exit 2 from detect-test-command.sh --tier {tier})"
        return f"{tier} tier", None if code != 3 else f"add a `veri: {tier} tests:` line to CLAUDE.md"
    return check


def one_test_file_row():
    code = detect_tier("one test file")
    if code == 2:
        return "one test file", 'no answer was obtained (exit 2 from detect-test-command.sh --tier "one test file")'
    return "one test file", None if code == 0 else (
        'add a `veri: one test file: <command>` line to CLAUDE.md, the command taking the test file as "$1"')


def pull_request_row():
    holds = bool(ci_on_pr.declared()) or triggers_on("pull_request")
    return "pull_request", None if holds else (
        "add a workflow under .github/workflows/ that triggers on pull_request, add a `veri: ci on pr: 0|1` line "
        "to CLAUDE.md, or set VERI_CI_ON_PR")


def push_row():
    return "push", None if triggers_on("push") else (
        "add a workflow under .github/workflows/ that triggers on push to the default branch")


def test_file_row():
    holds = any(is_test_path(f) for f in git.git("ls-files", capture_output=True, text=True).stdout.splitlines())
    return "test file", None if holds else "track at least one test file"


def tdd_ignored_row():
    return ".tdd/", None if git.git("check-ignore", "-q", run_dir.spec("", 0), capture_output=True,
                                    text=True).returncode == 0 else "add `.tdd/` to .gitignore"


def gh_auth_row():
    return "gh auth", None if gh("api", "user").returncode == 0 else "run `gh auth login`"


def push_access_row():
    pushed = gh("api", "repos/{owner}/{repo}")
    try:
        can_push = functools.reduce(operator.getitem, PUSH_FLAG_PATH, json.loads(pushed.stdout))
    except (ValueError, KeyError, TypeError):
        can_push = False
    return "push access", None if can_push else "ask for write access to the repository, or use an account that has it"


def listed_label_row(label):
    """The row for <label>: ok when its REST read finds it; a failing read fails it like a missing label."""
    try:
        exists = github.gh_label_exists(label)
    except github.NoAnswer:
        exists = False
    return f"label {label}", None if exists else f"create the `{label}` label in the repository"


def label_row():
    label = tunables.get("VERI_LABEL")
    if not label:
        return "label", "VERI_LABEL is set but empty: name a label or leave VERI_LABEL unset"
    return listed_label_row(label)


# The run-state labels a run writes and never creates (#4081): a repository lacking one learns it here, not mid-run.
STATE_LABELS = ("pr-ready", "bailed", "parked", "stopped")


def state_label_row(label):
    return lambda: listed_label_row(label)


class Fix(str):
    """A failing row's fix (one command) with the reason the row fails, printed before it."""

    def __new__(cls, command, reason):
        fix = super().__new__(cls, command)
        fix.reason = reason
        return fix


class Neutral(str):
    """A row's verdict that is neither ok nor fail: printed as its own word, and counted as no fail."""


NOT_VERIFIABLE = Neutral("not verifiable")


def granted_scopes(answer):
    """The scopes the X-OAuth-Scopes header of `gh api -i user`'s <answer> lists; None with no such header (a
    fine-grained token)."""
    head = answer.split("\r\n\r\n", 1)[0].split("\n\n", 1)[0]
    for line in head.splitlines():
        name, _, value = line.partition(":")
        if name.strip().lower() == "x-oauth-scopes":
            return [scope.strip() for scope in value.split(",") if scope.strip()]
    return None


def origin_is_https():
    return git.git("remote", "get-url", "--push", "origin", capture_output=True, text=True).stdout.strip().startswith("https://")


def token_scopes_row():
    needed = ["repo", "workflow"] if origin_is_https() else ["repo"]
    user = gh("api", "-i", "user")
    status = (user.stdout or "").lstrip().split("\n", 1)[0].strip()
    if user.returncode != 0 and status.startswith("HTTP/"):
        return "token scopes", f"GitHub answered {status} to gh api -i user"
    if user.returncode != 0:
        return "token scopes", f"no answer was obtained (gh api -i user exited {user.returncode})"
    granted = granted_scopes(user.stdout)
    if granted is None:
        return "token scopes", NOT_VERIFIABLE
    missing = [scope for scope in needed if scope not in granted]
    return "token scopes", "gh auth refresh -s " + ",".join(missing) if missing else None


def selection_label_row(name):
    path = f"repos/{{owner}}/{{repo}}/labels/{urllib.parse.quote(name, safe='')}"
    answered = gh("api", path)
    if answered.returncode == 0:
        return f"label {name}", None
    if "HTTP 404" in (answered.stderr or ""):
        return f"label {name}", f"gh label create {shlex.quote(name)}"
    return f"label {name}", f"no answer was obtained (gh api {path} exited {answered.returncode})"


def priority_label_row():
    return selection_label_row(tunables.get("VERI_PRIORITY_LABEL"))


def bug_label_row():
    return selection_label_row("bug")


SKIPPED = Neutral("skipped")


def actions_read_row():
    if not workflow_names(default_tip()):
        return "actions read", SKIPPED
    readable = gh("api", "repos/{owner}/{repo}/actions/runs?per_page=1").returncode == 0
    return "actions read", None if readable else "grant the token read access to Actions (`actions: read`)"


def writable(path):
    """Whether the user can write <path>, or create it in the nearest directory that exists."""
    while not os.path.exists(path):
        path = os.path.dirname(path) or "."
    return os.access(path, os.W_OK)


def run_state_ignore_row():
    common = git.git("rev-parse", "--git-common-dir", capture_output=True, text=True).stdout.strip()
    for path in (os.path.abspath(".gitignore"), os.path.join(os.path.abspath(common), "info", "exclude")):
        with contextlib.redirect_stderr(io.StringIO()):
            present = ensure_run_state_ignored.has_rule(path)
        if present is None:
            shown = " ".join("-e " + shlex.quote(line) for line in ensure_run_state_ignored.RULE)
            return "run-state ignore", Fix(
                f"grep -nF {shown} {shlex.quote(path)}",
                f"{path} carries veri's run-state rule only in part, or out of order: complete "
                "those lines, in that order, or remove them")
        if not present and not writable(path):
            return "run-state ignore", f"chmod u+w {shlex.quote(path)}"
    return "run-state ignore", None


def ssh_chosen():
    """Whether the user already chose how git runs ssh: GIT_SSH_COMMAND or GIT_SSH set, or core.sshCommand
    configured."""
    if os.environ.get("GIT_SSH_COMMAND") or os.environ.get("GIT_SSH"):
        return True
    return bool(git.git("config", "--get", "core.sshCommand", capture_output=True, text=True).stdout.strip())


def push_dry_run_row():
    probe = "HEAD:refs/heads/veri-permission-probe-" + secrets.token_hex(4)
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    if not ssh_chosen():
        env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
    pushed = push_dry_run(probe, env)
    if pushed.returncode == 0:
        return "push dry-run", None
    said = [line.strip() for line in pushed.stderr.splitlines() if line.strip()]
    return "push dry-run", said[-1] if said else f"git push --dry-run origin exited {pushed.returncode}"


def bypass_permissions_row():
    """One haiku `claude -p` started as a leaf is, in a scratch directory under .tdd/, asked to write a nonce file
    with Bash and another with Write: ok iff both hold the nonce and it lists no permission denial. The scratch
    directory, and a .tdd/ made for it, are removed on every way out."""
    tdd = ".tdd"
    made_tdd = not os.path.exists(tdd)
    os.makedirs(tdd, exist_ok=True)
    scratch = tempfile.mkdtemp(prefix="bypass-probe-", dir=tdd)
    try:
        return permission_probe.probe_bypass(scratch, max(1, remaining(permission_probe.PROBE_TIMEOUT)))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
        if made_tdd:
            with contextlib.suppress(OSError):
                os.rmdir(tdd)


def subagent_permissions_row():
    modes, allowed = permission_probe.merged_permissions()
    if "bypassPermissions" in modes:
        return "subagent permissions", None
    wanted = ["Bash(git *)"]
    command = resolved_tier("all")[1]
    if command:
        wanted.append(f"Bash({command})")
    clone = tunables.read("VERI_SKILL_CLONE")
    scripts = os.path.join(clone, "scripts") if clone else paths.resolved_scripts_of(__file__)
    wanted.append(f"Bash({scripts}/*)")
    missing = [rule for rule in wanted if rule not in allowed]
    if not missing:
        return "subagent permissions", None
    return "subagent permissions", ("the dev session's subagents would prompt; add to permissions.allow: "
                                    + ", ".join(missing))


def bash_row():
    holds = launch_floor.bash_refusal("ready-check") == 0
    return "bash", None if holds else "install bash 5 or newer (`brew install bash`) and put it first on PATH"


def python_row():
    holds = launch_floor.python_refusal("ready-check") == 0
    return "Python", (None if holds
                      else f"install Python {launch_floor.python_floor()} or newer and put it first on PATH")


CHECKS = (tier_row("fast"), tier_row("all"), one_test_file_row, pull_request_row, push_row, test_file_row,
          tdd_ignored_row, gh_auth_row, push_access_row, label_row, *map(state_label_row, STATE_LABELS),
          token_scopes_row, priority_label_row, bug_label_row, actions_read_row, run_state_ignore_row,
          push_dry_run_row, bypass_permissions_row, subagent_permissions_row, bash_row, python_row)
# The permission rows (PRD 016.6a-c), which --no-permissions skips: RD7's rows are cheap and refuse a run, these only
# warn.
PERMISSION_CHECKS = (token_scopes_row, priority_label_row, bug_label_row, actions_read_row, run_state_ignore_row,
                     push_dry_run_row, bypass_permissions_row)
# The permission rows' check version, which preflight's .tdd/permissions-checked record carries: raise it whenever a
# permission row's probe changes, so every clone's record goes stale and the rows run again (PRD 016.9).
PERMISSIONS_CHECK_VERSION = 2


def permission_row_names():
    """The names PERMISSION_CHECKS' rows print under, in order."""
    return ["token scopes", "label " + tunables.get("VERI_PRIORITY_LABEL"), "label bug", "actions read",
            "run-state ignore", "push dry-run", "bypassPermissions"]


def rendered(name, verdict):
    if verdict is None:
        return f"ok    {name}"
    if isinstance(verdict, Neutral):
        return f"{verdict}  {name}"
    if isinstance(verdict, Fix):
        return f"fail  {name}: {verdict.reason}; run `{verdict}`"
    return f"fail  {name}: {verdict}"


def main(argv):
    """One call, its probe and tiers bounded together by CALL_BOUND counted from here."""
    global call_deadline
    call_deadline = time.monotonic() + CALL_BOUND
    try:
        return checked(argv)
    finally:
        call_deadline = None


def parsed_arguments(argv):
    """(suites, permissions, the arguments after the leading flags), or None when those break USAGE."""
    flags = []
    while argv and argv[0] in ("--no-suites", "--no-permissions") and argv[0] not in flags:
        flags.append(argv[0])
        argv = argv[1:]
    if len(argv) > 1 or any(a.startswith("-") for a in argv):
        return None
    return "--no-suites" not in flags, "--no-permissions" not in flags, argv


def entered_root(argv):
    """chdir to <argv>'s root, else to the main working tree, and return it absolute; with neither, the cwd."""
    try:
        root = argv[0] if argv else run_dir.main_tree()
    except run_dir.NoMainTree:
        if git.git("rev-parse", "--git-dir", capture_output=True).returncode == 0:
            raise
        root = None
    if root is not None:
        os.chdir(root)
    return os.path.abspath(root) if root is not None else os.getcwd()


def checked(argv):
    parsed = parsed_arguments(argv)
    if parsed is None:
        print(USAGE, file=sys.stderr)
        return 2
    suites, permissions, positional = parsed
    root = entered_root(positional)
    inside = git.git("rev-parse", "--git-dir", capture_output=True, text=True)
    if inside.returncode != 0:
        print(f"ready-check.sh: not a git repository\n{USAGE}", file=sys.stderr)
        return 2
    results = [check() for check in CHECKS if permissions or check not in PERMISSION_CHECKS]
    deadline = call_deadline if call_deadline is not None else time.monotonic() + CALL_BOUND
    tier_runs, waiting = TierRuns(time, deadline).rows(root) if suites else ([], None)
    results += tier_runs
    failed = sum(1 for _, verdict in results if verdict and not isinstance(verdict, Neutral))
    rows = [rendered(name, verdict) for name, verdict in results]
    print(*rows, sep="\n")
    if waiting:
        print("waiting on " + waiting)
        return 3
    if failed:
        print(f"not ready — {failed} rows to fix")
        return 1
    print("ready")
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
