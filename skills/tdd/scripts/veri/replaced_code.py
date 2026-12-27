"""replaced-code.sh's section of a run's pull request body, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import os
import re
import subprocess
import sys
import tempfile
import time

import case_history
import detect_test_command
import entry
import git
import github
import ledger
import replacement_proof
import run_dir

USAGE = "usage: replaced-code.sh <n>"
UNKNOWN = "unknown"
REGION_RE = re.compile(r"`[^`]+` in `[^`]+`|[^\s`]+:\d+-\d+")


def regions(text):
    """The regions step <text> names, else the step's text without the ledger's marks."""
    name = ledger.body(text)
    return REGION_RE.findall(text) or [name.removesuffix(ledger.trailing_markers(name))]


def surround_end(text, n):
    """The commit that ended <text>'s Surround phase, else None."""
    path, step = run_dir.ledger(replacement_proof.CHECKOUT, n), ledger.unphased(text)
    return next((rev for rev in reversed(case_history.revisions(path))
                 for item in ledger.ledger_items(case_history.text_at(rev, path))
                 if ledger.unphased(item.group(2)) == step and ledger.mark("surround", "done") in item.group(2)), None)


def old_code(region, text, n):
    """<region>'s file at the commit that ended <text>'s Surround phase, and the region's first and last line in it;
    an empty span when they cannot be read."""
    unread = [], 1, 0
    if not REGION_RE.fullmatch(region):
        return unread
    ended = surround_end(text, n)
    if ended is None:
        return unread
    symbol = re.fullmatch(r"`([^`(]+)(?:\(\))?` in `([^`]+)`", region)
    name, file = symbol.groups() if symbol else (None, region.rpartition(":")[0])
    lines = case_history.text_at(ended, file).splitlines()
    if not symbol:
        first, last = map(int, region.rpartition(":")[2].split("-"))
        return lines, first, last
    try:
        body = ast.parse("\n".join(lines)).body
    except SyntaxError:
        return unread
    node = next((node for node in body if getattr(node, "name", None) == name), None)
    return (lines, node.lineno, node.end_lineno) if node else unread


def test_seconds(cases, allowance, rev=None):
    """The seconds <cases> take, each run through the one-test-file command, in the checkout or in a temporary
    worktree of <rev>; `unknown` when the repo declares none, no case is left to run or a run exits non-zero."""
    one = detect_test_command.resolved("one test file", None, replacement_proof.CHECKOUT)
    if one is None or not cases:
        return UNKNOWN
    if rev is None:
        return timed(os.fsdecode(one), cases, replacement_proof.CHECKOUT, allowance)
    with tempfile.TemporaryDirectory() as scratch:
        tree = os.path.join(scratch, "tree")
        if not git.ok("worktree", "add", tree, rev):
            return UNKNOWN
        seconds = timed(os.fsdecode(one), cases, tree, allowance)
        git.ok("worktree", "remove", "--force", tree)
        return seconds


def timed(one, cases, tree, allowance):
    started = time.monotonic()
    for case in cases:
        began = time.monotonic()
        ran = github.bounded_group(["sh", "-c", one, "sh", case], "VERI_REPLACED_CODE_TIMEOUT", allowance[0],
                                   cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        allowance[0] -= time.monotonic() - began
        if ran.returncode:
            return UNKNOWN
    return "%.1f" % (time.monotonic() - started)


def from_own_commits(read, *args):
    """<read>(*args), else an empty list when a step's own commits cannot be found; a git that cannot start raises."""
    try:
        return read(*args)
    except git.GitFailed as failed:
        if failed.returncode is None:
            raise
        return []
    except (LookupError, OSError):
        return []


def head_text(path):
    """<path>'s text at HEAD, None when git cannot show it."""
    try:
        return case_history.text_at("HEAD", path) or git.out("show", "HEAD:" + path)
    except git.GitFailed:
        return None


def retired_cases(pins, n, ended):
    """The cases <pins>' commits added that are at <ended> and gone from HEAD."""
    added = replacement_proof.cases_added(pins, n, ended)
    return sorted(set(added) - set(replacement_proof.cases_added(pins, n)))


def longest_function(spans):
    """The lines of the longest function lying inside one of the (source, first line, last line) <spans>."""
    lengths = (node.end_lineno - node.lineno + 1
               for source, first, last in spans for node in ast.walk(ast.parse(source))
               if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
               and first <= node.lineno <= node.end_lineno <= last)
    try:
        return max(lengths, default=UNKNOWN)
    except SyntaxError:
        return UNKNOWN


def print_figures(phases, component, n, allowance):
    """The before and after table of the region whose ledger steps are <phases> and whose new files are <component>."""
    text = phases[0]
    group = [step for step in phases if ledger.has_kind(step, ledger.REPLACEMENT_MARK)]
    lines, first, last = old_code(regions(text)[0], text, n)
    before = len(lines[first - 1:last]) or UNKNOWN
    built = [head_text(path) for path in component]
    unread = not built or any(source is None or "\0" in source for source in built)
    after = UNKNOWN if unread else sum(len(source.splitlines()) for source in built)
    print("\n| | before | after |\n|---|---|---|\n| lines | %s | %s |" % (before, after))
    old_longest = longest_function([("\n".join(lines), first, last)])
    new_longest = UNKNOWN if unread else longest_function((source, 1, len(source.splitlines())) for source in built)
    print("| longest function | %s | %s |" % (old_longest, new_longest))
    ended = surround_end(text, n)
    pins = [step for step in phases if "surround" in ledger.listed_phases(step)]
    retired = from_own_commits(retired_cases, pins, n, ended)
    own = from_own_commits(replacement_proof.cases_added, group, n)
    seconds = test_seconds(retired, allowance, ended), test_seconds(own, allowance)
    print("| test seconds | %s | %s |" % seconds)


def print_group(phases, held, n, allowance):
    """The entry of the region whose ledger steps are <phases>, with the odd behaviour ledger text <held> records."""
    group = [step for step in phases if ledger.has_kind(step, ledger.REPLACEMENT_MARK)]
    component = from_own_commits(replacement_proof.files_added, group, n)
    region = regions(phases[0])
    print("\n- Old code: %s\n- New component: %s" % (", ".join(region), ", ".join(component) or UNKNOWN))
    if group:
        print_figures(phases, component, n, allowance)
    recorded = "- %s: " % ", ".join(region)
    odd = [line.removeprefix(recorded) for line in held.splitlines() if line.startswith(recorded)]
    for behaviour in odd or [UNKNOWN]:
        print("\n- Odd behaviour kept: " + behaviour)


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    n = argv[0]
    path = run_dir.ledger(replacement_proof.CHECKOUT, n)
    held = ledger.read_ledger(path)
    texts = [step.text for step in ledger.ledger_steps(held)]
    surrounds = [at for at, text in enumerate(texts) if ledger.listed_phases(text) == ledger.SEAM_PHASES]
    if not surrounds:
        return 3
    allowance = [github.wait_seconds("VERI_REPLACED_CODE_TIMEOUT", 1)]
    print("## Replaced code")
    for start, end in zip(surrounds, surrounds[1:] + [len(texts)], strict=True):
        print_group(texts[start:end], held, n, allowance)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
