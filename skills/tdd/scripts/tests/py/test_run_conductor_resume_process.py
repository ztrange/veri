"""Cases for what a resumed run-conductor.sh launch keeps of its recorded pins and what VERI_NEW_SKILL=1 re-pins."""
import importlib
import shutil
import subprocess

import pytest

from run_conductor_process_clone_support import (
    caller_repository,
    claude_records_its_base_trees,
    claude_records_per_launch,
    commit_appended_line,
    git_as_veri,
    head_commit,
    load_run_conductor,
    repin_commits,
    skill_clone,
    tree_contents,
)
from run_conductor_process_support import (
    fake_pin,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def test_main_on_a_resume_with_a_different_baseline_full_tier_leaves_the_pinned_baseline_full_tier_file_unchanged_3436(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    monkeypatch.setenv("VERI_BASELINE_FULL_TIER", "run")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text(commit + "\n")
    pin = tmp_path / ".tdd" / "issue-4242-baseline-full-tier"
    pin.write_text("reuse\n")
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert pin.read_text() == "reuse\n"


def test_main_on_a_resume_with_veri_new_skill_1_re_pins_the_skip_verify_file_from_veri_skip_verify_replacing_the_old_list(
        tmp_path, monkeypatch, capfdbinary, events):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "1")
    monkeypatch.setenv("VERI_SKIP_VERIFY", "refactor")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    events.refuse_event_sh()
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text("2222222\n")
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    skip.write_text("")
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    assert skip.read_text() == "refactor\n"


def test_main_on_a_resume_with_refactor_pinned_and_skip_verify_unset_leaves_the_pin_reading_refactor_3934(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    monkeypatch.delenv("VERI_SKIP_VERIFY", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text(commit + "\n")
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    skip.write_text("refactor\n")
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert skip.read_text() == "refactor\n"


def test_main_on_a_resume_with_an_empty_pin_and_skip_verify_refactor_leaves_the_pin_empty_3934(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    monkeypatch.setenv("VERI_SKIP_VERIFY", "refactor")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text(commit + "\n")
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    skip.write_text("")
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert skip.read_text() == ""


def test_main_on_a_resume_with_a_bad_skip_verify_refuses_nothing_about_it_and_leaves_the_pinned_skip_verify_file_alone(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    monkeypatch.setenv("VERI_SKIP_VERIFY", "plan")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text(commit + "\n")
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    skip.write_text("refactor\n")
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])

    stderr = capfdbinary.readouterr().err.decode()
    assert ("VERI_SKIP_VERIFY" in stderr, skip.read_text()) == (False, "refactor\n"), stderr


def claude_records_its_base_trees_and_prompts(monkeypatch):
    """Fake the launched claude; the returned list gains (base tree, prompt) per launch."""
    def tree_and_prompt(base, kwargs):
        stdin = kwargs.get("input")
        return tree_contents(base), stdin.decode() if isinstance(stdin, bytes) else stdin

    return claude_records_per_launch(monkeypatch, tree_and_prompt)


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's current commit, and the real event.sh appending the skill-repin event in a real caller repository")
def test_cli_a_resume_with_veri_new_skill_1_is_re_pinned_to_the_clones_current_commit_and_logs_a_skill_repin_event(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_repin",
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the recorded supervisor\n"})
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    seen = claude_records_its_base_trees(monkeypatch)

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    (skill / "scripts" / "supervise.sh").write_text("#!/bin/sh\necho the pulled supervisor\n")
    subprocess.run(git_as_veri(skill) + ["commit", "-q", "-am", "a commit the operator asks the run to take"], check=True)
    current = head_commit(skill)
    taken = tree_contents(skill)
    resumed_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    repins = repin_commits(caller / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl")
    assert len(seen) == 2
    assert (first_code, resumed_code, seen[1] == taken, (caller / ".tdd" / "issue-4242-skill-commit").read_text(),
            repins) == (0, 0, True, current + "\n", [current])


@pytest.mark.process("real git clone, fetch and archive of a scratch skill clone whose origin moves between two launches, tar materialising the recorded commit, and a real caller repository holding the tdd branch that keeps the record")
def test_cli_a_resumed_run_keeps_its_recorded_pin_when_origin_default_has_moved_since_the_first_launch(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_pin_remote",
                            {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the first supervisor\n"},
                            directory="remote")
    first = head_commit(remote)
    recorded = tree_contents(remote)
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    run_conductor = load_run_conductor("run_conductor_pin_clone", clone)
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    seen = claude_records_its_base_trees_and_prompts(monkeypatch)

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    commit_appended_line(remote, "scripts/supervise.sh", "a commit that landed on the remote after the run started")
    moved = head_commit(remote)
    resumed_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "0"})

    assert moved != first and len(seen) == 2
    resumed_tree, resumed_prompt = seen[1]
    assert (first_code, resumed_code, resumed_tree == recorded, first in resumed_prompt, moved in resumed_prompt) == (
        0, 0, True, True, False), stderr


@pytest.mark.process("real git clone, fetch and archive of a scratch skill clone whose origin and own HEAD have both moved on, tar materialising origin's tip, and the real event.sh appending the skill-repin event in a real caller repository")
def test_cli_a_resume_with_veri_new_skill_1_re_pins_to_origin_default_as_just_fetched_not_to_the_clones_head(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_repin_tip_remote",
                            {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the cut supervisor\n"},
                            directory="remote")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    run_conductor = load_run_conductor("run_conductor_repin_tip_clone", clone)
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    seen = claude_records_its_base_trees_and_prompts(monkeypatch)

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    commit_appended_line(remote, "scripts/supervise.sh", "a commit that landed on the remote after the run started")
    tip = head_commit(remote)
    tip_tree = tree_contents(remote)
    commit_appended_line(clone, "scripts/supervise.sh", "a commit of the clone's own that origin never saw")
    clone_head = head_commit(clone)
    resumed_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    assert tip != clone_head and len(seen) == 2
    resumed_tree, resumed_prompt = seen[1]
    assert (first_code, resumed_code, resumed_tree == tip_tree, tip in resumed_prompt, clone_head in resumed_prompt,
            (caller / ".tdd" / "issue-4242-skill-commit").read_text()) == (0, 0, True, True, False, tip + "\n"), stderr


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's current commit, a recorded commit the clone cannot resolve, and the real event.sh appending the skill-repin event in a real caller repository")
def test_cli_an_unresolvable_recorded_skill_commit_refuses_with_exit_2_unless_veri_new_skill_1_which_re_pins_and_logs_a_skill_repin_event(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_unresolvable",
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the supervisor\n"})
    head = head_commit(skill)
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    subprocess.run(["git", "init", "-q", str(foreign)], check=True)
    subprocess.run(git_as_veri(foreign) + ["commit", "-q", "--allow-empty", "-m", "elsewhere"], check=True)
    missing = head_commit(foreign)
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    seen = claude_records_its_base_trees(monkeypatch)
    record = caller / ".tdd" / "issue-4242-skill-commit"

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    record.write_text(missing + "\n")
    refused_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "0"})
    launched_when_refused = len(seen)
    record.write_text(missing + "\n")
    repinned_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    repins = repin_commits(caller / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl")
    assert (first_code, refused_code, launched_when_refused, repinned_code, len(seen), record.read_text(),
            repins) == (0, 2, 1, 0, 2, head + "\n", [head]), stderr


def launched_once_then_moved_on(tmp_path, monkeypatch, run_cli, module_name):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, module_name,
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the recorded supervisor\n"})
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    claude_records_its_base_trees(monkeypatch)

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    commit_appended_line(skill, "SKILL.md", "a commit the operator asks the run to take")
    current = head_commit(skill)
    return run_conductor, caller, first_code, current


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's current commit, and the real event.sh appending the skill-repin event in a real caller repository")
def test_cli_the_skill_repin_event_lands_in_the_run_worktrees_events_jsonl_never_the_callers(
        tmp_path, monkeypatch, run_cli):
    run_conductor, caller, first_code, current = launched_once_then_moved_on(tmp_path, monkeypatch, run_cli, "run_conductor_repin_log")
    (caller / ".tdd" / "wt" / "4242").mkdir(parents=True, exist_ok=True)
    resumed_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    assert (first_code, resumed_code, repin_commits(caller / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"),
            repin_commits(caller / ".tdd" / "events.jsonl")) == (0, 0, [current], []), stderr


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's current commit, and the real event.sh appending the skill-repin event in a real caller repository")
def test_cli_a_veri_new_skill_1_re_pin_that_runs_before_the_run_worktree_exists_writes_its_skill_repin_event_to_the_run_worktrees_events_jsonl_and_never_to_the_callers(
        tmp_path, monkeypatch, run_cli):
    run_conductor, caller, first_code, current = launched_once_then_moved_on(tmp_path, monkeypatch, run_cli, "run_conductor_repin_before_worktree")
    shutil.rmtree(caller / ".tdd" / "wt" / "4242", ignore_errors=True)
    worktree_existed = (caller / ".tdd" / "wt" / "4242").exists()
    resumed_code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "1"})

    assert (first_code, worktree_existed, resumed_code,
            repin_commits(caller / ".tdd" / "wt" / "4242" / ".tdd" / "events.jsonl"),
            repin_commits(caller / ".tdd" / "events.jsonl")) == (0, False, 0, [current], []), stderr
