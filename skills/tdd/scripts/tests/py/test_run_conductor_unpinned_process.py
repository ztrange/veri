"""Cases for a run-conductor.sh launch with no origin HEAD or no resolvable skill commit: pinned to the remote's default or unpinned."""
import os
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_clone_support import (
    base_directories,
    caller_repository,
    claude_records_per_launch,
    clone_behind_origin,
    git_as_veri,
    head_commit,
    load_run_conductor,
    skill_clone,
    tree_contents,
)
from run_conductor_process_support import (
    fake_unresolvable,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    state_label_clearing_answers_removed,  # noqa: F401
)


def test_main_with_no_resolvable_commit_warns_writes_no_record_or_gitignore_launches_unpinned_from_the_unresolved_skill_directory_and_returns_2_when_its_skill_md_is_unreadable(
        tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    answers = {}
    for name in ("readable", "unreadable"):
        real = tmp_path / (name + "-skill")
        (real / "scripts" / "veri").mkdir(parents=True)
        (real / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
        if name == "readable":
            (real / "SKILL.md").write_text("# skill\n")
        else:
            (real / "SKILL.md").mkdir()
        link = tmp_path / (name + "-link")
        link.symlink_to(real)
        spec = importlib.util.spec_from_file_location(
            "run_conductor_" + name, str(link / "scripts" / "veri" / "run_conductor.py"))
        run_conductor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(run_conductor)
        cwd = tmp_path / name
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        launches = fake_unresolvable(monkeypatch)
        code = run_conductor.main(["4242"])
        captured = capfdbinary.readouterr()
        answers[name] = (code, captured.out, captured.err, launches,
                         sorted(str(p.relative_to(cwd)) for p in cwd.rglob("*")
                                if p.name in (".gitignore", "issue-4242-skill-commit")))
    warning = "run-conductor: no skill commit resolvable from '%s' — running unpinned\n"
    assert answers == {
        "readable": (0, b"", (warning % (tmp_path / "readable-link")).encode(),
                     [{"VERI_SKILL_UNPINNED": "1", "VERI_SKILL_COMMIT": None,
                       "VERI_SKILL_CLONE": None, "VERI_SKILL_REF": None}], []),
        "unreadable": (2, b"", (warning % (tmp_path / "unreadable-link")
                                + "run-conductor: cannot read '%s/SKILL.md'\n" % (tmp_path / "unreadable-link")).encode(),
                       [], []),
    }


def without_origin_head(clone):
    subprocess.run(["git", "-C", str(clone), "remote", "set-head", "origin", "-d"], check=True)
    subprocess.run(["git", "-C", str(clone), "config", "remote.origin.followRemoteHEAD", "never"], check=True)


def claude_records_its_base_trees_and_environments(monkeypatch):
    """Fake the launched claude; the returned list gains (base tree, environment) per launch."""
    return claude_records_per_launch(
        monkeypatch, lambda base, kwargs: (tree_contents(base), dict(kwargs.get("env") or os.environ)))


def test_cli_with_no_resolvable_skill_commit_the_run_proceeds_unpinned_from_the_skill_directory_itself_and_warns_on_stderr(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_loose", {"SKILL.md": "# the loose procedure\n"},
        directory="loose", commit=False)
    fake_unresolvable(monkeypatch)
    answer, seen = subprocess.run, []

    def claude_reads_its_base(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            seen.append(base_directories(kwargs.get("input")))
        return answer(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", claude_reads_its_base)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert len(seen) == 1 and len(seen[0]) == 1
    assert (code, os.path.realpath(seen[0][0]) == os.path.realpath(skill), "unpinned" in stderr.lower()) == (
        0, True, True), stderr


@pytest.mark.process("real git clone, fetch and archive of a scratch skill clone with no refs/remotes/origin/HEAD whose origin has moved on, tar materialising origin's tip, and a real caller repository holding the tdd branch that keeps the record")
def test_cli_with_no_origin_head_the_launch_pins_to_the_remotes_default_branch_tip_records_it_and_runs_pinned(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_no_head_remote",
                            {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the cut supervisor\n"},
                            directory="remote")
    clone = clone_behind_origin(tmp_path, remote, "scripts/supervise.sh")
    without_origin_head(clone)
    tip = head_commit(remote)
    run_conductor = load_run_conductor("run_conductor_no_head_clone", clone)
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    seen = claude_records_its_base_trees_and_environments(monkeypatch)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    record = caller / ".tdd" / "issue-4242-skill-commit"
    assert (code, record.read_text() if record.is_file() else None, [tree for tree, _ in seen],
            ["VERI_SKILL_UNPINNED" in env for _, env in seen]) == (0, tip + "\n", [tree_contents(remote)], [False]), stderr


@pytest.mark.process("real git clone and ls-remote of a scratch skill clone with no refs/remotes/origin/HEAD whose origin is on a detached HEAD, so it names no default branch")
def test_cli_with_no_origin_head_and_no_resolvable_remote_default_branch_the_launch_exits_2_naming_the_ref_and_never_runs_unpinned(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_no_default_remote",
                            {"SKILL.md": "# the committed procedure\n"}, directory="remote")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    without_origin_head(clone)
    subprocess.run(["git", "-C", str(remote), "checkout", "-q", "--detach"], check=True)
    subprocess.run(git_as_veri(remote) + ["commit", "-q", "--allow-empty", "-m", "on no branch"], check=True)
    run_conductor = load_run_conductor("run_conductor_no_default_clone", clone)
    caller = caller_repository(tmp_path)
    seen = claude_records_its_base_trees_and_environments(monkeypatch)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, "refs/remotes/origin/HEAD" in stderr, seen) == (2, True, []), stderr


@pytest.mark.process("real git clone and ls-remote of a scratch skill clone with no refs/remotes/origin/HEAD whose remote names a default branch the clone holds no ref for")
def test_cli_with_no_origin_head_and_the_remotes_named_default_branch_absent_locally_the_launch_exits_2_naming_the_ref_and_never_runs_unpinned(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_absent_default_remote",
                            {"SKILL.md": "# the committed procedure\n"}, directory="remote")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    default = subprocess.run(["git", "-C", str(remote), "symbolic-ref", "--short", "HEAD"],
                             check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "-C", str(remote), "branch", "-q", "side"], check=True)
    without_origin_head(clone)
    subprocess.run(["git", "-C", str(clone), "config", "remote.origin.fetch", "+refs/heads/side:refs/remotes/origin/side"], check=True)
    subprocess.run(["git", "-C", str(clone), "update-ref", "-d", "refs/remotes/origin/" + default], check=True)
    run_conductor = load_run_conductor("run_conductor_absent_default_clone", clone)
    caller = caller_repository(tmp_path)
    seen = claude_records_its_base_trees_and_environments(monkeypatch)
    monkeypatch.delenv("VERI_SKILL_UNPINNED", raising=False)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert (code, "refs/remotes/origin/HEAD" in stderr, seen) == (2, True, []), stderr
