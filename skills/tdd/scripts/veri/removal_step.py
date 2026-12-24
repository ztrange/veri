"""diff-step.sh's removal step: the proof of each ⟦redundant-case⟧ deletion and the cutting of the proven cases."""
import ast
import os
import re
from dataclasses import dataclass

import fused
import run_dir
from quality_findings import NODE_SEPARATOR

REPORT = ".tdd/%s.out"
LEDGER = run_dir.ledger("", "%s")
PARAMS_OPEN = "["
PARAMS_CLOSE = "]"
DEVELOP = "develop"
SINCE_RANGE = "%s..HEAD"


@dataclass(frozen=True)
class SuiteCase:
    text: str
    suite: str
    case: str


def committed_since(n, wt, base):
    """The paths a commit since <base> changed, the ledger aside."""
    changed = fused.checked(DEVELOP, "git", "diff", "--name-only", SINCE_RANGE % base, cwd=wt).splitlines()
    return [path for path in changed if path != LEDGER % n]


def judged_removal(step_run):
    """The removal step's text naming only its proven cases; None, the leaf's commits dropped, with none proven."""
    proven = prove_removal(step_run) if only_case_file(step_run) else []
    if not proven:
        drop_leaf_commits(step_run.wt, step_run.values)
        return None
    return naming_only(step_run.step, proven)


def drop_leaf_commits(wt, values):
    fused.checked(DEVELOP, "git", "reset", "--hard", values["step_base"], cwd=wt)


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
