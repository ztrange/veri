"""The gates verify.py asks before the rebase and red phases' prompts are written."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

import entry
import leaf_tree_guard
import tunables


def added_markers(onto):
    log = leaf_tree_guard.git("log", "-p", "-U0", "--no-color", "--no-ext-diff", "--format=commit %H", onto + "..HEAD")
    found, sha, path = [], None, None
    for line in log.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("commit "):
            sha = line[7:]
        elif line.startswith("+++ "):
            path = line[4:].removeprefix("b/")
        elif line.startswith(("+<<<<<<< ", "+>>>>>>> ")):
            found.append((sha, path))
    return found


def passes_in(gate, cwd):
    done = leaf_tree_guard.start(["sh", "-c", gate], cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
    return done.returncode == 0, done.stdout.decode("utf-8", "replace")


def fails_at_head(gate, output):
    scratch = tempfile.mkdtemp(prefix="veri-head-")
    try:
        leaf_tree_guard.git("worktree", "add", "--detach", scratch + "/tree", "HEAD~1")
        try:
            passed, before_output = passes_in(gate, scratch + "/tree")
            return not passed and before_output == output
        finally:
            leaf_tree_guard.git("worktree", "remove", "--force", scratch + "/tree")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def only_missing_module_errors(output):
    """Whether the gate's output names type errors and every one is a missing module or export (TS2307, TS2305):
    a valid red the verifier judges (VR7), not a gate failure."""
    codes = re.findall(r"error (TS\d+)", output)
    return bool(codes) and all(code in ("TS2307", "TS2305") for code in codes)


def red_gate_failure():
    for gate in (g.strip() for g in tunables.read("VERI_TEST_CMD").split("&&")[:-1]):
        passed, output = passes_in(gate, ".")
        if not passed:
            if fails_at_head(gate, output):
                return "verify: %s is red before the Red (a pre-existing red suite, not the Red's fault)" % gate
            if only_missing_module_errors(output):
                continue
            return "GATE: %s fails on the Red's tree: %s" % (gate, output.rstrip().rsplit("\n", 1)[-1].strip())
    return None


def rebase_gate(words, options):
    """2 when tracked files hold uncommitted changes or git status fails, 1 when the rebase committed conflict markers,
    else None."""
    if leaf_tree_guard.git("rev-parse", "--git-dir").returncode:
        return None
    status = leaf_tree_guard.git("status", "--porcelain", "--untracked-files=no")
    if status.returncode:
        entry.write(sys.stderr, "verify: git status failed (exit %d), so whether the tree holds uncommitted changes "
              "to tracked files is unknown" % status.returncode)
        return 2
    dirty = [line[3:] for line in os.fsdecode(status.stdout).splitlines() if line.strip()]
    if dirty:
        entry.write(sys.stderr, "verify: the tree has uncommitted changes to tracked files, "
              "so HEAD is not what the verifier would judge: " + ", ".join(dirty))
        return 2
    marked = added_markers(words[2])
    if marked:
        entry.write(sys.stdout, "rebase committed conflict markers: "
               + ", ".join("%s %s" % pair for pair in marked))
        return 1
    return None


def red_gate(words, options):
    """2 for a refusal of verify's own, 1 for a gate that fails on the Red's tree, else None."""
    failure = red_gate_failure()
    if failure and failure.startswith("verify: "):
        entry.write(sys.stderr, failure)
        return 2
    if failure:
        entry.write(sys.stdout, failure)
        return 1
    return None
