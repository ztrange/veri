"""diff-step.sh's computation, run in-process: a ⟦diff-checked⟧ step's clean path (DIFF-CHECKED.md), sliced like the
fused halves of a step, ending on step-tick.sh (PRD 038.3)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import os
import re
import sys
from dataclasses import dataclass

import add_ledger_step
import fused
import fused_step
import refactor_owed
import run_dir
import run_line
import run_start
import tunables
from ledger import STEP_RE, added_file, handed_out, has_kind, read_ledger
from quality_findings import NODE_SEPARATOR

NAME = "diff-step"
USAGE = "usage: diff-step.sh <n>"
SPEC = ".tdd/issue-%s-spec.md"
REPORT = ".tdd/%s.out"
LEDGER = run_dir.ledger("", "%s")
KIND = "⟦diff-checked⟧"
OWED_REFACTOR = "⟦owed-refactor⟧"
OWED = run_dir.refactor_owed("", "%s")
OWED_SCRIPT = "refactor-owed.sh"
PARAMS_OPEN = "["
PARAMS_CLOSE = "]"
DEVELOP = "develop"
DEVELOP_DIFF = "develop-diff"
DEVELOP_DIFF_KILLED = DEVELOP_DIFF + "-killed"
VERDICT_DIFF = "verdict-diff"
SINCE_RANGE = "%s..HEAD"
# The step owed_regrade appends per unit a ⟦branch-repair⟧ left owing a grade.
REGRADE = "regrade `%s` ⟦skill-edit⟧"

# The $S/ scripts this call makes, in the order each is first made (git aside).
CALLS = ("build-develop-prompt.sh", "stop-requested.sh", "detach-leaf.sh", "supervise.sh", "run-leaf.sh",
         "wait-leaf.sh", "suite-reported.sh", "diff-leaf-deviation.sh", "mutation-parity.sh", OWED_SCRIPT,
         "prose-owed.sh", "timed-test-run.sh", "run-verdict.sh", "step-tick.sh")


@dataclass(frozen=True)
class StepRun:
    n: str
    wt: str
    step: str
    values: dict


@dataclass(frozen=True)
class SuiteCase:
    text: str
    suite: str
    case: str


def main(argv):
    return fused.entry(argv, NAME + ".sh", run)


def run(n):
    given = fused_step.inputs(NAME + ".sh", n, LEDGER, SPEC)
    if given is None:
        return 2
    settled, wt = given
    step = fused_step.first_step(wt, n, handed_out)
    if step is None or not has_kind(step, KIND):
        sys.stderr.write("diff-step.sh: no open %s step in %s\n" % (KIND, LEDGER % n))
        return 2
    at, values = resume(n, wt, settled, step)
    if at == DEVELOP_DIFF:
        code = fused.wait(wt, n, NAME, DEVELOP_DIFF)
        if code != 0:
            fused.save_wait(wt, n, NAME, DEVELOP_DIFF_KILLED, values)
            raise fused.Stop(DEVELOP, "wait-leaf.sh %s exit %d" % (DEVELOP_DIFF, code), code)
        fused.checked(DEVELOP, fused.script("suite-reported.sh"), values["leaf"], cwd=wt,
                      err=".tdd/suite-reported.err")
        at = verify(StepRun(n, wt, step, values), settled)
    undone = at == "undone" or at == VERDICT_DIFF and await_verdict(StepRun(n, wt, step, values))
    if has_kind(step, "⟦test-quality⟧"):
        found = possible_bug(wt, values["leaf"])
        if found:
            route_possible_bug(n, wt, found)
        else:
            flip(StepRun(n, wt, step, values))
    if has_kind(step, OWED_REFACTOR):
        (record_failed if undone else record_applied)(StepRun(n, wt, step, values))
    fused.checked("tick", fused.script("step-tick.sh"), n, cwd=wt)
    return 0


def await_verdict(step_run):
    """The verdict-diff wait: a removal or owed-refactor step's REJECT (exit 1) drops the leaf's commits,
    returns True and goes on; any other non-zero exit is a stop."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    undoable = has_kind(step, "⟦redundant-case⟧") or has_kind(step, OWED_REFACTOR)
    code = fused.wait(wt, n, NAME, VERDICT_DIFF, rejected_step=None if undoable else step)
    rejected = undoable and code == 1
    if rejected:
        drop_leaf_commits(wt, values)
    elif code != 0:
        raise fused.Stop("verify", "wait-leaf.sh %s exit %d" % (VERDICT_DIFF, code), code)
    return rejected


