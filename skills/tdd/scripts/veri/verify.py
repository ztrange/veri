"""verify.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import glob
import json
import os
import re
import shlex
import subprocess
import sys

import build_verify_prompt
import case_deletions
import entry
import event
import event_table
import leaf_tree_guard
import parse_verdict
import preserve_attempt
import replaces_case_survivors
import run_dir
import tunables
from leaf_model import env_value, resolve
from leaf_role import leaf_role
from paths import SCRIPTS
from verify_flags import VALUE_FLAGS, takes_a_value, usage
from verify_gates import rebase_gate, red_gate
from verify_prompt_pins import HEX_SHA, pin_ids


def write_ban_command(python, module):
    """The write-ban hook's shell command: `python module`, any non-zero status of it turned into 2, the only status
    with which the CLI blocks a call, so a missing interpreter (127) or a crash at import (1) blocks too."""
    return shlex.join([python, module]) + " || exit 2"


WRITE_BAN = {"PreToolUse": [{"matcher": "Write|Edit|MultiEdit|NotebookEdit", "hooks": [
    {"type": "command",
     "command": write_ban_command(sys.executable, os.path.join(SCRIPTS, "veri", "verifier_write_ban.py"))}]}]}
LEAF_ARGS = ["--permission-mode", "bypassPermissions", "--settings", json.dumps({"hooks": WRITE_BAN})]
USAGE = usage("verify.sh", "[--step '<STEP>'] [--fast-cmd '<CMD>'] [--supersede-base <sha>|--frozen-edit <sha>]"
                            " [--step-green <sha>] --branch-base <sha>")


def is_echo_flag(value):
    return len(value) > 1 and value[0] == "-" and all(c in "neE" for c in value[1:])


def sibling(name):
    return os.path.join(SCRIPTS, name)


def mark(role, *words):
    return event.mark_at(event.RunPlace("", event.context(role)), words[0], words[1:])


def no_answer(role, leaf, said):
    refused = [line for line in said.splitlines() if line.startswith("supervise: refusing to launch")]
    if refused:
        entry.write(sys.stdout, "verifier leaf not launched — %s" % refused[0])
        return 2
    if "supervise[%s]: killed-stuck" % leaf in said:
        mark(role, "verdict", "verdict=malformed",
             "reason=verifier leaf killed-stuck", "cause=verify-timeout")
    entry.write(sys.stdout, "verifier leaf killed-stuck — no verdict rendered (see .tdd/%s.log)" % leaf)
    return 2


def preserve(issue, step, leaf, attempt, outcome):
    if preserve_attempt.preserve(".", issue, step, leaf, attempt, outcome):
        entry.write(sys.stderr, "verify: could not preserve the %s attempt (issue %s step %s %s attempt %s)"
               % (outcome, issue, step, leaf, attempt))


def is_unreadable(state, when, leaf, restore=lambda: ""):
    """Whether the guard could not read the tree or the global git config, the reason then on stderr."""
    if isinstance(state, leaf_tree_guard.Unreadable):
        entry.write(sys.stderr, "verify: could not read the tree %s the %s leaf; its verdict is not accepted%s"
               % (when, leaf, restore()))
        return True
    if isinstance(state, leaf_tree_guard.ConfigUnreadable):
        entry.write(sys.stderr, "verify: cannot read the global git config %s: %s" % (state.path, state.strerror))
        return True
    return False


def save_diff(leaf, tree_before, tree_after):
    diff = leaf_tree_guard.git("diff", "--binary", "--no-ext-diff", "--no-textconv", "--no-color",
               "--src-prefix=a/", "--dst-prefix=b/", "-U3", tree_before, tree_after)
    path = run_dir.run_file("", "%s.diff" % leaf)
    if diff.returncode == 0 and not diff.stdout:
        return None
    try:
        if diff.returncode != 0:
            raise OSError
        with open(path, "wb") as saved:
            saved.write(diff.stdout)
    except OSError:
        try:
            os.remove(path)
        except OSError:
            pass
        entry.write(sys.stdout, "diff could not be saved to %s" % path)
        return None
    return path


def refuse_modified(what, leaf, paths, diff=None):
    entry.write(sys.stdout, "verifier leaf modified %s — verdict not accepted"
           " (see .tdd/%s.log); changed:" % (what, leaf))
    if diff:
        entry.write(sys.stdout, "diff saved to %s" % diff)
    entry.write(sys.stdout, "\n".join(paths))
    return 2


def leaf_args(words):
    if not words:
        return LEAF_ARGS
    return [path for word in words.split()
            for path in (sorted(glob.glob(word)) or [word])]


# A phase's gate runs before its prompt is written; adding one is one entry.
PHASE_GATES = {"diff": lambda words, options: case_deletions.diff_gate(words, options, USAGE),
               "rebase": rebase_gate, "red": red_gate}


def leaf_flags(leaf, leaf_words):
    """The verifier leaf's CLI flags, or None once the reason they are refused is on stderr."""
    effort = tunables.get("VERI_EFFORT_VERIFIER")
    flags = leaf_args(leaf_words)
    if effort and not tunables.parses("VERI_EFFORT_VERIFIER", effort):
        entry.write(sys.stderr, "verify: VERI_EFFORT_VERIFIER is %r, not one of low, medium, high, xhigh or max"
               " — the CLI would ignore it and run at its default effort" % effort)
        return None
    if effort and any(flag == "--effort" or flag.startswith("--effort=") for flag in flags):
        entry.write(sys.stderr, "verify: VERIFY_LEAF_ARGS carries its own --effort and VERI_EFFORT_VERIFIER is '%s'"
               " — which one the leaf would run at is flag order; unset one of them" % effort)
        return None
    flags = flags + (["--effort", effort] if effort else [])
    if leaf_words:
        model = resolve(leaf)
        if (model and not is_echo_flag(model) and "--model" in flags
                and (env_value("VERI_MODEL_VERIFIER") or env_value("VERI_MODEL"))):
            entry.write(sys.stderr, "verify: VERIFY_LEAF_ARGS carries its own --model and a role model"
                   " variable resolved '%s' — which one the leaf would run on is flag order;"
                   " unset one of them" % model)
            return None
    return flags


