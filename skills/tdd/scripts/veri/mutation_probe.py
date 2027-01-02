"""mutation-probe.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

import entry
import event
import green_record
import tunables
from affected_suites import TREE_AUDITS
from event_log import read_events, run_keeping_journal

USAGE = "usage: mutation-probe.sh <file> <old> <new> -- <command…>"
MESSAGE_PREFIX = "mutation-probe.sh: "
NO_ANSWER = 2


def refuse(message):
    return entry.refuse(message, prefix=MESSAGE_PREFIX)


def put(path, content):
    if content is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(content)


def run_in_own_group(command, timeout, **kwargs):
    held = []
    handler = signal.signal(signal.SIGTERM, lambda signum, frame: held.append(signum))
    with subprocess.Popen(command, start_new_session=True, **kwargs) as process:
        try:
            signal.signal(signal.SIGTERM, handler)
            if held:
                signal.raise_signal(signal.SIGTERM)
            out, err = process.communicate(timeout=timeout)
        except BaseException:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except SystemExit:
                os.killpg(process.pid, signal.SIGKILL)
                raise
            raise
    return subprocess.CompletedProcess(command, process.returncode, out, err)


def run_with(contents, command, **kwargs):
    saved = {path: path.read_bytes() if path.exists() else None for path in contents}
    try:
        for path, content in contents.items():
            put(path, content)
        return run_keeping_journal(lambda: run_in_own_group(command, **kwargs))
    finally:
        for path, content in saved.items():
            put(path, content)


def control_run_fails(contents, command, timeout):
    if run_with(contents, command, timeout=timeout).returncode:
        sys.stderr.write(f"{MESSAGE_PREFIX}command fails on the unmutated file\n")
        return True
    return False


def control_held_green(command):
    """True when timed-test-run.sh's green-run record holds `command` green on this worktree's unmutated tree and venv
    lock (#5039); any doubt (no worktree, no tree, no matching record) answers False, so the control run happens."""
    top = event.toplevel()
    if not top:
        return False
    return green_record.held_green(top, command, green_record.lock(top))


def without_tree_audits(argument):
    prefix = "TESTS="
    if not argument.startswith(prefix):
        return argument
    kept = [path for path in argument.removeprefix(prefix).split() if path not in TREE_AUDITS]
    return prefix + " ".join(kept) if kept else argument


def latest_green_seconds(tier):
    """Seconds of the journal's latest green, unreused <tier> test-run, or 0 when there is none; an unreadable
    line is skipped, so a damaged journal never fails the probe."""
    seconds = 0
    try:
        records = read_events(".tdd/events.jsonl", skip_unreadable=True)
    except OSError:
        return 0
    for record in records:
        if record.get("event") == "test-run" and record.get("tier") == tier:
            if record.get("status") == 0 and not record.get("reused"):
                seconds = record["seconds"]
    return seconds


def time_bound():
    """Seconds one run may take; a VERI_MUTATION_PROBE_TIMEOUT that is not one exits 2."""
    raw = tunables.get(tunables.MUTATION_PROBE_TIMEOUT_KNOB)
    if not tunables.parses(tunables.MUTATION_PROBE_TIMEOUT_KNOB, raw):
        sys.stderr.write(f"{MESSAGE_PREFIX}{tunables.MUTATION_PROBE_TIMEOUT_KNOB}"
                         f" must be a whole number >= 1, not {raw}\n")
        sys.exit(NO_ANSWER)
    bound = int(raw)
    if tunables.read(tunables.MUTATION_PROBE_TIMEOUT_KNOB, None) is None:
        bound = max(bound, 2 * latest_green_seconds("changed"))
    return bound


def run_both_bounded(control_fails, mutated_run):
    """The mutated run's result, or None, an exit 2, when the control run failed or either run outlived the bound."""
    bound = time_bound()
    run = "control"
    try:
        if control_fails(bound):
            return None
        run = "mutated"
        return mutated_run(bound)
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"{MESSAGE_PREFIX}the {run} run outlived {tunables.MUTATION_PROBE_TIMEOUT_KNOB},"
                         f" {bound} seconds\n")
        return None