def resume(n, wt, settled, step):
    """(at, values) the call goes on from: the wait record's, else a killed develop-diff's; a killed one with a commit
    since its step base goes to verdict-diff, without one to a new develop-diff."""
    resumed = fused.load_wait(wt, n, NAME)
    at, values = resumed if resumed is not None else (DEVELOP_DIFF_KILLED, {"step_base": step_base(n, wt),
                                                                           "leaf": DEVELOP_DIFF})
    if at != DEVELOP_DIFF_KILLED:
        return at, values
    if committed_since(n, wt, values["step_base"]):
        return verify(StepRun(n, wt, step, values), settled), values
    return develop(StepRun(n, wt, step, values), settled)


def committed_since(n, wt, base):
    """The paths a commit since <base> changed, the ledger aside."""
    changed = fused.checked(DEVELOP, "git", "diff", "--name-only", SINCE_RANGE % base, cwd=wt).splitlines()
    return [path for path in changed if path != LEDGER % n]


def route_possible_bug(n, wt, found):
    """A POSSIBLE-BUG: value's route (SG5): a ⟦quality-repair⟧ step while the ledger holds fewer than
    VERI_QUALITY_REPAIRS of them, else a not-fixed line in the test-quality record."""
    steps = [line for line in read_ledger(run_dir.ledger(wt, n)).split("\n") if STEP_RE.fullmatch(line)]
    if sum(has_kind(line, "⟦quality-repair⟧") for line in steps) < int(tunables.get("VERI_QUALITY_REPAIRS")):
        quality_repair(n, wt, found)
    else:
        unrepaired(n, wt, found)


def quality_repair(n, wt, found):
    """The ⟦diff-checked⟧ ⟦quality-repair⟧ step a POSSIBLE-BUG: line causes (SG4), appended after the ledger's last
    step and committed as a plan: commit; add-ledger-step.sh refusing it is no answer, exit 2 before the tick."""
    text = "fix the bug a strengthened test found: POSSIBLE-BUG: %s ⟦diff-checked⟧ ⟦quality-repair⟧" % " ".join(
        found.replace("⟦", "[").replace("⟧", "]").split())
    here = fused_step.StageRun("tick", wt, n)
    code = fused_step.append_repair(here, [text], "plan: quality-repair step")
    if code != 0:
        raise fused.Stop("tick", "add-ledger-step.sh exit %d" % code, 2)


def unrepaired(n, wt, found):
    """A POSSIBLE-BUG: value `<file>::<case> <expects X, code yields Y>` past VERI_QUALITY_REPAIRS (SG5), appended to
    .tdd/issue-<n>-test-quality as the `<kind> | <file>::<case> | <why>` line the PR body's ### Test quality renders."""
    case, _, why = " ".join(found.split()).partition(" ")
    with open(os.path.join(wt, ".tdd", "issue-%s-test-quality" % n), "a", encoding="utf-8") as record:
        record.write("possible-bug | %s | %s; not fixed: past VERI_QUALITY_REPAIRS\n" % (case, why))


def flip(step_run):
    """The flip of a ⟦test-quality⟧ step (DST3): the last `FLIP: <test file> '<old>→<new>'` line of the report of the
    leaf that made the step's last commit, probed with the `veri: one test file:` command on that file, else the
    all-tier one. The probe's 0 goes on; its 1, or no readable FLIP: line, is a verify-diff REJECT; its 2, or a
    detect-test-command.sh 2, no answer. The FLIP: line is read here, never handed to a verifier (DST12)."""
    wt = step_run.wt
    path, old, new = checked_flip(step_run)
    code, alone, _= fused.call(fused.script("detect-test-command.sh"), "--tier", "one test file", cwd=wt)
    if code == 0:
        command = ("sh", "-c", alone.strip(), "sh", path)
    elif code == 3:
        command = ("sh", "-c", fused.checked("flip", fused.script("detect-test-command.sh"), "--tier", "all",
                                             cwd=wt).strip())
    else:
        raise fused.Stop("flip", "detect-test-command.sh --tier one test file exit %d" % code, 2)
    code, _, probe_err = fused.call(fused.script("mutation-probe.sh"), path, old, new, "--", *command, cwd=wt,
                                    out=".tdd/flip-probe.out")
    if code == 1:
        reject(step_run, "flip", "REJECT: flipping %s→%s in %s left %s green\n" % (old, new, path, path))
    if code == 2 and "the mutated file failed to load" in probe_err:
        reject(step_run, "flip", "REJECT: flipping %s→%s in %s left the test file unloadable\n"
               "Make <old> and <new> differ only in the text meant to change.\n" % (old, new, path))
    if code != 0:
        raise fused.Stop("flip", "mutation-probe.sh exit %d" % code, 2)