def undo_change(leaf, guard, found):
    """(exit code, None) when what the leaf changed cannot be undone, else (None, the saved diff's path or None) with
    the tree restored."""
    if is_unreadable(found, "after", leaf, lambda: "\n%s" % guard.restore_unreadable()):
        return 2, None
    if isinstance(found, leaf_tree_guard.ConfigChanged):
        return refuse_modified("the operator's global git config", leaf, [found.path]), None
    diff = save_diff(leaf, found.before, found.after)
    return (None, diff) if guard.restore(found) else (2, None)


def contradicts_its_lines(leaf, code, reason):
    return leaf == "verify-branch" and (
        code == 0 and any(map(parse_verdict.BRANCH_RES[1].match, reason.split("\n")))
        or code == 1 and parse_verdict.only_non_findings(reason))


def read_reply(leaf, out):
    """One reply as (code, reason, no_verdict), its parse complaint on stderr."""
    read = parse_verdict.branch_verdict if leaf == "verify-branch" else parse_verdict.verdict
    code, reason, err = parse(without_checks(out) if leaf == "verify-green" else out, read)
    if err:
        entry.write(sys.stderr, err.removesuffix("\n"))
    contradicted = contradicts_its_lines(leaf, code, reason)
    if contradicted:
        code = 2
    return code, reason, contradicted or (code == 2 and "no VERDICT: line found" in err)


