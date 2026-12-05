"""mutation-probe.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

import event
import green_record
import tunables
from affected_suites import TREE_AUDITS
from event_log import run_keeping_journal

USAGE = "usage: mutation-probe.sh <file> <old> <new> -- <command…>"
BEFORE_USAGE = "usage: mutation-probe.sh --before <sha> --keep <test-path> -- <command…>"


def run_in_own_group(command, timeout, **kwargs):
    with subprocess.Popen(command, start_new_session=True, **kwargs) as process:
        try:
            out, err = process.communicate(timeout=timeout)
        except BaseException:
            os.killpg(process.pid, signal.SIGKILL)
            raise
    return subprocess.CompletedProcess(command, process.returncode, out, err)


def run_with(contents, command, **kwargs):
    def set_content(path, content):
        if content is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(content)

    saved = {path: path.read_bytes() if path.exists() else None for path in contents}
    try:
        for path, content in contents.items():
            set_content(path, content)
        return run_keeping_journal(lambda: run_in_own_group(command, **kwargs))
    finally:
        for path, content in saved.items():
            set_content(path, content)


def control_run_fails(contents, command, timeout):
    if run_with(contents, command, timeout=timeout).returncode:
        sys.stderr.write("mutation-probe.sh: command fails on the unmutated file\n")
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
    return prefix + " ".join(kept)


def run_both_bounded(control_fails, mutated_run):
    """The mutated run's result, or None, an exit 2, when the control run failed or either run outlived the bound."""
    knob = "VERI_MUTATION_PROBE_TIMEOUT"
    raw = tunables.get(knob)
    if not tunables.parses(knob, raw):
        sys.stderr.write(f"mutation-probe.sh: {knob} must be a whole number >= 1, not {raw}\n")
        return None
    bound = int(raw)
    run = "control"
    try:
        if control_fails(bound):
            return None
        run = "mutated"
        return mutated_run(bound)
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"mutation-probe.sh: the {run} run outlived {knob}, {bound} seconds\n")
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
    if len(argv) < 6 or argv[2] != "--keep" or argv[4] != "--":
        sys.stderr.write(BEFORE_USAGE + "\n")
        return 2
    sha, keep, command = argv[1], argv[3], argv[5:]
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        sys.stderr.write(f"mutation-probe.sh: {sha} is not 7-40 lowercase hex\n")
        return 2
    if subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"], capture_output=True).returncode:
        sys.stderr.write(f"mutation-probe.sh: {sha} does not resolve to a commit\n")
        return 2
    restored = contents_at(sha, keep)
    if not restored:
        sys.stderr.write(f"mutation-probe.sh: no file differs from {sha}\n")
        return 2
    ran = run_both_bounded(
        lambda bound: control_run_fails({}, command, timeout=bound),
        lambda bound: run_with(restored, command, timeout=bound),
    )
    if ran is None:
        return 2
    if ran.returncode == 0:
        return 1
    return 0


def run_control_then_mutated(path, saved, mutated, command):
    pipe = subprocess.PIPE
    audit_free = [without_tree_audits(a) for a in command]
    return run_both_bounded(
        lambda bound: not control_held_green(command) and control_run_fails({path: saved}, command, timeout=bound),
        lambda bound: run_with({path: mutated}, audit_free, stdout=pipe, stderr=pipe, text=True, timeout=bound),
    )


def judge_mutated(ran):
    sys.stdout.write(ran.stdout)
    sys.stderr.write(ran.stderr)
    if ran.returncode == 0:
        sys.stderr.write("mutation-probe.sh: suite stayed green under the mutation\n")
        return 1
    if ran.returncode == 4:
        sys.stderr.write("mutation-probe.sh: the mutated run exited 4, pytest's usage error\n")
        return 2
    load_failure = re.search(
        r"SyntaxError|ImportError|ModuleNotFoundError|errors? during collection", ran.stdout + ran.stderr
    )
    if load_failure:
        sys.stderr.write(f"mutation-probe.sh: the mutated file failed to load: {load_failure[0]}\n")
        return 2
    return 0


def main(argv):
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(128 + signum))
    if argv and argv[0] == "--before":
        return before_state(argv)
    if len(argv) < 5 or argv[3] != "--":
        sys.stderr.write(USAGE + "\n")
        return 2
    domain = tunables.get("VERI_MUTATION_ADDRESS_DOMAIN")
    if domain:
        for address in re.findall(r"[^\s@]+@[^\s@]+", argv[1] + " " + argv[2]):
            if address.rsplit("@", 1)[1] != domain:
                sys.stderr.write(f"mutation-probe.sh: {address} is outside the allowed address domain {domain}\n")
                return 2
    path = Path(argv[0])
    saved = path.read_bytes()
    occurrences = saved.count(argv[1].encode())
    if occurrences > 1:
        sys.stderr.write(f"mutation-probe.sh: {argv[1]} has {occurrences} occurrences, not one\n")
        return 2
    mutated = saved.replace(argv[1].encode(), argv[2].encode())
    if mutated == saved:
        sys.stderr.write("mutation-probe.sh: file not mutated\n")
        return 2
    ran = run_control_then_mutated(path, saved, mutated, argv[4:])
    if ran is None:
        return 2
    return judge_mutated(ran)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