def checked_flip(step_run):
    """(test file, old, new) of the leaf's FLIP: line, <old> occurring once in the file; else a verify-diff
    REJECT."""
    wt, leaf = step_run.wt, step_run.values["leaf"]
    said = fused.report("flip", wt, REPORT % leaf, "FLIP")["FLIP"]
    parsed = parse_flip(said or "")
    if parsed is None:
        reject(step_run, "flip", "REJECT: the report of %s carries no FLIP: line\n" % leaf)
    path, old, new = parsed
    with open(os.path.join(wt, path), encoding="utf-8") as f:
        count = f.read().count(old)
    if count != 1:
        reject(step_run, "flip", "REJECT: the FLIP: line's <old> `%s` occurs %d times in %s, not once\n"
               "Widen <old> with text from its own line until it occurs once.\n" % (old, count, path))
    return path, old, new


def parse_flip(value):
    """(test file, old, new) of a FLIP: value `<test file> '<old>→<new>'`; None when it is not one."""
    path, _, rest = value.strip().partition(" ")
    rest = rest.strip()
    if not path or len(rest) < 2 or rest[0] != "'" or rest[-1] != "'" or "→" not in rest:
        return None
    old, _, new = rest[1:-1].partition("→")
    return path, old, new


def reject(step_run, where, reason):
    """A verify-diff REJECT the stage itself finds (the flip): <reason> written to
    .tdd/verify-diff.reason, the step's rejected record left as a verifier's REJECT leaves it, so revise.sh <n> diff
    takes the step up; then a stop with exit 1."""
    import json
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    with open(os.path.join(wt, ".tdd", "verify-diff.reason"), "w") as f:
        f.write(reason)
    with open(fused.wait_record(wt, n, NAME + "-rejected"), "w") as f:
        json.dump({"conductor": fused.conductor(wt), "at": VERDICT_DIFF, "values": values, "step": step}, f)
    raise fused.Stop(where, reason.strip(), 1)


def step_base(n, wt):
    """The step base sha, a committed fact: the ledger's last commit (DIFF-CHECKED.md)."""
    return fused.checked(DEVELOP, "git", "log", "-1", "--format=%H", "--", LEDGER % n, cwd=wt).strip()


def develop(step_run, settled):
    """The develop-diff leaf's launch over <step_run>'s step base. (at, values) for the wait."""
    n, wt, step, base = step_run.n, step_run.wt, step_run.step, step_run.values["step_base"]
    fast = settled["fast_cmd"]
    fused.checked(DEVELOP, fused.script("build-develop-prompt.sh"), "diff", SPEC % n, step, fast, fast, cwd=wt,
                  out=".tdd/%s.prompt" % DEVELOP_DIFF)
    fused.launch(DEVELOP, wt, DEVELOP_DIFF, "run-leaf.sh", ".tdd/%s.prompt" % DEVELOP_DIFF, "--permission-mode",
                 "bypassPermissions", env=fused.step_env(n, step, VERI_TEST_CMD=fast), out=".tdd/%s.out" % DEVELOP_DIFF,
                 err=".tdd/%s.err" % DEVELOP_DIFF)
    values = {"step_base": base, "leaf": DEVELOP_DIFF}
    fused.save_wait(wt, n, NAME, DEVELOP_DIFF, values)
    return DEVELOP_DIFF, values


