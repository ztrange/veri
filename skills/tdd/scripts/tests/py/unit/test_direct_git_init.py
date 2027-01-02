"""A ratchet: test files running `git init` directly only shrink in number.

New cases build their scratch repository with `repo_builder.new_repo`, which copies a per-worker template instead of
running `git init` each time (#3931). repo_builder.py is exempt: it is the one that runs it.

"Directly" is lexical (#4813): a list or tuple literal whose first element is "git" and whose first element after it that
is neither an option nor an option's value (`-C <dir>`, `-c <key=value>`) is "init", or a call to a callable whose name
contains `git` with "init" as its first or second positional argument. A site that assembles its argv (`git + ["init"]`)
is outside the rule, and so is one that passes `--separate-git-dir`, a layout new_repo cannot make.
"""
import ast

# The test files (paths under tests/py, sorted, ONE per line) that still run git init directly. Migrate a file to
# repo_builder.new_repo and delete its line: unit/test_shared_test_file_rules.py fails on a listed file that no longer runs
# it. Entries may be removed, NEVER added; it also fails on a file not listed that runs it. One line per file keeps
# parallel migrations from conflicting. A bare repository comes from repo_builder.new_bare_repo.
# A file made by splitting a listed file (PRD 072) may be listed when the cases moved into it already did this.
FILES_RUNNING_GIT_INIT = (
    "test_grade_prose_process.py",
    "test_install_links_process.py",
    "test_issue_worktree_process.py",
    "test_mutation_parity_process.py",
    "test_parallel_conductors_real_launch.py",
    "test_preflight_process.py",
    "test_parallel_conductors.py",
    "test_preflight_branch_base_process.py",
    "test_queued_merge_process.py",
    "test_run_conductor_claude_env_process.py",
    "test_run_conductor_clone_untouched_process.py",
    "test_run_conductor_needs_user_bail_process.py",
    "test_run_conductor_pinned_scripts_process.py",
    "test_run_conductor_resume_process.py",
    "test_run_conductor_skill_record_process.py",
    "test_queued_merge_foreign_worktree_process.py",
    "test_queued_merge_join_process.py",
    "test_queued_merge_metrics_process.py",
    "test_run_conductor_process.py",
    "test_skill_leaf_env.py",
    "test_supervise_killed_retry_process.py",
    "test_supervise_lock_wait_process.py",
    "test_supervise_process.py",
    "test_supervise_real_kill_process.py",
    "test_supervise_records_dropped_process.py",
    "test_supervise_restore_process.py",
    "test_supervise_retry_prompt_process.py",
    "test_supervise_tool_idle_process.py",
    "test_supervise_verdict_retry_tree_process.py",
)

EXEMPT = ("repo_builder.py",)
TAKES_A_VALUE = ("-C", "-c")
NOT_MADE_BY_NEW_REPO = "--separate-git-dir"


def _subcommand(elements):
    """The first element of a git argv (after "git") that is neither an option nor an option's value, or None."""
    rest = iter(elements)
    for element in rest:
        if not (isinstance(element, ast.Constant) and isinstance(element.value, str)):
            return None
        if element.value in TAKES_A_VALUE:
            next(rest, None)
        elif not element.value.startswith("-"):
            return element.value
    return None


def _callee(call):
    return call.func.id if isinstance(call.func, ast.Name) else call.func.attr if isinstance(call.func, ast.Attribute) else ""


def _separates_the_git_dir(elements):
    return any(isinstance(e, ast.Constant) and e.value == NOT_MADE_BY_NEW_REPO for e in elements)


def _runs_git_init(node):
    if isinstance(node, (ast.List, ast.Tuple)):
        first = node.elts[0] if node.elts else None
        return (isinstance(first, ast.Constant) and first.value == "git"
                and _subcommand(node.elts[1:]) == "init" and not _separates_the_git_dir(node.elts))
    return (isinstance(node, ast.Call) and "git" in _callee(node)
            and any(isinstance(a, ast.Constant) and a.value == "init" for a in node.args[:2])
            and not _separates_the_git_dir(node.args))


def _files_running_git_init(entries):
    return sorted(path for path, entry in (("/".join(e.path.parts[e.path.parts.index("py") + 1:]), e) for e in entries)
                  if path not in EXEMPT and any(_runs_git_init(node) for node in entry.nodes))


def test_the_list_is_sorted():
    paths = list(FILES_RUNNING_GIT_INIT)

    assert paths == sorted(paths)