def judged_reply(leaf, command, guard, retries):
    """Launches the leaf until its reply stands: an exit code when none does, else
    (role, stdout, code, reason, no_verdict, probe_timed_out)."""
    role = {**os.environ, **leaf_role(leaf)}
    relaunches = 0
    while True:
        launched = leaf_tree_guard.start(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        said = (launched.stderr or b"").decode("utf-8", "replace")
        if said:
            entry.write(sys.stderr, said.removesuffix("\n"))
        if launched.returncode == 2:
            return no_answer(role, leaf, said)
        found = guard.changes()
        if found is not None:
            refused, diff = undo_change(leaf, guard, found)
            if refused is None and relaunches >= retries:
                refused = refuse_modified("the repository", leaf, found.paths, diff)
            if refused is not None:
                return refused
            relaunches += 1
            mark(role, "relaunch", "cause=tree-change")
            continue
        code, reason, no_verdict = read_reply(leaf, launched.stdout)
        probe_timed_out = no_verdict and f"outlived {tunables.MUTATION_PROBE_TIMEOUT_KNOB}".encode() in launched.stdout
        if not no_verdict or probe_timed_out or relaunches >= retries:
            return role, launched.stdout, code, reason, no_verdict, probe_timed_out
        relaunches += 1
        marked = mark(role, "relaunch", event_table.NO_VERDICT_CAUSE)
        if marked:
            return marked


def read_arguments(argv):
    """An exit code once the arguments are refused, else (options, words, test_ids, leaf, flags)."""
    options = dict.fromkeys(VALUE_FLAGS, "")
    words = list(argv)
    while words and takes_a_value(words[0]):
        if len(words) < 2 or not words[1]:
            return entry.refuse("verify: %s needs a value" % words[0], usage=USAGE)
        options[words[0]] = words[1]
        words = words[2:]
    if words[:1] == ["branch"] and len(words) == 2:
        # The branch phase judges the whole branch, so it names no test (build-verify-prompt.sh's own branch form);
        # verify-branch.sh launches it as `branch <issue-spec-file>`, and an empty <test-path> is what the builder
        # takes.
        words = [*words, ""]
    elif len(words) < 3:
        return entry.refuse(usage=USAGE)
    if not HEX_SHA.fullmatch(options["--branch-base"]):
        return entry.refuse("verify: %s needs --branch-base <sha> as 7-40 lowercase hex characters, got '%s'"
                            % (words[0], options["--branch-base"]), usage=USAGE)
    leaf = "verify-" + words[0]
    flags = leaf_flags(leaf, os.environ.get("VERIFY_LEAF_ARGS"))
    if flags is None:
        return 2
    if not all(words[:2 if words[0] == "branch" else 3]):
        return entry.to_contract(build_verify_prompt.refuse())
    words, test_ids = pin_ids(words)
    if len(words) > 4:
        return entry.to_contract(build_verify_prompt.refuse("build-verify-prompt: too many arguments"))
    return options, words, test_ids, leaf, flags


def gated_prompt(options, words, test_ids):
    """An exit code when the prompt or the phase's gate refuses, else the built prompt."""
    # The commit a verifier reads its run lines, and whether it is veri's own tree, at (#4263): the `--branch-base` the
    # conductor recorded (#4375, #4376), never a merge base with a remote-tracking ref a leaf could rewrite.
    base = options["--branch-base"]
    code, built = build_verify_prompt.build(build_verify_prompt.Request(
        options["--step"], options["--fast-cmd"], *words, branch_base=base, root=event.toplevel() or ".",
        supersede_base=options["--supersede-base"], step_green=options["--step-green"],
        frozen_edit=options["--frozen-edit"], test_ids=test_ids))
    if code:
        return entry.to_contract(code)
    gate = PHASE_GATES.get(words[0])
    refused = gate(words, options) if gate else None
    return built if refused is None else refused


def launched_reply(leaf, built, flags):
    """An exit code when no reply stands, else (the tree's guard, judged_reply's tuple)."""
    top = event.toplevel()
    run = top if top and top != os.getcwd() else ""
    run_state = os.path.join(run, ".tdd")
    prompt_path = run_dir.run_file(run, "%s.prompt" % leaf)
    os.makedirs(run_state, exist_ok=True)
    with open(prompt_path, "wb") as prompt:
        prompt.write(built.rstrip(b"\n"))
    guard = leaf_tree_guard.snapshot()
    if is_unreadable(guard, "before", leaf):
        return 2
    raw_retries = tunables.get("VERI_NO_VERDICT_RETRIES", unless_empty=True)
    try:
        retries = tunables.tokens(raw_retries)
    except ValueError:
        entry.write(sys.stderr, "verify: VERI_NO_VERDICT_RETRIES must be a non-negative integer,"
               " got '%s'" % raw_retries)
        return 2
    command = [sibling("supervise.sh"), leaf, sibling("run-leaf.sh"), prompt_path, *flags]
    reply = judged_reply(leaf, command, guard, retries)
    return reply if isinstance(reply, int) else (guard, reply)


def main(argv):
    read = read_arguments(argv)
    if isinstance(read, int):
        return read
    options, words, test_ids, leaf, flags = read
    built = gated_prompt(options, words, test_ids)
    if isinstance(built, int):
        return built
    launched = launched_reply(leaf, built, flags)
    if isinstance(launched, int):
        return launched
    guard, reply = launched
    return settled_verdict(options, words[0], leaf, guard, reply)


def settled_verdict(options, phase, leaf, guard, reply):
    """The exit code for a standing reply, its verdict journalled, a failed one's tree kept and its reason printed."""
    role, out, code, reason, no_verdict, probe_timed_out = reply
    if code == 0 and phase == "green" and options["--step"]:
        surviving = survivors(options["--step"])
        if surviving[0]:
            code, reason = surviving
    word = {0: "PASS", 1: "REJECT"}.get(code, "malformed")
    cause = ["cause=verify-timeout"] if probe_timed_out else [event_table.NO_VERDICT_CAUSE] if no_verdict else []
    check = named_check(out) if phase == "green" else []
    judged = ["tree=" + guard.tree] if guard.tree else []
    marked = mark(role, "verdict", "verdict=" + word, "reason=" + reason.split("\n", 1)[0], *cause, *check, *judged,
                  "name=" + leaf)
    if marked:
        return marked
    issue, step = tunables.read("VERI_ISSUE") or None, tunables.read("VERI_STEP") or None
    if word != "PASS" and guard.tree and issue and step:
        preserve(issue, step, leaf, role["VERI_ATTEMPT"],
                 "no-verdict" if no_verdict else word.lower())
    entry.write(sys.stdout, reason)
    return entry.to_contract(code)


def survivors(step):
    code, printed, err = replaces_case_survivors.survivors(step)
    sys.stderr.write(err)
    return (code, printed.rstrip("\n")) if code in (1, 2) else (0, "")


CHECK_RE = re.compile(rb"^[ \t]*CHECK:[ \t]*(.*?)[ \t\r]*$", re.MULTILINE)


def named_check(out):
    """The `check=<n>` word for the reply's last `CHECK:` line when its value is one digit 1 to 5, else none."""
    said = CHECK_RE.findall(out.replace(b"\0", b""))
    return ["check=" + said[-1].decode()] if said and said[-1] in (b"1", b"2", b"3", b"4", b"5") else []


def without_checks(out):
    """The reply with every `CHECK:` line dropped, so the verdict and the reason read as if the verifier wrote none."""
    return b"\n".join(line for line in out.split(b"\n") if not CHECK_RE.match(line.replace(b"\0", b"")))


def parse(out, read):
    return read(out.replace(b"\0", b"").decode("utf-8", "surrogateescape"))


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