def verify(step_run, settled):
    """The leaf's check, then the verifier: diff-leaf-deviation.sh (0 a deviation recorded, 3 none, both going on),
    then, unless a ⟦test-quality⟧ step's leaf reported a POSSIBLE-BUG: line over no commit since the step base (one
    over a commit is no answer, exit 2: the claim that nothing was committed is checked, never trusted), verdict-diff,
    or its recorded skip with `diff` switched off (ADR-0033): the leaf launched, or None; "undone" for an
    owed-refactor step with nothing committed."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    leaf = values["leaf"]
    fused.checked(DEVELOP, fused.script("diff-leaf-deviation.sh"), leaf, values["step_base"], LEDGER % n, cwd=wt,
                  ok=(0, 3))
    if has_kind(step, OWED_REFACTOR) and not committed_since(n, wt, values["step_base"]):
        undo_uncommitted(wt, values)
        return "undone"
    judged = step
    if has_kind(step, "⟦redundant-case⟧"):
        judged = judged_removal(step_run)
        if judged is None:
            return None
    if has_kind(step, OWED_REFACTOR):
        judged = naming_refactoring(step_run)
    if has_kind(step, "⟦branch-repair⟧") and owed_regrade(step_run):
        return None
    if has_kind(step, "⟦test-quality⟧") and possible_bug(wt, leaf):
        committed = fused.checked(DEVELOP, "git", "diff", "--name-only", SINCE_RANGE % values["step_base"], cwd=wt)
        if committed.strip():
            raise fused.Stop(DEVELOP, "POSSIBLE-BUG: reported over commits since the step base: %s"
                             % " ".join(committed.split()), 2)
        return None
    if fused_step.verify_switched_off(wt, n, "diff"):
        fused.mark("verify", wt, n, step, "verify-diff-skipped", "reason=switched-off")
        with open(os.path.join(wt, ".tdd", VERDICT_DIFF + ".exit"), "w") as f:
            f.write("skipped\n")
        return None
    launch_verdict("verify", n, wt, settled, step, values, judged)
    fused.save_wait(wt, n, NAME, VERDICT_DIFF, values)
    return VERDICT_DIFF


def judged_removal(step_run):
    """The removal step's text naming only its proven cases; None, the leaf's commits dropped, with none proven."""
    proven = prove_removal(step_run) if only_case_file(step_run) else []
    if not proven:
        drop_leaf_commits(step_run.wt, step_run.values)
        return None
    return naming_only(step_run.step, proven)


def naming_refactoring(step_run):
    """The owed-refactor step's text, its candidate as `refactor-owed.sh step` prints it."""
    candidate = owed_candidate(step_run)
    named = fused.checked("verify", fused.script(OWED_SCRIPT), "step", candidate, cwd=step_run.wt)
    return step_run.step.replace(candidate, named.rstrip("\n"))


def owed_candidate(step_run):
    """The longest not-done candidate of the owed file that the step's text holds."""
    rows = refactor_owed.not_done_records(refactor_owed.owed_lines(os.path.join(step_run.wt, OWED % step_run.n)))
    return max((text for _, _, text in rows if text in step_run.step), key=len)


def record_applied(step_run):
    """The step's candidate recorded applied with HEAD, the leaf's last commit; step-tick.sh commits the owed file."""
    wt = step_run.wt
    sha, _, subject = fused.checked("tick", "git", "log", "-1", "--format=%h %s", cwd=wt).rstrip("\n").partition(" ")
    fused.checked("tick", fused.script(OWED_SCRIPT), "applied", OWED % step_run.n, owed_candidate(step_run),
                  sha, subject, cwd=wt)


def record_failed(step_run):
    fused.checked("tick", fused.script(OWED_SCRIPT), "not-done", OWED % step_run.n, owed_candidate(step_run),
                  "step-failed", cwd=step_run.wt)


def drop_leaf_commits(wt, values):
    fused.checked(DEVELOP, "git", "reset", "--hard", values["step_base"], cwd=wt)


def undo_uncommitted(wt, values):
    drop_leaf_commits(wt, values)
    fused.checked(DEVELOP, "git", "clean", "-fdq", cwd=wt)


def removal_pairs(step):
    """The (deleted case, kept case) pairs <step> names, in its order."""
    return [found.groups() for found in named_pairs(step)]


def named_pairs(step):
    case = r"([^\s`]+::[\w\-.:]*\w(?:\[.*?\](?=[,:]?\s))?)"
    return list(re.finditer(case + ", covered by (?:kept )?" + case, step))


def naming_only(step, cases):
    """<step> without the clause, from its pair to the next one, of each deleted case not in <cases>."""
    found = named_pairs(step)
    tail = re.search(r"(?:; delete only [^;⟦]*?)?(?: ?⟦[^⟧]*⟧)*$", step).start()
    ends = [pair.start() for pair in found[1:]] + [tail]
    clauses = [step[pair.start():end].rstrip("; ") for pair, end in zip(found, ends, strict=True) if pair[1] in cases]
    return step[:found[0].start()] + "; ".join(clauses) + step[tail:]


