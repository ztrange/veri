"""A ratchet: test files writing their own `#!/bin/sh` stub script only shrink in number; new cases use stub_script.

What counts is a string literal that starts `#!/bin/sh` anywhere in the file, read with `ast` (the leading piece of an
f-string included), never a mention in a comment. `stub_script.py` holds the one header and is exempt.
"""
import pytest

from stub_script import holds_an_inline_stub

# The test files (paths under tests/py, sorted, ONE per line) that still hold a string literal starting `#!/bin/sh`.
# Migrate a file's stubs to stub_script.write_stub(path, body) and delete its line: unit/test_shared_test_file_rules.py
# fails on a listed file that no longer holds one. Entries may be removed, NEVER added; it also fails on a file not
# listed that holds one. One line per file keeps parallel migrations from conflicting.
# A file made by splitting a listed file (PRD 072) may be listed when the cases moved into it already did this.
FILES_WITH_AN_INLINE_STUB = {
    "test_grade_prose_process.py": "inline stubs, not yet on write_stub",
    "test_install_links_process.py": "inline stubs, not yet on write_stub",
    "test_issue_worktree_process.py": "inline stubs, not yet on write_stub",
    "test_issue_worktree_routed_git_process.py": "inline stubs, not yet on write_stub",
    "test_mutation_parity_module_bash_process.py": "inline stubs, not yet on write_stub",
    "test_mutation_parity_module_pytest_process.py": "inline stubs, not yet on write_stub",
    "test_mutation_parity_process.py": "inline stubs, not yet on write_stub",
    "test_no_product_caller_process.py": "inline stubs, not yet on write_stub",
    "test_parallel_conductors_real_launch.py": "inline stubs, not yet on write_stub",
    "test_pinned_scripts_process.py": "inline stubs, not yet on write_stub",
    "test_queued_merge_foreign_worktree_process.py": "inline stubs, not yet on write_stub",
    "test_queued_merge_join_process.py": "inline stubs, not yet on write_stub",
    "test_queued_merge_lease_push_process.py": "inline stubs, not yet on write_stub",
    "test_queued_merge_ledger_closes_process.py": "inline stubs, not yet on write_stub",
    "test_queued_merge_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_claude_argv_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_leaf_tiers_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_pid_claim_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_pid_release_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_pinned_scripts_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_pinned_tree_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_preflight_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_resume_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_run_tmpdir_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_skill_record_process.py": "inline stubs, not yet on write_stub",
    "test_run_conductor_unpinned_process.py": "inline stubs, not yet on write_stub",
    "test_run_leaf_cli_env_process.py": "inline stubs, not yet on write_stub",
    "test_run_leaf_launch_env_process.py": "inline stubs, not yet on write_stub",
    "test_run_leaf_process.py": "inline stubs, not yet on write_stub",
    "test_run_leaf_temp_files_process.py": "inline stubs, not yet on write_stub",
    "test_shims_process.py": "inline stubs, not yet on write_stub",
    "test_skill_edit_step_process.py": "inline stubs, not yet on write_stub",
    "test_skill_edit_step_trace_leaf_process.py": "inline stubs, not yet on write_stub",
    "test_skill_leaf_env.py": "inline stubs, not yet on write_stub",
    "test_stop_run_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_awake_clock_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_develop_green_gate_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_killed_leaf_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_killed_retry_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_lock_wait_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_real_kill_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_retry_prompt_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_tool_idle_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_usage_skill_commit_process.py": "inline stubs, not yet on write_stub",
    "test_supervise_verdict_retry_tree_process.py": "inline stubs, not yet on write_stub",
    "test_venv_python.py": "inline stubs, not yet on write_stub",
    "test_verify_diff_base_process.py": "inline stubs, not yet on write_stub",
    "test_verify_diff_deleted_cases_process.py": "inline stubs, not yet on write_stub",
    "test_verify_diff_renamed_cases_process.py": "inline stubs, not yet on write_stub",
    "test_verify_leaf_attempts_process.py": "inline stubs, not yet on write_stub",
    "test_verify_mutation_record_process.py": "inline stubs, not yet on write_stub",
    "test_verify_process.py": "inline stubs, not yet on write_stub",
    "test_verify_rebase_process.py": "inline stubs, not yet on write_stub",
    "test_verify_red_gate_process.py": "inline stubs, not yet on write_stub",
    "test_verify_tree_change_process.py": "inline stubs, not yet on write_stub",
    "test_verify_unreadable_file_process.py": "inline stubs, not yet on write_stub",
    "unit/test_affected_suites.py": "inline stubs, not yet on write_stub",
    "unit/test_comment.py": "inline stubs, not yet on write_stub",
    "unit/test_issue_worktree.py": "inline stubs, not yet on write_stub",
    "unit/test_launch_floor.py": "inline stubs, not yet on write_stub",
    "unit/test_missing_argument_cli.py": "inline stubs, not yet on write_stub",
    "unit/test_prompt_test_tiers.py": "inline stubs, not yet on write_stub",
    "unit/test_shims.py": "inline stubs, not yet on write_stub",
    "unit/test_skill_reference_usage.py": "inline stubs, not yet on write_stub",
    "unit/test_unreachable.py": "inline stubs, not yet on write_stub",
}

EXEMPT = ("stub_script.py",)


def _files_holding_an_inline_stub(entries):
    return sorted(path for path, entry in (
        ("/".join(entry.path.parts[entry.path.parts.index("py") + 1:]), entry) for entry in entries)
        if path not in EXEMPT and holds_an_inline_stub(entry.nodes))


def test_the_list_is_sorted():
    paths = list(FILES_WITH_AN_INLINE_STUB)

    assert paths == sorted(paths)


@pytest.mark.parametrize("source, holds", [
    ('STUB = "#!/bin/sh\\nexit 0\\n"\n', True),
    ('def f(p):\n    p.write_text(f"#!/bin/sh\\necho {p}\\n")\n', True),
    ('# a stub starts "#!/bin/sh"\nX = 1\n', False),
    ('X = "a #!/bin/sh in the middle"\n', False),
    ('X = "#!/usr/bin/env bash\\n"\n', False),
], ids=["literal", "f-string", "comment", "mid-string", "bash"])
def test_4052_a_string_literal_starting_the_sh_header_counts_and_a_comment_or_another_header_does_not(source, holds):
    assert holds_an_inline_stub(source) is holds
