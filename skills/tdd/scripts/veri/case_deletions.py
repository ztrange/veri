"""The diff step's search for test cases it deleted, or renamed and changed."""
import re
import subprocess
import sys
from typing import NamedTuple

import case_history
import entry
import git
import leaf_tree_guard
import ledger
import renamed_case
import run_dir
import tests_frozen_rerecord
from case_reader import is_js_test_file, is_test_file, unescaped
from js_tests import CALL

_HEAD = "HEAD"
CASE_ID = "%s::%s"


def case_pattern(name):
    case_patterns = (
        ("_test.go", r"^func[ \t]+(Test\w+)"),
    )
    js_case_pattern = r"^[ \t]*" + CALL + r"([\"'`])((?:\\.|.)+?)\1"
    py_case_pattern = r"^[ \t]*(?:async[ \t]+)?def[ \t]+(test_\w+)"
    for suffix, pattern in case_patterns:
        if name.endswith(suffix):
            return pattern
    if is_js_test_file(name):
        return js_case_pattern
    if name.startswith("test_") and name.endswith(".py"):
        return py_case_pattern
    return None


def listed_test_files(sha):
    """{path: blob id} of the test files at `sha`, None when it cannot be listed."""
    listed = leaf_tree_guard.git("ls-tree", "-r", "-z", sha)
    if listed.returncode != 0:
        return None
    blobs = {}
    for entry_line in filter(None, listed.stdout.decode(errors="surrogateescape").split("\0")):
        about, path = entry_line.split("\t", 1)
        if case_pattern(path.rsplit("/", 1)[-1]):
            blobs[path] = about.split()[2]
    return blobs