def only_case_file(step_run):
    """True when no commit since the step base changes any file but those of the cases <step> deletes."""
    suites = [deleted.partition(NODE_SEPARATOR)[0] for deleted, _ in removal_pairs(step_run.step)]
    changed = committed_since(step_run.n, step_run.wt, step_run.values["step_base"])
    return all(path in suites for path in changed)


def prove_removal(step_run):
    """mutation-parity.sh on the leaf's `covered` REMOVED: row of each case <step> names, a table of that row alone,
    every case file put as the step base holds it for the calls. Empty when no row is readable and exits 0. Else the
    cases that stay deleted:
    a file with every case proven then as the leaf's commit holds it, in any other each unproven case put back as the
    step base holds it, in a test: commit of its own. A proven instance of such a file that singled_out refuses counts
    as unproven."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    said = fused.report(DEVELOP, wt, REPORT % values["leaf"], "REMOVED", every=True)["REMOVED"]
    fields = [[field.strip() for field in line.split("|")] for line in said]
    rows = {(row[1], row[2]): row for row in fields if len(row) == 4 and row[0] == row[1].partition(NODE_SEPARATOR)[0]}
    pairs = removal_pairs(step)
    suites = {deleted.partition(NODE_SEPARATOR)[0] for deleted, _ in pairs}
    fused.checked(DEVELOP, "git", "checkout", values["step_base"], "--", *suites, cwd=wt)
    proven = proven_alone(wt, n, pairs, rows)
    unproven = [deleted for deleted, _ in pairs if deleted not in proven]
    partial = {case.partition(NODE_SEPARATOR)[0] for case in unproven}
    uncuttable = [case for case, _ in pairs if case.partition(NODE_SEPARATOR)[0] in partial
                  and case.endswith(PARAMS_CLOSE) and not singled_out(wt, case)]
    inseparable = [case for case in proven if case in uncuttable]
    if len(inseparable) == len(proven):
        return []
    if suites - partial:
        fused.checked(DEVELOP, "git", "restore", "--source=HEAD", "--staged", "--worktree", "--", *(suites - partial),
                      cwd=wt)
    gone = [deleted for deleted, _ in pairs if deleted not in uncuttable]
    restore_cases(wt, values["step_base"], unproven, gone)
    return [case for case in proven if case not in inseparable]


def restore_cases(wt, base, unproven, gone):
    """Each <unproven> case put back as <base> holds its file, less the cases of <gone> still out, in a test: commit of
    its own where that changes the file. Takes each restored case off <gone>."""
    for case in unproven:
        if case in gone:
            gone.remove(case)
        suite = case.partition(NODE_SEPARATOR)[0]
        fused.checked(DEVELOP, "git", "checkout", base, "--", suite, cwd=wt)
        cut_cases_from(wt, suite, gone)
        fused.checked(DEVELOP, "git", "add", "--", suite, cwd=wt)
        if fused.call("git", "diff", "--quiet", "HEAD", "--", suite, cwd=wt)[0]:
            fused.checked(DEVELOP, "git", "commit", "-m", "test: restore an unproven redundant case", "--", suite,
                          cwd=wt)


def proven_alone(wt, n, pairs, rows):
    """The deleted cases of <pairs>, in order, whose row of <rows> mutation-parity.sh exits 0 on, as a table of that
    row alone."""
    table = ".tdd/issue-%s-redundant-pairs" % n
    proven = []
    for deleted, kept in pairs:
        if (deleted, kept) not in rows:
            continue
        suite, _, _, patch = rows[deleted, kept]
        with open(os.path.join(wt, table), "w") as f:
            f.write("\t".join([suite, deleted, "covered", kept, patch]) + "\n")
        if fused.call(fused.script("mutation-parity.sh"), table, cwd=wt)[0] == 0:
            proven.append(deleted)
    return proven


def cut_cases_from(wt, suite, cases):
    """Rewrites <suite> without the functions and methods <cases> names, any class left with no body, and the helpers
    only those used, each with its decorators and the blank lines above it."""
    path = os.path.join(wt, suite)
    with open(path) as f:
        text = f.read()
    lines, cut = text.splitlines(keepends=True), set()
    body = ast.parse(text).body
    named = named_nodes(body, suite, cases)
    gone = list(named)
    while orphans := orphaned_helpers(body, gone):
        gone += orphans
    for node in gone:
        first = min(d.lineno for d in [node, *getattr(node, "decorator_list", [])])
        cut.update(range(len("".join(lines[:first - 1]).rstrip().splitlines()), node.end_lineno))
    rest = "".join(line for index, line in enumerate(lines) if index not in cut)
    for case in cases:
        if case.startswith(suite + NODE_SEPARATOR) and case.endswith(PARAMS_CLOSE):
            rest = cut_value(SuiteCase(rest, suite, case))
    with open(path, "w") as f:
        f.write(rest)


def orphaned_helpers(body, cut):
    """The definitions and module constants of <body> that a node of <cut> names and nothing outside <cut> needs: no
    other node there names it, as a name, a parameter (a fixture request) or a string (`usefixtures`), and it is no
    autouse fixture."""
    rest = [node for node in body if node not in cut]
    wanted, found = used_names(cut), []
    for node in rest:
        names, others = defined_names(node), [other for other in rest if other is not node]
        if names and names <= wanted - used_names(others) - strings(others) and not autouse(node):
            found.append(node)
    return found


def defined_names(node):
    """The names a module-level definition or plain assignment binds; empty for any other node."""
    if isinstance(node, ast.Assign) and all(isinstance(target, ast.Name) for target in node.targets):
        return {target.id for target in node.targets}
    return {node.name} if hasattr(node, "name") else set()


def used_names(nodes):
    """The names and the parameters in <nodes>."""
    found = [part for node in nodes for part in ast.walk(node)]
    return {part.id for part in found if isinstance(part, ast.Name)} | {
        part.arg for part in found if isinstance(part, ast.arg)}


def strings(nodes):
    return {part.value for node in nodes for part in ast.walk(node)
            if isinstance(part, ast.Constant) and isinstance(part.value, str)}


def autouse(node):
    return any(keyword.arg == "autouse" for decorator in getattr(node, "decorator_list", []) for keyword in
               getattr(decorator, "keywords", []))


def singled_out(wt, case):
    """True when the parametrized <case>'s test has one parametrize decorator, its value list, and any `ids=` one,
    written out in it, and exactly one entry there gives the case its id."""
    suite = case.partition(NODE_SEPARATOR)[0]
    with open(os.path.join(wt, suite)) as f:
        marks = parametrize_marks(SuiteCase(f.read(), suite, case))
    if len(marks) != 1 or len(marks[0].args) < 2:
        return False
    values, ids = value_lists(marks[0])
    named = values if ids is None else ids
    instance = case[len(suite + NODE_SEPARATOR):].partition(PARAMS_OPEN)[2].removesuffix(PARAMS_CLOSE)
    return (all(hasattr(listed, "elts") for listed in filter(None, (values, ids)))
            and sum(instance_id(entry) == instance for entry in named.elts) == 1)


def value_lists(mark):
    """(value list, `ids=` one or None) of the parametrize decorator <mark>."""
    return mark.args[1], next((keyword.value for keyword in mark.keywords if keyword.arg == "ids"), None)


def parametrize_marks(source):
    """The parametrize decorators of the test in <source>.text, <source>.suite's source, that the parametrized
    <source>.case is of."""
    node = ast.parse(source.text)
    for part in source.case[len(source.suite + NODE_SEPARATOR):].partition(PARAMS_OPEN)[0].split(NODE_SEPARATOR):
        node = next(child for child in node.body if getattr(child, "name", None) == part)
    return [d for d in node.decorator_list if ast.unparse(d).startswith("pytest.mark.parametrize(")]


def cut_value(source):
    """<source>.text, <source>.suite's source, without the entry that gives the parametrized <source>.case its id in
    its test's value list, and that entry's `ids=` one."""
    instance = source.case[len(source.suite + NODE_SEPARATOR):].partition(PARAMS_OPEN)[2].removesuffix(PARAMS_CLOSE)
    values, ids = value_lists(parametrize_marks(source)[0])
    named = values if ids is None else ids
    kept = [index for index, entry in enumerate(named.elts) if instance_id(entry) != instance]
    data = source.text.encode()
    starts = [0]
    for line in data.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    for listed in filter(None, (ids, values)):
        rest = ", ".join(ast.get_source_segment(source.text, listed.elts[index]) for index in kept)
        head = data[:starts[listed.lineno - 1] + listed.col_offset]
        tail = data[starts[listed.end_lineno - 1] + listed.end_col_offset:]
        data = head + ("[%s]" % rest).encode() + tail
    return data.decode()


def instance_id(entry):
    """The id pytest gives a value list's <entry>, or an `ids=` list's."""
    if isinstance(entry, ast.Call):
        return "".join(instance_id(keyword.value) for keyword in entry.keywords if keyword.arg == "id")
    if isinstance(entry, ast.Tuple):
        return "-".join(instance_id(part) for part in entry.elts)
    return str(entry.value) if isinstance(entry, ast.Constant) else ast.unparse(entry)


def named_nodes(body, prefix, cases):
    """The nodes of <body> that <cases> names under <prefix>; a class whose whole body is named stands for it."""
    found = []
    for node in body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        name = prefix + NODE_SEPARATOR + node.name
        if isinstance(node, ast.ClassDef):
            inside = named_nodes(node.body, name, cases)
            rest = node.body[ast.get_docstring(node) is not None:]
            found += [node] if inside and len(inside) == len(rest) else inside
        elif name in cases:
            found.append(node)
    return found


def owed_regrade(step_run):
    """True when `prose-owed.sh .` exits 1 listing only units whose files the step's diff changed, and the fast tier
    fails on nothing else: one ⟦skill-edit⟧ step per unit is added after <step>, committed as a plan: commit, in place
    of a verdict-diff."""
    n, wt, step, values = step_run.n, step_run.wt, step_run.step, step_run.values
    code, listing, _ = fused.call(fused.script("prose-owed.sh"), ".", cwd=wt)
    units = [line.strip() for line in listing.splitlines() if line.strip()]
    if code != 1 or not units:
        return False
    changed = set(fused.checked(DEVELOP, "git", "diff", "--name-only", SINCE_RANGE % values["step_base"],
                                cwd=wt).split())
    if any(unit.partition("#")[0] not in changed for unit in units) or not fast_tier_clean(n, wt):
        return False
    path = run_dir.ledger(wt, n)
    texts = [REGRADE % unit for unit in units]
    request = add_ledger_step.Request(path, "after", step, tuple(texts))
    if add_ledger_step.add(request, add_ledger_step.Options(regrade=True)) != 0:
        raise fused.Stop("verify", "add-ledger-step.sh refused the regrade steps", 2)
    paths = [path, added_file(path)]
    fused.checked("verify", "git", "add", "--", *paths, cwd=wt)
    fused.checked("verify", "git", "commit", "-q", "-m", "plan: regrade the prose the repair left owing", "--",
                  *paths, cwd=wt)
    return True


def fast_tier_clean(n, wt):
    """True when the preflight's fast command, run through timed-test-run.sh, exits 0, or exits 1 or 2 (make's code
    for any failed recipe) with a bounded report naming no failed and no errored case: the owed prose is then the
    tier's only failure. No counts is False."""
    fast = fused.read_settled(run_start.preflight_file(n))["fast_cmd"]
    code, out, _ = fused.call(fused.script("timed-test-run.sh"), "fast", "", *run_line.argv(fast), cwd=wt)
    if code == 0:
        return True
    counts = re.search(r", (\d+) passed, (\d+) failed, (\d+) error$", out.split("\n", 1)[0])
    return code in (1, 2) and counts is not None and int(counts[1]) > 0 and counts.group(2, 3) == ("0", "0")


def possible_bug(wt, leaf):
    """The last `POSSIBLE-BUG:` line of <leaf>'s report, or None: a strengthened case the leaf found red, reverted and
    left uncommitted (SG2), so no verdict-diff judges the step."""
    return fused.report(DEVELOP, wt, REPORT % leaf, "POSSIBLE-BUG")["POSSIBLE-BUG"]


def launch_verdict(where, n, wt, settled, step, values, judged=None):
    """verdict-diff's launch, stopping at <where>: the one set of run-verdict.sh arguments diff-step.sh and revise.sh's
    re-verify share, against the step base taken before the develop-diff leaf ran (REVISE.md *The diff phase*).
    <judged>, when given, is the verifier's --step text in place of <step>."""
    fast = settled["fast_cmd"]
    fused.launch(where, wt, VERDICT_DIFF, "run-verdict.sh", "--step", judged or step, "--fast-cmd", fast,
                 "--branch-base", fused_step.branch_base(where, wt, n), "diff", SPEC % n, values["step_base"],
                 env=fused.step_env(n, step, VERI_TEST_CMD=fast), out=".tdd/verify-diff.reason",
                 err=".tdd/verify-diff.err")



if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
