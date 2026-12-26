"""go-red-step.sh's computation, run in-process: a ⟦go-red⟧ step's one stage, a mutation probe on the case the step
names, then the receipt the tick reads, then step-tick.sh (#4443, #4741)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import fnmatch
import os
import re
import sys

import fused
import fused_step
import ledger
import run_dir
from ledger import handed_out

NAME = "go-red-step"
USAGE = "usage: go-red-step.sh <n>"
LEDGER = run_dir.ledger("", "%s")
# The untracked receipt a probe exit 0 leaves:
# line 1 the step's probe clause as the ledger writes it, line 2 HEAD's sha.
RECEIPT = ".tdd/go-red-probed"

# The $S/ scripts this call makes, in the order each is first made.
CALLS = ("detect-test-command.sh", "mutation-probe.sh", "step-tick.sh")


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER)
    if given is None:
        return 2
    _, wt = given
    step = fused_step.first_step(wt, n, handed_out)
    if step is None or not ledger.is_go_red(step):
        sys.stderr.write("go-red-step.sh: no open %s step in %s\n" % (ledger.GO_RED_MARK, LEDGER % n))
        return 2
    probe = ledger.go_red_probe(step)
    if probe is None:
        sys.stderr.write("go-red-step.sh: the open %s step names no probe `<file>` `<old>` → `<new>` on `<case>`\n"
                         % ledger.GO_RED_MARK)
        return 2
    path, old, new, case = probe
    before = read_bytes(wt, path)
    if before is not None and old.encode() not in before:
        raise fused.Stop("probe", "%s no longer holds `%s`" % (path, old), 1)
    code = fused.call(fused.script("mutation-probe.sh"), path, old, new, "--",
                      *command(wt, committed_case(wt, case)), cwd=wt,
                      out=".tdd/go-red-probe.out")[0]
    if code == 1:
        raise fused.Stop("probe", "%s stayed green with %s→%s in %s" % (case, old, new, path), 1)
    if code != 0:
        raise fused.Stop("probe", "mutation-probe.sh exit %d" % code, 2)
    if read_bytes(wt, path) != before:
        raise fused.Stop("restore", "%s differs from its bytes before the probe" % path, 2)
    code, head, _ = fused.call("git", "rev-parse", "HEAD", cwd=wt)
    if code != 0:
        raise fused.Stop("receipt", "git rev-parse HEAD exit %d" % code, 2)
    with open(os.path.join(wt, RECEIPT), "w") as f:
        f.write("%s\n%s\n" % (ledger.GO_RED_PROBE_RE.search(step).group(0), head.strip()))
    # Exit 1 is the case staying green, the one real answer this stage gives; a tick that fails is no answer (2).
    code = fused.call(fused.script("step-tick.sh"), n, cwd=wt)[0]
    if code != 0:
        raise fused.Stop("tick", "step-tick.sh %s exit %d" % (n, code), 2)
    return 0


def read_bytes(wt, path):
    """<path>'s bytes under the worktree; None when it cannot be read."""
    try:
        with open(os.path.join(wt, path), "rb") as f:
            return f.read()
    except OSError:
        return None


def committed_case(wt, case):
    """<case>, or the `test_<digits>_x` case its file defines for `test_x` (the red leaf's issue-number prefix)."""
    file, _, name = case.partition("::")
    body = read_bytes(wt, file)
    if body is None:
        return case
    text = body.decode("utf-8", "replace")
    if re.search(r"^def %s\b" % re.escape(name), text, re.M):
        return case
    found = re.findall(r"^def (test_\d+_%s)\b" % re.escape(name[5:]), text, re.M)
    return "%s::%s" % (file, found[0]) if len(found) == 1 else case


def defining_file(wt, case):
    """The repo-relative path of the one test file under the worktree, outside `.git` and `.tdd`, defining <case>
    (a file git ignores is no candidate, an untracked file git does not ignore is one): a Go test file (`*_test.go`)
    holding `func <case>` as a whole name, a node test file (`*.test.mjs`) holding `test(` with <case> as its whole
    quoted first argument, or a Python test file (`test_*.py`) holding `def <case>` as a whole name. A <case> no such
    file defines passes unchanged when it is a `<file>::<name>` id, or neither a bare name nor a title holding
    whitespace; otherwise, or when several files define it, it stops at probe (exit 2).
    A file that cannot be read is skipped."""
    if os.path.exists(os.path.join(wt, case)):
        return case
    patterns = {"*_test.go": re.compile(r"\bfunc\s+" + re.escape(case) + r"(?!\w)"),
                "*.test.mjs": re.compile(r"\btest\(\s*([\"'`])" + re.escape(case) + r"\1"),
                "test_*.py": re.compile(r"\bdef\s+" + re.escape(case) + r"(?!\w)")}
    found = scan(wt, patterns)
    if not found and case.startswith("test_"):
        prefixed = re.compile(r"\bdef\s+(test_\d+_%s)(?!\w)" % re.escape(case[5:]))
        found = scan(wt, {"test_*.py": prefixed})
        if len(found) == 1:
            names = prefixed.findall(read_bytes(wt, found[0]).decode("utf-8", "replace"))
            if len(names) > 1:
                sys.stderr.write("go-red-step.sh: the case %s is defined more than once in %s: %s\n"
                                 % (case, found[0], ", ".join(names)))
                raise fused.Stop("probe", "%d cases define %s" % (len(names), case), 2)
            return "%s::%s" % (found[0], names[0])
    if len(found) == 1:
        return found[0]
    if found:
        sys.stderr.write("go-red-step.sh: the case %s is defined by more than one test file: %s\n"
                         % (case, ", ".join(found)))
        raise fused.Stop("probe", "%d test files define %s" % (len(found), case), 2)
    if "::" in case or not (re.fullmatch(r"\w+", case) or re.search(r"\s", case)):
        return case
    sys.stderr.write("go-red-step.sh: no test file under the worktree defines the case %s\n" % case)
    raise fused.Stop("probe", "no test file defines %s" % case, 2)


def scan(wt, patterns):
    """The repo-relative paths of the files under the worktree, outside `.git` and `.tdd` and not ignored by git,
    whose name matches a glob of <patterns> and whose text matches that glob's pattern."""
    found = []
    for root, dirs, files in os.walk(wt):
        dirs[:] = [d for d in dirs if d not in (".git", ".tdd")]
        for name in files:
            pattern = next((p for glob, p in patterns.items() if fnmatch.fnmatchcase(name, glob)), None)
            if pattern is None:
                continue
            full = os.path.join(root, name)
            text = read_text(full)
            if text is None:
                continue
            if pattern.search(text) and not fused.call("git", "check-ignore", full, cwd=wt)[1]:
                found.append(os.path.relpath(full, wt))
    return found


def read_text(path):
    """<path>'s text, undecodable bytes replaced; None when it cannot be read."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def command(wt, case):
    """The probe's command: the `veri: one test file:` command on <case>. Its absence (detect-test-command.sh exit 3)
    stops with exit 2, as does any other exit but 0: the all-tier command would probe every case, not the named one."""
    code, alone, _ = fused.call(fused.script("detect-test-command.sh"), "--tier", "one test file", cwd=wt)
    if code == 0:
        return ("sh", "-c", alone.strip(), "sh", defining_file(wt, case))
    if code == 3:
        sys.stderr.write("go-red-step.sh: no `veri: one test file:` line, so the case %s cannot be probed alone\n"
                         % case)
    raise fused.Stop("probe", "detect-test-command.sh --tier one test file exit %d" % code, 2)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
