"""A ratchet: test files that install their own fake on `subprocess` only shrink in number; new cases use fake_processes.

What counts as a local process fake is what a file DOES to the subprocess module, never what it names its function:
a call `setattr(<subprocess>, "run" | "Popen" | "check_output" | "check_call" | "call" | "getoutput" |
"getstatusoutput", <fake>)` (any receiver: `monkeypatch`, a `monkeypatch.context()` scope), where <subprocess> is the module
(`subprocess`) or a module's own reference to it (`status.subprocess`, `a.b.subprocess`); the same with a dotted string target
(`setattr("subprocess.run", <fake>)`, `setattr("status.subprocess.run", <fake>)`, an f-string `f"subprocess.{name}"`);
a setattr of `subprocess` whose attribute name is not a literal (a loop over names); `mock.patch` and `patch.object` of the
same targets; and a plain assignment `subprocess.run = <fake>`.
A fake that only replaces a module's OWN function (`update_veri.git`, `plan_reverify.git`, `status.run_captured`)
starts no process and is not a process fake: those files are not listed, however their fake is named. A function named
`fake_run` that no subprocess install uses does not count either. Not detected (a documented blind spot): an alias of the
module (`sp = subprocess`) and a `from subprocess import run` name patched on the importer. `conftest.py` holds the
fake_processes fixture itself and is the one file exempt.
"""
import pytest

from process_fake_detection import installs_a_subprocess_fake

# The test files (paths under tests/py, sorted, ONE per line) that still install their own fake on subprocess. Migrate a
# file to conftest's fake_processes (see its docstring) and delete its line: unit/test_shared_test_file_rules.py fails on
# a listed file that no longer installs one. Entries may be removed, NEVER added; it also fails on a file not listed that
# installs one: a new case answers its processes with fake_processes.answers(...), which matches a command line, records
# the call and fails an unexpected one loudly. One line per file keeps parallel migrations from conflicting. The reason says what the fake does, from the migration
# inventory; "not inventoried" marks a file found only once the audit counted installs rather than names.
# A file made by splitting a listed file (PRD 072) may be listed when the cases moved into it already did this.
FILES_WITH_A_LOCAL_PROCESS_FAKE = {
    "test_detach_leaf.py": "not inventoried",
    "test_event.py": "not inventoried",
    "test_issue_worktree_claimed_process.py": "8 cases put a fake in front of a real git (routed = subprocess.run / real_run passthrough)",
    "test_issue_worktree_origin_process.py": "8 cases put a fake in front of a real git (routed = subprocess.run / real_run passthrough)",
    "test_issue_worktree_routed_git_process.py": "8 cases put a fake in front of a real git (routed = subprocess.run / real_run passthrough)",
    "test_parallel_conductors.py": "git faked, the rest runs real; fake_processes has no passthrough and refuses Popen",
    "test_parallel_conductors_real_launch.py": "git faked, the rest runs real; fake_processes has no passthrough and refuses Popen",
    "test_run_conductor_claude_argv_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_claude_env_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_clone_untouched_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_fetch_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_leaf_tiers_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_needs_user_bail_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_outage_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_pid_claim_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_pid_release_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_pinned_tree_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_repin_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_run_tmpdir_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_skill_record_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_conductor_unpinned_process.py": "os and subprocess boundary, sleep recorded",
    "test_run_leaf_cli_env_process.py": "not inventoried",
    "test_run_leaf_exit_status_process.py": "not inventoried",
    "test_run_leaf_launch_env_process.py": "not inventoried",
    "test_run_leaf_process.py": "not inventoried",
    "test_run_leaf_prompt_process.py": "not inventoried",
    "test_run_leaf_stream_process.py": "not inventoried",
    "test_run_leaf_temp_files_process.py": "not inventoried",
    "test_skill_edit_step_author_attempts_process.py": "not inventoried",
    "test_solvable_issues_process.py": "one case (in_flight_2390) puts a recording fake in front of the real subprocess.run that starts a fake claude",
    "test_status_process.py": "worktree list faked, the rest real",
    "test_supervise_awake_clock_process.py": "not inventoried",
    "test_supervise_hard_timeout_process.py": "not inventoried",
    "test_supervise_heartbeat_process.py": "not inventoried",
    "test_supervise_killed_leaf_process.py": "not inventoried",
    "test_supervise_killed_retry_process.py": "not inventoried",
    "test_supervise_launch_process.py": "not inventoried",
    "test_supervise_leaf_model_process.py": "not inventoried",
    "test_supervise_lock_wait_process.py": "not inventoried",
    "test_supervise_numeric_settings_process.py": "not inventoried",
    "test_supervise_process.py": "not inventoried",
    "test_supervise_tool_idle_process.py": "not inventoried",
    "unit/test_dispatch.py": "not inventoried",
    "unit/test_dispatch_gh_retries.py": "not inventoried",
    "unit/test_dispatch_held_slots.py": "not inventoried",
    "unit/test_dispatch_issue_states.py": "not inventoried",
    "unit/test_dispatch_overlap_read_failures.py": "not inventoried",
    "unit/test_dispatch_queued_merges.py": "not inventoried",
    "unit/test_dispatch_run_outcomes.py": "not inventoried",
    "unit/test_event_journal.py": "not inventoried",
    "unit/test_parallel_conductors_context_budget.py": "git faked, the rest runs real; fake_processes has no passthrough and refuses Popen",
    "unit/test_parallel_conductors_report.py": "git faked, the rest runs real; fake_processes has no passthrough and refuses Popen",
    "unit/test_parallel_conductors_schedule.py": "git faked, the rest runs real; fake_processes has no passthrough and refuses Popen",
    "unit/test_report_cache.py": "3 cases answer gh and pass git through to a real process (real_run)",
}

