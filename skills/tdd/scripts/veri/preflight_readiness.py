"""preflight's environment and readiness checks, with the permissions record."""
import contextlib
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile

import preflight_support
import ready_check
import tunables
from preflight_support import call, label, script, stopped


def check_environment(answered=None):
    """Steps 1 and 2's checks before ready-check.sh; the gh call's stdout lands in <answered>["user"], "" when it
    failed."""
    for step, *cmd in ((1, "git", "rev-parse", "--is-inside-work-tree"), (1, "git", "status", "--porcelain"),
                       (2, "gh", "api", "user"), (2, "claude", "auth", "status"),
                       (2, script("leaf-launchable.sh"))):
        code, out, _ = call(*cmd)
        if answered is not None and cmd[0] == "gh":
            answered["user"] = out if code == 0 else ""
        if cmd[1:] == ["status", "--porcelain"] and code == 0 and out.strip() and not only_registered_worktrees(out):
            code = 1
        if cmd[1:] == ["auth", "status"] and '"loggedIn": false' in out:
            code = 1
        if code != 0:
            return stopped(step, label(*cmd), code)
    return None


def only_registered_worktrees(status):
    """True when every path step 1's <status> lists, its untracked directories expanded, is a worktree `git worktree
    list` registers (#4840): a worktree nested in the caller checkout is no dirt of it. Any line but an untracked one
    refuses with no further call."""
    if any(not line.startswith("?? ") for line in status.splitlines()):
        return False
    code, expanded, _ = preflight_support.run_script("git", "status", "--porcelain", "-z", "--untracked-files=all")
    top = preflight_support.run_script("git", "rev-parse", "--show-toplevel")[1].strip()
    listed = preflight_support.run_script("git", "worktree", "list", "--porcelain")[1]
    worktrees = set(re.findall(r"^worktree (.*)$", listed, re.M))
    paths = (os.path.realpath(os.path.join(top, entry[3:])) for entry in expanded.split("\0"))
    return code == 0 and all(path in worktrees for path in paths)


def refusing_rows():
    """The names of the readiness rows whose failure stops a run (RD2, RD3, RD7); every other failing row warns."""
    label = tunables.get("VERI_LABEL")
    return ("fast tier", "all tier", "pull_request", "gh auth", "push access", "label " + label if label else "label")


RECORD_KEYS = ("login", "origin", "version", "date")


def main_working_tree():
    """The main working tree's path, from `git worktree list`'s first entry; None when git gives none."""
    code, out, _ = preflight_support.run_script("git", "worktree", "list", "--porcelain")
    first = out.split("\n", 1)[0] if code == 0 else ""
    return first[len("worktree "):] or None if first.startswith("worktree ") else None


def permission_facts(user_answer):
    """The facts the permission record is keyed on: the gh login (from step 2's `gh api user` answer), a sha256 of
    origin's URL (never the URL, which may carry a credential) and the check's version, as {key: text}; None when any
    cannot be read, so nothing is skipped or written."""
    try:
        login = json.loads(user_answer)["login"]
    except (ValueError, KeyError, TypeError):
        return None
    code, url, _ = preflight_support.run_script("git", "remote", "get-url", "origin")
    url = url.strip() if code == 0 else ""
    if not isinstance(login, str) or not login.strip() or not url or "\n" in login + url:
        return None
    return {"login": login.strip(), "origin": hashlib.sha256(url.encode()).hexdigest(),
            "version": str(ready_check.PERMISSIONS_CHECK_VERSION)}


def permissions_record(main):
    return os.path.join(main, ".tdd", "permissions-checked")


def today():
    """The local date, read once per check: the one clock the permission record is written and judged by."""
    return datetime.date.today()


def recorded_date(path, facts, on):
    """The date <path>'s record holds when it names exactly <facts>; None for one that is missing, unreadable,
    malformed, dated after <on> or written for another login, URL or version: each runs the permission rows."""
    try:
        with open(path) as f:
            lines = f.read().split("\n")
    except (OSError, UnicodeDecodeError):
        return None
    if lines[-1:] == [""]:
        lines.pop()
    held = [line.partition("=") for line in lines]
    if [key for key, eq, _ in held if eq] != list(RECORD_KEYS) or len(held) != len(RECORD_KEYS):
        return None
    record = {key: value for key, _, value in held}
    try:
        date = datetime.date.fromisoformat(record["date"])
    except ValueError:
        return None
    if date > on or any(record[key] != value for key, value in facts.items()):
        return None
    return record["date"]


def write_record(path, facts, on):
    """Write <facts> and the date <on> to <path>, whole or not at all. A write that fails costs only the record: one
    stderr line naming it (relative to the main working tree) and why, the temporary file this call made removed, and
    preflight goes on, the rows simply running again next time."""
    text = "".join(f"{key}={value}\n" for key, value in {**facts, "date": on.isoformat()}.items())
    partial = None
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fd, partial = tempfile.mkstemp(prefix=".permissions-checked-", dir=os.path.dirname(path))
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(partial, path)
    except OSError as e:
        if partial is not None:
            with contextlib.suppress(OSError):
                os.remove(partial)
        shown = os.path.join(".tdd", os.path.basename(path))
        sys.stderr.write("preflight.sh: %s not written (%s); the permission rows run again next time\n"
                         % (shown, e.strerror or type(e).__name__))


def permission_rows_passed(out):
    """Whether ready-check.sh's <out> prints every permission row, none of them `fail`: a failing row ends in its
    fix (`fail  <name>: <fix>`), so only a row that holds ends in its name."""
    lines = out.splitlines()
    return all(any(line.endswith("  " + name) for line in lines)
               for name in ready_check.permission_row_names())


def check_readiness(user_answer=""):
    """Step 2's last check: ready-check.sh --no-suites, stopping the run on a failing refusing row. Its permission
    rows are skipped (--no-permissions) while the main working tree's .tdd/permissions-checked names the current gh
    login, origin URL and check version, and VERI_RECHECK_PERMISSIONS is not 1."""
    recheck = tunables.get("VERI_RECHECK_PERMISSIONS")
    if not tunables.parses("VERI_RECHECK_PERMISSIONS", recheck):
        sys.stdout.write("VERI_RECHECK_PERMISSIONS=%s: not 0 or 1\n" % recheck)
        return stopped(2, "VERI_RECHECK_PERMISSIONS", 2)
    main = main_working_tree()
    facts = permission_facts(user_answer) if main else None
    record = permissions_record(main) if facts else None
    on = today()
    checked_on = recorded_date(record, facts, on) if record and recheck == "0" else None
    if checked_on:
        sys.stdout.write("permission rows skipped: checked %s\n" % checked_on)
        code, out, _ = call(script("ready-check.sh"), "--no-suites", "--no-permissions")
    else:
        code, out, _ = call(script("ready-check.sh"), "--no-suites")
        if record and code in (0, 1) and permission_rows_passed(out):
            write_record(record, facts, on)
    refused = [line for line in out.splitlines()
               if any(line.startswith(f"fail  {name}: ") for name in refusing_rows())]
    if code == 1 and refused:
        return stopped(2, "ready-check.sh --no-suites", 1)
    if code not in (0, 1):
        return stopped(2, "ready-check.sh --no-suites", 2)
    return None
