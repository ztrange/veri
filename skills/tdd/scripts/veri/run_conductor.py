"""run-conductor.sh's launch of one conductor, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
# hazard: runs on the python3 it may refuse, so nothing here may need more than Python 3.9.
import collections
import contextlib
import glob
import io
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading

import entry
import leg_tmpdir
import paths
import pid_file as pids
import pinned_scripts
import requirements
import run_dir
import run_pins
import run_records

# Only the entry-point run switches bytecode off; an importer keeps its own setting.
sys.dont_write_bytecode = sys.dont_write_bytecode or __name__ == "__main__"

import event
import github
import github_outage
import harvest_usage
import launch_floor
import leaf_timeout
import run_end as run_end
import tunables
from context_limits import context_limits
from git import symref_default
from issue_thread import closed, run_worktree, verdict_posted
from issue_thread import last_resume as last_resume
from issue_thread import posted_at as posted_at
from leaf_log import result_records, result_text
from session_env import strip_session_env

USAGE = "usage: run-conductor.sh <issue>"
HELD_REF_LOCK = ("cannot lock ref", "reference already exists")


class Claim:
    """conductor.pid taken for this process on entry, with the directories made to hold it; on exit the file, then
    those directories deepest first, are removed only while the file still holds this claim's own bytes."""

    def __init__(self, path):
        self.path, self.made, self.held = path, [], None

    def __enter__(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        while not os.path.isdir(directory):
            self.made.insert(0, directory)
            directory = os.path.dirname(directory)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.held = pids.record(self.path, os.getpid()).encode()
        return self

    def keep_directories(self):
        """The launch is under way: the run's directories outlive the claim, so its exit removes none of them."""
        self.made = []

    def hand_off(self):
        """The launched conductor recorded its own pid: the file is no longer this claim's to remove."""
        self.held = None

    def __exit__(self, *_):
        try:
            with open(self.path, "rb") as handle:
                mine = self.held is not None and handle.read() == self.held
        except FileNotFoundError:
            mine = False
        if mine:
            os.remove(self.path)
            for directory in reversed(self.made):
                with contextlib.suppress(OSError):
                    os.rmdir(directory)


def main(argv):
    tunables.pop("VERI_EVENT_STRICT")  # a run never checks its events (PRD 014 JR3): telemetry never bails it
    for name in ("REVISE_BUDGET", "VERI_REBASED_TIP_SUITE", "VERI_BRANCH_SUITE", "VERI_BASELINE_FULL_TIER",
                 "VERI_FULL_TIER_MAX_AGE_DAYS", "VERI_CI_FLAKE_RERUNS",
                 "VERI_TEST_QUALITY_FIXES", "VERI_BRANCH_REPAIRS"):
        _, bad = tunables.resolve(name)
        if bad:
            sys.stderr.write("run-conductor: %s must be %s, got '%s'\n" % (name, bad[1], bad[0]))
            return 2
    if launch_floor.bash_refusal("run-conductor") or launch_floor.python_refusal("run-conductor"):
        return 2
    if not argv or entry.whole_number(argv[0]) is None:
        sys.stderr.write(USAGE + "\n")
        return 2
    live = pids.recorded_started(run_worktree(argv[0]))
    if live:
        sys.stderr.write("run-conductor: a conductor for issue %s is already live (pid %s)\n" % (argv[0], live))
        return 2
    with Claim(pid_file_path(argv[0])) as claim:
        return preflight_and_launch(argv, claim)


def pid_file_path(issue):
    return run_dir.run_file(run_worktree(issue), "conductor.pid")


def preflight_and_launch(argv, claim=None):
    if disk_refusal():
        return 2
    issue = argv[0]
    here = paths.scripts_of(__file__)
    base = os.path.dirname(here)
    judged = launch_mode(issue)
    if judged is None:
        return 2
    mode, carried = judged
    git_down = github_outage.git_operations_down(event.toplevel() or ".")
    if mode != "resume" and not git_down:
        update_veri(here)
    head_rev, status = fetch_stage(base, git_down)
    if status is not None:
        return status
    if carried:
        mode = adopt_carried_pin(issue, base, head_rev, carried)
        if mode == "first" and not git_down:
            # A rejected carried pin leaves a fresh launch, which updates veri's clone first; that runs here instead.
            update_veri(here)
    snap = skill_snapshot(base, head_rev, record_path(issue), mode)
    if snap.kind == "unpinned":
        sys.stderr.write("run-conductor: no skill commit resolvable from '%s' — running unpinned\n" % base)
        return launch(base, issue, None, claim=claim, VERI_SKILL_UNPINNED="1")
    status = pin_stage(issue, snap)
    if status is not None:
        return status
    return snapshot_run_stage(issue, claim,
                              {"VERI_SKILL_COMMIT": snap.commit, "VERI_SKILL_CLONE": base, "VERI_SKILL_REF": head_rev})


def disk_refusal():
    """True, with its stderr line, when VERI_MIN_FREE_GB is bad or a directory the run writes to is below it."""
    raw_minimum = tunables.get("VERI_MIN_FREE_GB")
    minimum = entry.whole_number(raw_minimum, 0)
    if minimum is None:
        sys.stderr.write("run-conductor: VERI_MIN_FREE_GB must be a whole number >= 0, got '%s'\n" % raw_minimum)
        return True
    for directory in (tempfile.gettempdir(), pinned_tmpdir(), os.getcwd()):
        free = free_gb(directory)
        if free < minimum:
            sys.stderr.write("run-conductor: '%s' has %d GB free, below VERI_MIN_FREE_GB=%d\n"
                             % (directory, free, minimum))
            return True
    return False


def launch_mode(issue):
    """(mode, carried): the launch's pin_mode, "resume" with the carried commit when a run without a record has one on
    origin; None when a launch that would pin anew names a verifier that cannot be skipped."""
    record = record_path(issue)
    mode = pin_mode(record, released_path(issue))
    if mode != "resume" and skip_verify_refusal():
        return None
    carried = None
    if mode == "first" and not os.path.lexists(record):
        carried = carried_pin(issue)
    return ("resume" if carried else mode), carried


def skip_verify_refusal():
    """True, with its stderr line, when VERI_SKIP_VERIFY names a verifier that cannot be skipped."""
    for word in tunables.get("VERI_SKIP_VERIFY").split(","):
        if word and word not in ("refactor", "pin", "green", "red", "diff", "branch"):
            sys.stderr.write("run-conductor: VERI_SKIP_VERIFY names '%s', which cannot be skipped"
                             " (only refactor, pin, green, red, diff and branch can)\n" % word)
            return True
    return False


def fetch_stage(base, git_down):
    """(head_rev, None) naming the revision of <base> a fresh pin takes, origin fetched first when it has one and git
    can reach it; (None, status) when the launch ends here."""
    if git_down or git(base, "remote", "get-url", "origin",
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        return "HEAD", None
    status = fetch_origin(base)
    if status is not None:
        return None, status
    head_rev = "refs/remotes/origin/HEAD"
    if verifies(base, head_rev):
        return head_rev, None
    answer = git(base, "ls-remote", "--symref", "origin", "HEAD",
                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if answer.returncode != 0:
        return None, 2
    default = symref_default(answer.stdout)
    if not default:
        return None, refuse_unpinned(base, "origin names no default branch")
    head_rev = "refs/remotes/origin/" + default
    if not verifies(base, head_rev):
        return None, refuse_unpinned(base, "origin's default branch '%s' has no %s" % (default, head_rev))
    return head_rev, None


def fetch_origin(base):
    """None once origin is fetched into <base>, a held ref lock retried; else the launch's exit status."""
    fetches = 0
    while True:
        fetch = git(base, "fetch", "-q", "origin",
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        fetches += 1
        if fetch.returncode == 0:
            return None
        sys.stderr.write(fetch.stderr.rstrip("\n") + "\n")
        held = any(wording in fetch.stderr for wording in HELD_REF_LOCK)
        if held and fetches < int(tunables.get("VERI_FETCH_RETRIES")):
            if subprocess.run(["sleep", tunables.get("VERI_FETCH_RETRY_SLEEP", unless_empty=True)]).returncode != 0:
                return 1
            continue
        if held:
            sys.stderr.write("run-conductor: another process holds the ref lock\n")
        sys.stderr.write("run-conductor: fetch of origin failed in '%s'"
                         " — refusing to run a skill that may be stale\n" % base)
        return 2


def pin_stage(issue, snap):
    """Perform the effects skill_snapshot's table gives a pinned <snap>; None to go on, else the exit status."""
    run_state = os.path.join(event.toplevel(), ".tdd")
    os.makedirs(run_state, exist_ok=True)
    seed_path = os.path.join(run_state, ".gitignore")
    if not os.path.exists(seed_path):
        with open(seed_path, "w") as seed:
            seed.write(run_pins.gitignore_seed())
    if snap.kind == "refused":
        sys.stderr.write(snap.message)
        return snap.code
    if snap.kind == "kept":
        return None
    with open(record_path(issue), "w") as out:
        out.write(snap.commit + "\n")
    released = released_path(issue)
    if os.path.exists(released):
        os.remove(released)
    run_pins.write_skip_verify(event.toplevel(), issue, tunables.get("VERI_SKIP_VERIFY"))
    run_pins.write_baseline_full_tier(event.toplevel(), issue, tunables.get("VERI_BASELINE_FULL_TIER"))
    if snap.kind == "repin":
        worktree = run_worktree(issue)
        os.makedirs(worktree, exist_ok=True)
        if event.mark(worktree, event.context(tunables.with_values(VERI_ISSUE=issue)),
                      "skill-repin", ["commit=" + snap.commit]) != 0:
            return 2
    return None


def snapshot_run_stage(issue, claim, pinned):
    """Launch, <pinned> exported, from a read-only snapshot of its commit, removed afterwards; 2 when the snapshot
    changed during the run."""
    base, commit = pinned["VERI_SKILL_CLONE"], pinned["VERI_SKILL_COMMIT"]
    snapshot = pinned_scripts.make_snapshot()
    try:
        status = extract(base, commit, snapshot)
        if status != 0:
            return status if status <= 3 else 2
        pinned_scripts.write_snapshot_marker(snapshot, run_worktree(issue))
        pinned_scripts.make_read_only(snapshot)
        extracted = pinned_scripts.snapshot_digest(snapshot)
        run_pins.write_snapshot_digest(event.toplevel(), issue, pinned_scripts.digest_text(extracted))
        keep_pinned_scripts(snapshot, issue)
        code = launch(snapshot, issue, commit, claim=claim, **pinned)
        changed = snapshot_change(snapshot, issue, extracted)
        if changed is None:
            return code
        sys.stderr.write("run-conductor: the skill snapshot changed during the run\n")
        worktree = run_worktree(issue)
        os.makedirs(worktree, exist_ok=True)
        event.mark(worktree, event.context(tunables.with_values(VERI_ISSUE=issue)),
                   "snapshot-changed", ["path=" + changed])
        return 2
    finally:
        try:
            keep_pinned_scripts(snapshot, issue)
        finally:
            pinned_scripts.remove_tree(snapshot)


Snapshot = collections.namedtuple("Snapshot", "kind commit why message code")


def update_veri(here):
    """Fast-forward veri's own clone (update-veri.sh) before a fresh pin; a script that cannot start is skipped."""
    try:
        subprocess.run([os.path.join(here, "update-veri.sh")])
    except OSError:
        pass


def restore_carried_timeout(issue):
    """Write the run's timeout pin (in its worktree, where leaf_timeout.settled reads it) from the one origin's
    refs/veri/runs/<issue> carries, when the run has none of its own; a carried value settled() would refuse is named in
    one stderr line and ignored, so the run settles its timeout as a fresh one does."""
    pin = leaf_timeout.pin_path(run_worktree(issue), issue)
    if os.path.lexists(pin):
        return
    carried = carried_record(issue, "issue-%s-timeout" % issue)
    if carried is None:
        return
    if not leaf_timeout.valid_pin(carried):
        sys.stderr.write("run-conductor: the carried issue-%s-timeout holds '%s', not a whole number of seconds >= 1"
                         " — ignored\n" % (issue, " ".join(carried.split())))
        return
    os.makedirs(os.path.dirname(pin), exist_ok=True)
    with open(pin, "w") as out:
        out.write(carried.rstrip("\n") + "\n")


def carried_pin(issue):
    """The skill commit origin's refs/veri/runs/<issue> carries, when it carries a commit name; None otherwise."""
    carried = (carried_record(issue, "issue-%s-skill-commit" % issue) or "").strip()
    return carried if re.fullmatch(r"[0-9a-f]{7,40}", carried) else None


def carried_record(issue, name):
    """run_records.read from the main tree, the local ref read unfetched while git cannot reach origin."""
    root = event.toplevel() or "."
    return run_records.read(issue, name, root, fetch=not github_outage.git_operations_down(root))


def adopt_carried_pin(issue, base, head_rev, carried):
    """The launch's mode once the <carried> pin is judged: "resume", <issue>'s record and carried timeout written, when
    it is an ancestor of <head_rev> (the skill clone's origin default) in <base>; else "first", with one stderr line
    naming it. refs/veri/* lies outside the default branch's protection, so a pin anyone pushed there is honoured only
    when reviewed code already holds it."""
    if git(base, "merge-base", "--is-ancestor", carried, head_rev,
           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        sys.stderr.write("run-conductor: the carried skill pin %s is not an ancestor of %s in '%s' — ignored,"
                         " pinning fresh\n" % (carried, head_rev, base))
        return "first"
    record = record_path(issue)
    os.makedirs(os.path.dirname(record), exist_ok=True)
    with open(record, "w") as out:
        out.write(carried + "\n")
    # The timeout travels with the pin it was settled under:
    # a rejected carry is a fresh launch in every respect.
    restore_carried_timeout(issue)
    return "resume"


def pin_mode(record, released):
    """Whether a launch resumes its pinned skill or takes the current one, from the run's files and env.

    | record readable | VERI_NEW_SKILL=1 | released marker | mode       |
    |-----------------|------------------|-----------------|------------|
    | no              | any              | any             | "first"    |
    | yes             | yes              | any             | "env"      |
    | yes             | no               | exists          | "released" |
    | yes             | no               | absent          | "resume"   |
    """
    if not os.access(record, os.R_OK):
        return "first"
    if tunables.get("VERI_NEW_SKILL") == "1":
        return "env"
    return "released" if os.path.exists(released) else "resume"


def skill_snapshot(base, head_rev, record, mode):
    """Which skill snapshot this run executes, decided from `mode` (see pin_mode) and git; no side effect.

    Answers Snapshot(kind, commit, why, message, code), after `git rev-parse head_rev` in `base`:

    | rev-parse | mode             | recorded commit        | kind       | commit        | why      | effects the     |
    |           |                  | in `base`              |            |               |          | caller performs |
    |-----------|------------------|------------------------|------------|---------------|----------|-----------------|
    | fails     | any              | not looked up          | "unpinned" | None          | ""       | message, launch |
    |           |                  |                        |            |               |          | unpinned        |
    | ok        | "resume"         | resolves (cat-file -e) | "kept"     | the recorded  | ""       | seed            |
    |           |                  |                        |            |               |          | .tdd/.gitignore |
    | ok        | "resume"         | does not resolve       | "refused"  | None          | ""       | seed; message   |
    |           |                  |                        |            |               |          | on stderr,      |
    |           |                  |                        |            |               |          | code 2          |
    | ok        | "first"          | not looked up          | "first"    | resolved head | "first"  | seed, write     |
    |           |                  |                        |            |               |          | pin, consume    |
    |           |                  |                        |            |               |          | marker, other   |
    |           |                  |                        |            |               |          | pins            |
    | ok        | "env"/"released" | not looked up          | "repin"    | resolved head | the mode | as "first",     |
    |           |                  |                        |            |               |          | then the        |
    |           |                  |                        |            |               |          | skill-repin     |
    |           |                  |                        |            |               |          | event           |

    An unreadable recorded file reads as "" (which does not resolve). `message` is the exact stderr text.
    """
    resolved = git(base, "rev-parse", head_rev,
                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if resolved.returncode != 0:
        return Snapshot("unpinned", None, "", "", 0)
    commit = resolved.stdout.strip()
    if mode != "resume":
        return Snapshot("first" if mode == "first" else "repin", commit, mode, "", 0)
    try:
        with open(record) as recorded_file:
            recorded = recorded_file.read().rstrip("\n")
    except OSError:
        recorded = ""
    if git(base, "cat-file", "-e", recorded + "^{commit}",
           stderr=subprocess.DEVNULL).returncode != 0:
        return Snapshot("refused", None, "",
                        "run-conductor: recorded skill commit '%s' is not in '%s' — refusing to re-pin; "
                        "set VERI_NEW_SKILL=1 to take the new skill\n" % (recorded, base), 2)
    return Snapshot("kept", recorded, "", "", 0)


def snapshot_change(snapshot, issue, extracted):
    """What changed since extraction, against the digest <extracted> held in memory since then (never re-read from
    disk, where a leaf can write): the first entry of <snapshot> that differs, relative to it, `.` when the snapshot
    cannot be read (fail closed); else the digest file's path when that file no longer holds <extracted> (a leaf
    tampered with what supervise.sh trusts); None when nothing changed."""
    try:
        changed = pinned_scripts.first_change(extracted, snapshot)
    except OSError:
        changed = snapshot
    if changed is not None:
        return os.path.relpath(changed, snapshot)
    try:
        recorded = run_pins.snapshot_digest(issue, event.toplevel())
    except (OSError, ValueError):
        recorded = None
    if recorded != pinned_scripts.digest_text(extracted):
        return os.path.abspath(run_dir.issue_file(event.toplevel(), issue, run_pins.SNAPSHOT_DIGEST))
    return None


def keep_pinned_scripts(snapshot, issue):
    kept = run_dir.run_file(run_worktree(issue), "pinned-scripts")
    if is_registered_worktree(issue) and os.path.isdir(os.path.join(snapshot, "scripts")):
        if os.path.lexists(kept):
            pinned_scripts.remove_tree(kept)
        pinned_scripts.copy_writable(os.path.join(snapshot, "scripts"), kept)
        with open(os.path.join(kept, ".gitignore"), "w") as ignore:
            ignore.write("*\n")
        with open(os.path.join(kept, ".snapshot-dir"), "w") as where:
            where.write(snapshot)


def pinned_tmpdir():
    return leg_tmpdir.PINNED_TMPDIR


def free_gb(path):
    return shutil.disk_usage(path).free // 2 ** 30


def prompt(base, issue, commit):
    skill_file = os.path.join(base, "SKILL.md")
    try:
        with open(skill_file, "rb") as skill:
            text = skill.read().rstrip(b"\n")
    except OSError:
        sys.stderr.write("run-conductor: cannot read '%s'\n" % skill_file)
        return None
    text += ("\n\nBase directory for this skill: %s\n" % base).encode()
    if commit is not None:
        text += ("\nPinned skill commit (name it in the plan comment): %s\n" % commit).encode()
    budget = tunables.read("REVISE_BUDGET")
    if budget:
        text += ("\nREVISE_BUDGET=%s\n" % budget).encode()
    return text + ("\nSolve issue #%s by the procedure above.\n" % issue).encode()


def conductor_model():
    return tunables.get("VERI_MODEL_CONDUCTOR", unless_empty=True)


def launch(base, issue, commit, claim=None, **exports):
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            body = github.gh_issue_view(issue, "body")
    except github.NoAnswer:
        sys.stderr.write("run-conductor.sh: issue body unavailable, Requirements row IDs unchecked\n")
    else:
        bad = requirements.malformed_row_id(body.split("\n"))
        if bad is not None:
            sys.stderr.write("run-conductor.sh: Requirement row ID is none of <prefix><digits>, <prefix><next>"
                             " or <prefix><digits><letters><reword>: %s\n" % bad)
            return 2
    text = prompt(base, issue, commit)
    if text is None:
        return 2
    run_state = os.path.join(event.toplevel(), ".tdd")
    os.makedirs(run_state, exist_ok=True)
    sweep_dead_runs(run_state)
    run_tmp = tempfile.mkdtemp(prefix="veri-run-%s-" % issue)
    try:
        with open(run_dir.issue_file(event.toplevel(), issue, "-tmpdir-skill-commit"), "w") as record:
            record.write("%s %d\n" % (run_tmp, os.getpid()))
        run_pins.write_conductor_model(event.toplevel(), issue, conductor_model())
        run_pins.write_launch_env(event.toplevel(), issue, tunables.environment())
        exports["VERI_STATE_LABEL_ISSUE"] = issue
        return conduct(text, issue, dict(os.environ, **exports, TMPDIR=run_tmp), claim)
    finally:
        shutil.rmtree(run_tmp, ignore_errors=True)


def sweep_dead_runs(run_state):
    for name in glob.glob(os.path.join(run_state, "issue-*-tmpdir-skill-commit")):
        try:
            with open(name) as record:
                directory, pid = record.read().split()
            pid = int(pid)
        except (OSError, ValueError):
            sys.stderr.write("run-conductor: cannot read '%s'; leaving its directory alone\n" % name)
            continue
        try:
            os.kill(pid, 0)
        except PermissionError:
            continue
        except ProcessLookupError:
            parent, leaf = os.path.split(os.path.realpath(directory))
            if parent == os.path.realpath(tempfile.gettempdir()) and leaf.startswith("veri-run-"):
                shutil.rmtree(directory, ignore_errors=True)


Collectors = collections.namedtuple("Collectors", "unread results records")


def conduct(text, issue, env, claim=None):
    strip_session_env(env)
    env.pop("VERI_NEW_SKILL", None)
    env.pop("FORCE_PROMPT_CACHING_5M", None)
    env.pop("VERI_EVENT_STRICT", None)
    env["SHELL"] = env["CLAUDE_CODE_SHELL"] = shutil.which("bash")
    binary = tunables.claude_bin()
    event.state_labels(b"start", env.get("VERI_STATE_LABEL_ISSUE"))
    collectors = Collectors([], [], [])
    result = None
    terminated = []
    previous = {sig: signal.signal(sig, handler) for sig, handler in (
        (signal.SIGPIPE, lambda *_: collectors.unread.append(True)),
        (signal.SIGTERM, lambda *_: terminated.append(True)),
        (signal.SIGINT, lambda *_: None),
        (signal.SIGHUP, lambda *_: None))}
    try:
        read_end, write_end = os.pipe()
        sys.stdout.flush()
        terminal = os.dup(1)
        reader = threading.Thread(target=relay, args=(os.fdopen(read_end, "rb"), terminal, collectors),
                                  daemon=True)
        reader.start()
        os.dup2(write_end, 1)
        recorded_read, recorded_write = os.pipe()
        try:
            pid_file = pid_file_path(issue)
            os.makedirs(os.path.dirname(pid_file), exist_ok=True)
            if claim is not None:
                claim.keep_directories()

            def record_pid():
                recorded = pids.record(pid_file, os.getpid())
                os.write(recorded_write, recorded.encode())
                event.mark(run_worktree(issue), event.context(tunables.with_values(VERI_ISSUE=issue)),
                           "conductor-start", ["pid=%d" % os.getpid(), "started=%s" % recorded.split("\n")[1]])
            code = subprocess.run([binary, "-p", "--output-format", "stream-json",
                                   "--verbose"] + context_limits() + [
                                   "--permission-mode", "bypassPermissions", "--model",
                                   conductor_model()],
                                  input=text, env=env, preexec_fn=record_pid).returncode
        finally:
            os.close(recorded_write)
            with os.fdopen(recorded_read, "rb") as recorded:
                ours = recorded.read()
            if ours and claim is not None:
                claim.hand_off()
            try:
                with open(pid_file, "rb") as handle:
                    if handle.read() == ours:
                        os.remove(pid_file)
            except FileNotFoundError:
                pass
            os.dup2(terminal, 1)
            os.close(write_end)
            reader.join()
            os.close(terminal)
        result = collectors.results[-1] if collectors.results else None
        record_conductor_usage(issue, collectors.records)
    except FileNotFoundError:
        sys.stderr.write("run-conductor: %s: command not found\n" % binary)
        code = 127
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    if terminated:
        return 128 + signal.SIGTERM
    if not past_preflight(issue):
        try:
            os.remove(record_path(issue))
        except FileNotFoundError:
            pass
    if code < 0:
        return 128 - code
    posted = verdict_posted(issue) if code == 0 and result is not None and not closed(issue) else True
    if posted is None:
        sys.stderr.write("run-conductor: no answer reading the comments of issue #%s; no needs-user bail written\n"
                         % issue)
        return 2
    if not posted:
        if event.mark(run_worktree(issue), event.context(tunables.with_values(VERI_ISSUE=issue)),
                      "bail", ["cause=needs-user"]) != 0:
            return 2
        event.state_labels(b"bail", issue)
        paragraphs = [p for p in result.split("\n\n") if p.strip()]
        quoted = "\n".join("> " + line for line in (paragraphs[-1] if paragraphs else "").strip().splitlines())
        try:
            github.gh_issue_comment(
                issue, github.published("needs-user: the conductor stopped without a verdict.\n\n" + quoted))
        except github.NoAnswer:
            sys.stderr.write("run-conductor: needs-user comment on issue #%s was refused by GitHub\n" % issue)
    return 141 if code == 0 and collectors.unread else code


def record_conductor_usage(issue, records):
    if records and "usage" in records[-1]:
        with contextlib.suppress(SystemExit):
            event.mark(run_worktree(issue), event.context({"VERI_ISSUE": issue, "VERI_ACTOR": "conductor"}),
                       "usage", harvest_usage.usage_pairs(records[-1]), rewrite_metrics=True)


def relay(stream, terminal, collectors):
    for raw in stream:
        try:
            os.write(terminal, raw)
        except OSError:
            collectors.unread.append(True)
        text = result_text(raw)
        if text is not None:
            collectors.results.append(text)
        collectors.records.extend(result_records([raw.decode(errors="replace")]))


def record_path(issue):
    return run_dir.issue_file(event.toplevel(), issue, "-skill-commit")


def released_path(issue):
    return run_dir.issue_file(event.toplevel(), issue, "-released")


def is_registered_worktree(issue):
    run_wt = run_worktree(issue)
    top = git(run_wt, "rev-parse", "--show-toplevel",
              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return top.returncode == 0 and top.stdout.rstrip("\n") == os.path.realpath(run_wt)


def past_preflight(issue):
    if is_registered_worktree(issue):
        return True
    branches = subprocess.run(["git", "for-each-ref", "--format=%(refname)", "refs/heads/tdd/%s-*" % issue],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    return bool(branches.stdout.rstrip("\n"))


def extract(base, commit, snapshot):
    read_end, write_end = os.pipe()
    try:
        archive = subprocess.Popen(git_argv(base, "archive", commit, "."), stdout=write_end)
        tar = subprocess.Popen(["tar", "-x", "-C", snapshot], stdin=read_end)
    finally:
        os.close(read_end)
        os.close(write_end)
    tar_code, archive_code = tar.wait(), archive.wait()
    return tar_code or archive_code


def verifies(base, ref):
    return git(base, "rev-parse", "-q", "--verify", ref, stdout=subprocess.DEVNULL).returncode == 0


def git(base, *args, **kwargs):
    return subprocess.run(git_argv(base, *args), **kwargs)


def git_argv(base, *args):
    return ["git", "-C", base] + list(args)


def refuse_unpinned(base, why):
    sys.stderr.write("run-conductor: refs/remotes/origin/HEAD is not set in '%s' and %s — refusing to run unpinned\n"
                     % (base, why))
    return 2


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
