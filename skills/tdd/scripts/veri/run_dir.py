"""Where a veri run lives on disk: the one module that spells the layout.

    <main>/.tdd/                      the main working tree's state: locks, role-*.state,
                                      status-last, report-cache.json, ...      main_file()
    <main>/.tdd/wt/                   every run's worktree                      worktrees()
    <main>/.tdd/wt/<n>/              the run of issue <n> (a git worktree)     worktree()
    <run>/.tdd/<name>                 a run's own state: events.jsonl, stop,
                                      restart-pending, pinned-scripts, ...      run_file()
    <run>/.tdd/issue-<n><suffix>      per-issue records: issue-<n>.md (the
                                      ledger), -spec.md, -skill-commit,
                                      -released, -timeout, ...                  issue_file(), ledger()

`<main>` is the repository's main working tree (main_tree()); `<run>` is any directory that
holds a `.tdd/`, normally a worktree() but also the main tree itself. Paths are str; nothing
here touches the disk except main_tree(), which asks git, reads `.git` files and raises NoMainTree when
they give no tree; main_tree_from_files() and worktree_root_from_files(), which read the disk and start no
process; and gitdir_of(), which reads a `.git` file.
"""
import os
import re
import subprocess


class NoMainTree(Exception):
    """No main working tree: not in a repository, git missing, the directory unusable, or a linked worktree whose
    git files name none."""


_RAISE = object()
REBASE_LEASE = "rebase-lease"
SPEC_SUFFIX = "-spec.md"
PREFLIGHT_SUFFIX = "-preflight"
STATE_DIR = ".tdd"
DOT_GIT = ".git"


def _no_main_tree(missing, message, cause=None):
    """`missing` when the caller gave one, else raises NoMainTree(message) from `cause`."""
    if missing is not _RAISE:
        return missing
    raise NoMainTree(message) from cause


def main_tree(cwd=None, *, missing=_RAISE):
    """The repository's main working tree, as a str.

    Asks git from `cwd` (default: the current directory). Where the checkout there has a `.git` file, answers
    as main_tree_from_files() does, symlinks resolved: a submodule or `--separate-git-dir` checkout is its own
    answer, and a linked worktree (of a plain clone, a submodule or a `--separate-git-dir` checkout) answers its
    main checkout. Elsewhere
    it answers the first `git worktree list --porcelain` entry (a plain clone and its subdirectories; a first line
    without the `worktree ` prefix is taken as the tree itself). Raises NoMainTree, or returns `missing` (any
    value, "" and None included) when the caller gave one, when git is missing or names no worktree, `cwd` is
    unusable, or a linked worktree's git files name no main working tree (such as a bare repository's, or one of a
    `--separate-git-dir` checkout outside that checkout, its git directory not named `.git`). An OSError other
    than FileNotFoundError from reading git's files passes through; never returns bytes."""
    try:
        answer = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=cwd, capture_output=True, text=True)
    except OSError as error:
        return _no_main_tree(missing, str(error), error)
    first = answer.stdout.split("\n", 1)[0]
    if answer.returncode or not first:
        return _no_main_tree(missing, f"git names no main working tree from {cwd or os.getcwd()}")
    tree = first.removeprefix("worktree ")
    if os.path.isfile(os.path.join(worktree_root_from_files(cwd), DOT_GIT)):
        try:
            return os.path.realpath(main_tree_from_files(cwd))
        except FileNotFoundError as error:
            return _no_main_tree(missing, str(error), error)
    return tree


def _first_upward(start, found):
    """The first directory from `start` (default: the current directory) up to the root that `found` accepts,
    else `start` itself; str, absolute."""
    start = os.getcwd() if start is None else start
    directory = os.path.abspath(start)
    while not found(directory):
        parent = os.path.dirname(directory)
        if parent == directory:
            return os.path.abspath(start)
        directory = parent
    return directory


def _core_setting(config, key):
    """The value the text of a git config file gives `core.<key>`, as git reads it: section and key in any case,
    the last setting winning, "true" for a key with no `=`; None when unset. Never raises."""
    found, section = None, ""
    for line in re.sub(r"(?m)^([^#;\n]*)\\\n", r"\1", config).split("\n"):
        header = re.match(r"\s*\[([^]]*)\]", line)
        if header:
            section, line = header.group(1).strip().lower(), line[header.end():]
        setting = re.fullmatch(rf'\s*{key}\s*(?:=\s*((?:"(?:\\"|[^"])*"|.)*?))?\s*(?:[#;].*)?', line, re.IGNORECASE)
        if section == "core" and setting:
            found = "true" if setting.group(1) is None else re.sub(r'\\([\\"])|"', r"\1", setting.group(1))
    return found


def _marks_bare(config):
    """Whether the text of a git config file sets `core.bare` to any spelling of a true boolean. Never raises."""
    value = _core_setting(config, "bare") or ""
    return bool(re.fullmatch(r"true|yes|on|[+-]?0*[1-9]\d*[kmg]?", value, re.IGNORECASE))


def gitdir_of(directory):
    """The git directory `directory`'s `.git` leads to: the one a `.git` file names, else the `.git` path itself,
    existing or not. str; OSError when the file cannot be read."""
    dotgit = os.path.join(directory, DOT_GIT)
    if not os.path.isfile(dotgit):
        return dotgit
    with open(dotgit) as f:
        return os.path.join(directory, f.read().strip().removeprefix("gitdir:").strip())