def read_blobs(ids):
    """{blob id: text} from one batched read, None when one of them cannot be read."""
    try:
        done = git.git("cat-file", "--batch", input="".join(i + "\n" for i in ids).encode(),
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return None
    texts, at = {}, 0
    for blob in ids:
        end = done.stdout.find(b"\n", at)
        header = done.stdout[at:end].split()
        if len(header) != 3:
            return None
        size = int(header[2])
        texts[blob] = done.stdout[end + 1:end + 1 + size].decode()
        at = end + size + 2
    return texts


def cases_in(blobs, texts):
    return {(path, unescaped(found.group(found.lastindex)))
            for path, blob in blobs.items()
            for found in re.finditer(case_pattern(path.rsplit("/", 1)[-1]), texts[blob], re.M)}


def cases_at_commit(sha):
    blobs = listed_test_files(sha)
    if blobs is None:
        return None
    texts = read_blobs(set(blobs.values()))
    return None if texts is None else cases_in(blobs, texts)


def surround_commits():
    """The own commits of the Surround steps after the ledger's last ticked ⟦retire-pins⟧ step."""
    issue = tests_frozen_rerecord.issue()
    surrounds = []
    for item in ledger.items_at(_HEAD, run_dir.ledger(".", issue)):
        box, step = item.groups()
        if box != " " and ledger.has_kind(step, ledger.RETIRE_PINS_MARK):
            surrounds.clear()
        elif "surround" in ledger.listed_phases(step):
            surrounds.append(step)
    for step in surrounds:
        yield from case_history.step_commits(step, issue)


def surround_added():
    """The (path, case) pairs the Surround commits added."""
    added = set()
    for sha in surround_commits():
        added |= cases_at_commit(sha) - cases_at_commit(sha + "^")
    return added


def paths_listed(*command):
    out = leaf_tree_guard.git(*command).stdout.decode(errors="surrogateescape")
    return set(filter(None, out.split("\0")))


def surround_added_test_files():
    """The test files the Surround commits added that are still at HEAD."""
    added = set()
    for sha in surround_commits():
        added |= paths_listed("diff-tree", "-r", "-z", "--name-only", "--diff-filter=A",
                              sha + "^", sha)
    held = paths_listed("ls-tree", "-r", "-z", "--name-only", _HEAD)
    return {path for path in added & held if is_test_file(path.rsplit("/", 1)[-1])}


class RenameSearch(NamedTuple):
    step_base: str
    taken: set
    tip: str


def deleted_cases(branch_base, step_base, tip=_HEAD):
    trees = [listed_test_files(sha) for sha in (branch_base, step_base, tip)]
    if None in trees:
        return None
    texts = read_blobs({blob for tree in trees for blob in tree.values()})
    if texts is None:
        return None
    before, middle, after = (cases_in(tree, texts) for tree in trees)
    kept = {case for _, case in after}
    taken = {other for _, other in middle}
    _, old, new = trees
    return sorted(case for case in sorted(middle - before)
                  if case[1] not in kept
                  and renamed_case.renamed_to(case[1], texts[old[case[0]]], texts.get(new.get(case[0]), ""),
                                              taken) is None)


def texts_across(path, search):
    """<path>'s texts at search.step_base and at search.tip."""
    return tuple(leaf_tree_guard.git("show", "%s:%s" % (sha, path)).stdout.decode()
                 for sha in (search.step_base, search.tip))


def changed_rename(case, search):
    path, name = case
    return renamed_case.renamed_and_changed_to(name, *texts_across(path, search), search.taken)


def same_body_renames(cases, new_paths, before, step_base):
    """The (path, new name) pairs of <cases> that HEAD holds, in one of <new_paths>, under a name that file did not
    have in <before>, body unchanged."""
    searches = {target: RenameSearch(step_base, {name for path, name in before if path == target}, _HEAD)
                for target in new_paths}
    found = []
    for path, name in sorted(cases):
        for target, search in sorted(searches.items()):
            other = renamed_case.renamed_to(name, texts_across(path, search)[0], texts_across(target, search)[1],
                                            search.taken)
            if other:
                found.append((target, other))
    return found


def not_moved(cases, arrivals, step_base):
    """The (path, name) pairs of <cases> with no arrival of their own: one of <arrivals>, its name and text at HEAD
    those the case had at <step_base>."""
    def named_text(sha, case):
        path, name = case
        source = leaf_tree_guard.git("show", "%s:%s" % (sha, path)).stdout.decode()
        return name, renamed_case.case_texts(source).get(name)

    spare = [named_text(_HEAD, case) for case in arrivals]
    lost = []
    for case in sorted(cases):
        had = named_text(step_base, case)
        if had in spare:
            spare.remove(had)
        else:
            lost.append(case)
    return lost


def diff_gate(words, options, usage):
    """The exit code when the diff step deleted or renamed-and-changed an earlier test case, else None."""
    if leaf_tree_guard.git("rev-parse", "--git-dir").returncode:
        return None
    tip = _HEAD
    if options["--supersede-base"]:
        tip = leaf_tree_guard.in_temp_index("write-tree")
    if options["--frozen-edit"]:
        tip = options["--frozen-edit"]
    branch, step_base = options["--branch-base"], words[2]
    deleted = deleted_cases(branch, step_base, tip)
    if deleted is None:
        return entry.refuse("verify: cannot read the test files at %s, %s or HEAD" % (branch, step_base), usage=usage)
    if ledger.has_kind(options["--step"], ledger.RETIRE_PINS_MARK):
        deleted = sorted(set(deleted) - surround_added())
    if deleted:
        search = RenameSearch(step_base, {other for _, other in cases_at_commit(step_base)}, tip)
        changed = [(case, changed_rename(case, search)) for case in deleted]
        pairs = [(case, other) for case, other in changed if other]
        if pairs:
            entry.write(sys.stdout, "step renamed and changed test cases, so the step must be split: "
                   + ", ".join("%s -> %s" % (CASE_ID % case, other) for case, other in pairs))
            return 1
        entry.write(sys.stdout, "step deleted test cases an earlier step added: "
               + ", ".join(CASE_ID % case for case in deleted))
        return 1
    return None
