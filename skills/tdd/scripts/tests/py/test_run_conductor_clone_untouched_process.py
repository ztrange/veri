"""Cases for run-conductor.sh leaving the caller's checkout and the skill clone as they were, and for the skill copy the cases use."""
import os
import pathlib
import shutil
import subprocess

import pytest

from run_conductor_process_clone_support import (
    base_directories,
    caller_repository,
    git_as_veri,
    head_commit,
    load_run_conductor,
    skill_clone,
    tree_contents,
)
from run_conductor_process_support import (
    issue_body_fetch_answers_empty,  # noqa: F401
    state_label_clearing_answers_removed,  # noqa: F401
)


def loose_skill(source, destination):
    """Copy the files under a skills/tdd directory that git tracks or would track, as the work tree has them."""
    source, destination = pathlib.Path(source), pathlib.Path(destination)
    listed = subprocess.run(
        ["git", "-C", str(source), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output=True)
    if listed.returncode != 0:
        raise RuntimeError(f"skill copy: git ls-files failed in {source}: {listed.stderr.decode(errors='replace')}")
    for name in sorted(set(listed.stdout.decode().split("\0")) - {""}):
        origin = source / name
        if not os.path.lexists(origin):
            continue
        target = destination / name
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origin, target, follow_symlinks=False)
        except OSError as error:
            raise RuntimeError(f"skill copy: could not copy {origin} to {target}: {error}") from error


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's commit, and git status read in a real caller repository and the skill clone")
def test_cli_a_launch_leaves_git_status_porcelain_empty_in_the_callers_checkout_and_in_the_skill_clone_during_and_after_the_run(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_status", {"SKILL.md": "# the committed procedure\n"})
    caller = caller_repository(tmp_path, {"README": "target\n"})
    run = subprocess.run

    def status():
        return {name: run(["git", "-C", str(tree), "status", "--porcelain"], capture_output=True, text=True).stdout
                for name, tree in (("caller", caller), ("clone", skill))}

    during = []

    def claude_reads_both_statuses(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        during.append(status())
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_reads_both_statuses)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    clean = {"caller": "", "clone": ""}
    assert (code, during, status()) == (0, [clean], clean), stderr


@pytest.mark.process("real git clone, fetch and archive of a scratch skill clone whose origin has moved on, and git reading its HEAD, branch and status")
def test_cli_a_launch_leaves_the_skill_clones_head_branch_and_working_tree_unchanged_when_origin_has_moved_on_and_the_tree_has_an_uncommitted_edit(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_remote", {"SKILL.md": "# the committed procedure\n"},
                            directory="remote")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    with open(remote / "SKILL.md", "a") as landed:
        landed.write("# a commit that landed on the remote after the clone was cut\n")
    subprocess.run(git_as_veri(remote) + ["commit", "-q", "-am", "pulled"], check=True)
    with open(clone / "SKILL.md", "a") as edit:
        edit.write("# an uncommitted edit in the clone\n")
    run_conductor = load_run_conductor("run_conductor_clone", clone)
    caller = caller_repository(tmp_path, {"README": "target\n"})
    run = subprocess.run

    def state():
        git = ["git", "-C", str(clone)]
        def read(*args):
            return run(git + list(args), capture_output=True, text=True).stdout
        return (read("rev-parse", "HEAD"), read("symbolic-ref", "-q", "HEAD"), read("status", "--porcelain"),
                tree_contents(clone))

    def claude_returns(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_returns)
    before = state()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, state()) == (0, before), stderr


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's commit reached through a symlink, and a real caller repository holding the record")
def test_cli_a_run_through_a_symlink_to_the_skill_directory_from_another_working_directory_pins_snapshots_and_records_as_run_in_place(
        tmp_path, monkeypatch, run_cli):
    skill, _ = skill_clone(
        tmp_path, monkeypatch, "run_conductor_in_place", {"SKILL.md": "# the committed procedure\n"})
    tip = head_commit(skill)
    with open(skill / "SKILL.md", "a") as edit:
        edit.write("# uncommitted edit to the clone's SKILL.md\n")
    link = tmp_path / "link"
    link.symlink_to(skill)
    run_conductor = load_run_conductor("run_conductor_through_link", link)
    caller = caller_repository(tmp_path)
    run, seen = subprocess.run, []

    def claude_reads_its_record_and_base(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        bases = base_directories(kwargs.get("input"))
        record = caller / ".tdd" / "issue-4242-skill-commit"
        seen.append({"record": record.read_text().strip() if record.exists() else None,
                     "bases": len(bases),
                     "base_is_clone": bool(bases) and os.path.realpath(bases[0]) == os.path.realpath(skill),
                     "skill_md": (pathlib.Path(bases[0]) / "SKILL.md").read_bytes() if bases else None,
                     "names_tip": tip in kwargs.get("input").decode()})
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_reads_its_record_and_base)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, seen) == (0, [{"record": tip, "bases": 1, "base_is_clone": False,
                                 "skill_md": b"# the committed procedure\n", "names_tip": True}]), stderr


@pytest.mark.process("a real git work tree whose ls-files the skill copy reads")
def test_loose_skill_copies_tracked_and_untracked_unignored_files_under_skills_tdd_and_never_an_ignored_cache(tmp_path):
    repo = tmp_path / "src"
    skill = repo / "skills" / "tdd"
    (skill / "scripts" / "veri" / "__pycache__").mkdir(parents=True)
    (skill / "SKILL.md").write_text("skill\n")
    (repo / ".gitignore").write_text("__pycache__/\n")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "skill"], check=True)
    (skill / "untracked.txt").write_text("stray\n")
    (skill / "scripts" / "veri" / "__pycache__" / "mod.pyc").write_text("cache\n")

    destination = tmp_path / "dest"
    loose_skill(skill, destination)

    assert (destination / "SKILL.md").read_text() == "skill\n"
    assert (destination / "untracked.txt").read_text() == "stray\n"
    assert not (destination / "scripts" / "veri" / "__pycache__").exists()