def contents_at(sha, keep):
    names = subprocess.run(["git", "diff", "--no-renames", "--name-only", "-z", sha], capture_output=True).stdout
    untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "-z"], capture_output=True).stdout
    restored = {}
    for name in names.decode().split("\0") + untracked.decode().split("\0"):
        if name and name != keep and not name.startswith(".tdd/"):
            old = subprocess.run(["git", "show", f"{sha}:{name}"], capture_output=True)
            restored[Path(name)] = None if old.returncode else old.stdout
    return restored


def before_state(argv):
    before_usage = "usage: mutation-probe.sh --before <sha> --keep <test-path> -- <command…>"
    if len(argv) < 6 or argv[2] != "--keep" or argv[4] != "--":
        sys.stderr.write(before_usage + "\n")
        return NO_ANSWER
    sha, keep, command = argv[1], argv[3], argv[5:]
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        return refuse(f"{sha} is not 7-40 lowercase hex")
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"], capture_output=True).returncode:
        return refuse(f"{sha} does not resolve to a commit")
    restored = contents_at(sha, keep)
    if not restored:
        return refuse(f"no file differs from {sha}")
    ran = run_both_bounded(
        lambda bound: control_run_fails({}, command, timeout=bound),
        lambda bound: run_with(restored, command, timeout=bound),
    )
    if ran is None:
        return NO_ANSWER
    if ran.returncode == 0:
        return 1
    return 0


def run_control_then_mutated(path, saved, mutated, command):
    pipe = subprocess.PIPE
    audit_free = [without_tree_audits(a) for a in command]
    return run_both_bounded(
        lambda bound: not control_held_green(command) and control_run_fails({path: saved}, audit_free, timeout=bound),
        lambda bound: run_with({path: mutated}, audit_free, stdout=pipe, stderr=pipe, text=True, timeout=bound),
    )


def judge_mutated(ran):
    sys.stdout.write(ran.stdout)
    sys.stderr.write(ran.stderr)
    if ran.returncode == 0:
        sys.stderr.write(f"{MESSAGE_PREFIX}suite stayed green under the mutation\n")
        return 1
    failure = load_failure(ran)
    if failure:
        sys.stderr.write(f"{MESSAGE_PREFIX}{failure}\n")
        return NO_ANSWER
    return 0


def load_failure(ran):
    """Why a red run is no answer because its tests never loaded, or None."""
    if ran.returncode == 4:
        return "the mutated run exited 4, pytest's usage error"
    output = ran.stdout + ran.stderr
    if re.search(r"ERROR collecting|errors? during collection", output):
        named = re.search(r"SyntaxError|ImportError|ModuleNotFoundError|errors? during collection", output)
        return f"the mutated file failed to load: {named[0]}"
    return None


def main(argv):
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
    if argv and argv[0] == "--before":
        return before_state(argv)
    if len(argv) < 5 or argv[3] != "--":
        sys.stderr.write(USAGE + "\n")
        return NO_ANSWER
    domain = tunables.get("VERI_MUTATION_ADDRESS_DOMAIN")
    if domain:
        for address in re.findall(r"[^\s@]+@[^\s@]+", argv[1] + " " + argv[2]):
            if address.rsplit("@", 1)[1] != domain:
                return refuse(f"{address} is outside the allowed address domain {domain}")
    path = Path(argv[0])
    saved = path.read_bytes()
    occurrences = saved.count(argv[1].encode())
    if occurrences > 1:
        return refuse(f"{argv[1]} has {occurrences} occurrences, not one")
    mutated = saved.replace(argv[1].encode(), argv[2].encode())
    if mutated == saved:
        return refuse("file not mutated")
    ran = run_control_then_mutated(path, saved, mutated, argv[4:])
    if ran is None:
        return NO_ANSWER
    return judge_mutated(ran)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