EXEMPT = ("conftest.py",)


def _files_installing_a_local_process_fake(entries):
    found = []
    for entry in entries:
        relative = _relative(entry.path)
        if relative not in EXEMPT and installs_a_subprocess_fake(entry.nodes):
            found.append(relative)
    return sorted(found)


def _relative(path):
    parts = path.parts
    return "/".join(parts[parts.index("py") + 1:])


@pytest.mark.parametrize("source", [
    'monkeypatch.setattr(subprocess, "run", lambda *a, **k: None)',
    'monkeypatch.setattr(subprocess, "Popen", Spy)',
    'monkeypatch.setattr(status.subprocess, "run", fake)',
    'monkeypatch.setattr(a.b.subprocess, "check_output", fake)',
    'scope.setattr(module.subprocess, "call", fake)',
    'monkeypatch.setattr("subprocess.run", fake)',
    'monkeypatch.setattr("status.subprocess.run", fake)',
    'monkeypatch.setattr(f"subprocess.{name}", refuse)',
    'for name in names:\n    monkeypatch.setattr(subprocess, name, refuse)',
    'mock.patch("subprocess.run", fake)',
    'patch.object(subprocess, "run", fake)',
    'subprocess.run = fake',
    'def rename_me(): pass\nmonkeypatch.setattr(subprocess, "run", rename_me)',
])
def test_a_replacement_installed_on_subprocess_is_a_local_process_fake(source):
    assert installs_a_subprocess_fake(source)


@pytest.mark.parametrize("source", [
    'def fake_git(*args): return args\nmonkeypatch.setattr(update_veri, "git", fake_git)',
    'def fake_run(argv): return 0\nmonkeypatch.setattr(status, "run_captured", fake_run)',
    'monkeypatch.setattr(subprocess.Popen, "__init__", checked)',
    'monkeypatch.setattr(subprocess, "CompletedProcess", fake)',
    'monkeypatch.setattr("subprocess.PIPE", None)',
    'monkeypatch.setattr("update_veri.subprocess_note", fake)',
    'subprocess.run(["git", "status"])',
    'fake_processes.answers({"git": (0, "", "")})',
])
def test_a_fake_that_starts_no_subprocess_install_is_not_a_local_process_fake(source):
    assert not installs_a_subprocess_fake(source)


def test_the_list_is_sorted():
    paths = list(FILES_WITH_A_LOCAL_PROCESS_FAKE)

    assert paths == sorted(paths)