def _common_dir(gitdir, lost):
    """The common directory `gitdir`'s `commondir` leads to, as a str; FileNotFoundError opening with `lost`
    when it has none. Another OSError from reading it passes through."""
    pointer = os.path.join(gitdir, "commondir")
    try:
        with open(pointer) as f:
            return os.path.join(gitdir, f.read().strip())
    except FileNotFoundError as error:
        raise FileNotFoundError(f"{lost} no {pointer}") from error


def _config_texts(common):
    """The text of `common`'s `config.worktree` and `config`, in that order, each read as it is asked for and
    skipped when not a file. OSError when one cannot be read."""
    for name in ("config.worktree", "config"):
        config = os.path.join(common, name)
        if os.path.isfile(config):
            with open(config, errors="surrogateescape") as f:
                yield f.read()


def _linked_common_dir(directory, lost):
    """For `directory`, whose `.git` is a file: None when the gitdir holds `objects` (a submodule or
    `--separate-git-dir` checkout), else (common directory, its `core.worktree` or None) of the linked worktree.
    FileNotFoundError opening with `lost` when a linked gitdir has no `commondir` or the repository is bare;
    another OSError from reading git's files passes through."""
    gitdir = gitdir_of(directory)
    own = os.path.isdir(os.path.join(gitdir, "objects"))
    common = gitdir if own else _common_dir(gitdir, lost)
    if any(_marks_bare(text) for text in _config_texts(common)):
        raise FileNotFoundError(f"{lost} {common} is bare")
    if own:
        return None
    worktree = None
    for text in _config_texts(common):
        if worktree is None:
            worktree = _core_setting(text, "worktree")
    return common, worktree


def main_tree_from_files(start=None):
    """The main working tree of the checkout at or above `start` (default: the current directory), found by
    reading `.git` files, starting no process. Walks up to the first `.git` directory
    or file; none up to the root answers `start`.

    A plain clone, submodule or `--separate-git-dir` checkout is its own answer. A linked worktree's is the checkout
    `core.worktree` names, else the nearest directory above leading to the common directory, else `.git`'s parent.
    Raises FileNotFoundError when none of these gives it, and as _linked_common_dir does."""
    directory = _first_upward(start, lambda d: os.path.isdir(os.path.join(d, DOT_GIT))
                              or os.path.isfile(os.path.join(d, DOT_GIT)))
    if not os.path.isfile(os.path.join(directory, DOT_GIT)):
        return directory
    lost = f"{directory}: its main working tree cannot be found,"
    linked = _linked_common_dir(directory, lost)
    if linked is None:
        return directory
    common, worktree = linked

    def leads_to_common(candidate):
        return os.path.realpath(gitdir_of(candidate)) == os.path.realpath(common)

    def readably_leads_to_common(candidate):
        try:
            return leads_to_common(candidate)
        except UnicodeDecodeError:
            return False

    if worktree:
        checkout = os.path.normpath(os.path.join(common, worktree))
        if not leads_to_common(checkout):
            raise FileNotFoundError(f"{lost} {checkout} is not its checkout")
        return checkout
    above = _first_upward(directory, readably_leads_to_common)
    if leads_to_common(above):
        return above
    common = os.path.normpath(common)
    if os.path.basename(common) != DOT_GIT:
        raise FileNotFoundError(f"{lost} no checkout above it leads to {common}")
    return os.path.dirname(common)


def worktree_root_from_files(start=None):
    """The working tree holding `start` (default: the current directory), a linked worktree's own root included,
    found by walking up to the first `.git` (directory or file), starting no process; no `.git` up to the root
    answers `start` itself. str, never raises."""
    return _first_upward(start, lambda d: os.path.exists(os.path.join(d, DOT_GIT)))


def main_file(main, name):
    """`<main>/.tdd/<name>`: a file of the main working tree's own state. str, never raises."""
    return os.path.join(main, STATE_DIR, name)


def worktrees(main):
    """`<main>/.tdd/wt`: the directory holding every run's worktree. str, never raises."""
    return main_file(main, "wt")


def worktree(main, issue):
    """`<main>/.tdd/wt/<issue>`: the run of an issue (int or str). str, never raises."""
    return os.path.join(worktrees(main), str(issue))


def branch_issue(name):
    """The issue a run's branch `tdd/<n>-<slug>` names, as a str, or None for any other branch name. Never raises."""
    found = re.fullmatch(r"tdd/(\d+)-.+", name or "")
    return found.group(1) if found else None


def main_of_worktree(run):
    """The main working tree a run directory sits under, read from the layout alone
    (`<main>/.tdd/wt/<n>` gives `<main>`), or None for any other directory. str, never raises."""
    wt = os.path.dirname(os.path.normpath(run))
    state = os.path.dirname(wt)
    if os.path.basename(wt) == "wt" and os.path.basename(state) == STATE_DIR:
        return os.path.dirname(state)
    return None


def run_file(run, name):
    """The path of `name` inside `run`'s .tdd/ directory. str, never raises."""
    return os.path.join(run, STATE_DIR, name)


def issue_file(run, issue, suffix=""):
    """`<run>/.tdd/issue-<issue><suffix>`; the suffix carries its own dash or extension. str, never raises."""
    return run_file(run, f"issue-{issue}{suffix}")


def ledger(run, issue):
    """`<run>/.tdd/issue-<issue>.md`: the run's committed ledger. str, never raises."""
    return issue_file(run, issue, ".md")


def refactor_owed(run, issue):
    """`<run>/.tdd/issue-<issue>-refactor-owed.md`: the run's owed refactors. str, never raises."""
    return issue_file(run, issue, "-refactor-owed.md")


def spec(run, issue):
    """`<run>/.tdd/issue-<issue>-spec.md`: the run's copy of the issue spec. str, never raises."""
    return issue_file(run, issue, SPEC_SUFFIX)
