"""Cases for the veri-run-<n> directory run-conductor.sh hands the conductor as its TMPDIR, records and removes."""
import importlib
import os
import pathlib
import shutil
import signal
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (
    fake_claude_exiting,
    fake_unresolvable,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)
from stub_script import write_stub


@pytest.mark.tree_audit("copies the veri and lib directories into a scratch clone")
@pytest.mark.process("a real run_conductor.main and real git check-ignore over a real skill clone and a clean caller repository, with a stub claude")
def test_a_first_run_leaves_the_launch_log_the_tmpdir_record_and_the_worktrees_ignored_by_git_issue_2798(tmp_path):
    clone = tmp_path / "clone"
    for part in ("veri", "lib"):
        shutil.copytree(SCRIPTS / part, clone / "skills" / "tdd" / "scripts" / part,
                        ignore=shutil.ignore_patterns("__pycache__"))
    (clone / "skills" / "tdd" / "SKILL.md").write_text("procedure\n")
    git_env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t")

    def commit_all(directory):
        for argv in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--allow-empty", "-m", "seed"]):
            subprocess.run(["git", "-C", str(directory)] + argv, check=True, env=git_env)

    commit_all(clone)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "README").write_text("hello\n")
    commit_all(repo)
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "conductor-2798.log").write_text("launch line output\n")
    stub = tmp_path / "stub-claude"
    write_stub(stub, "exit 0\n")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    veri = clone / "skills" / "tdd" / "scripts" / "veri"

    subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, %r); import run_conductor; sys.exit(run_conductor.main(['2798']))" % str(veri)],
        cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=20,
        env={"VERI_HOME": os.environ["VERI_HOME"],
             "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin", "VERI_BASH_MAJOR": "5",
             "VERI_MIN_FREE_GB": "0", "VERI_TOOL_WAIT": "0", "PYTHONDONTWRITEBYTECODE": "1",
             "CLAUDE_BIN": str(stub), "TMPDIR": str(scratch)})

    paths = [".tdd/conductor-2798.log", ".tdd/issue-2798-tmpdir-skill-commit", ".tdd/wt/"]
    ignored = subprocess.run(["git", "-C", str(repo), "check-ignore"] + paths,
                             capture_output=True, text=True).stdout.split()

    assert ignored == paths


def test_cli_a_launch_hands_the_conductor_a_fresh_veri_run_n_directory_inside_the_inherited_tmpdir_and_records_it_with_the_launchers_pid_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, seen = subprocess.run, []

    def reporting(args, *rest, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            seen.append(kwargs["env"]["TMPDIR"])
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", reporting)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    handed = pathlib.Path(seen[0]) if seen else None
    recorded = "".join(f.read_text() for f in sorted((cwd / ".tdd").glob("*")) if f.is_file())
    assert (code, handed is not None and handed.parent == scratch and handed.name.startswith("veri-run-4242-"),
            handed is not None and str(handed) in recorded and str(os.getpid()) in recorded) == (0, True, True)


@pytest.mark.parametrize("conductor_code", [0, 1])
def test_cli_a_folder_the_conductor_leaks_into_its_tmpdir_is_gone_from_the_inherited_tmpdir_when_it_exits_and_the_launchers_code_is_the_conductors_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli, conductor_code):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, conductor_code, 0)
    answer = subprocess.run

    def leaking(args, *rest, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            (pathlib.Path(kwargs["env"]["TMPDIR"]) / "cdk.outAbC123").mkdir()
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", leaking)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, sorted(p.name for p in scratch.iterdir())) == (conductor_code, [])


def test_cli_a_folder_the_conductor_leaks_into_its_tmpdir_is_gone_from_the_inherited_tmpdir_when_the_launcher_is_sent_sigterm_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run

    def leaking_then_terminated(args, *rest, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            (pathlib.Path(kwargs["env"]["TMPDIR"]) / "cdk.outAbC123").mkdir()
            os.kill(os.getpid(), signal.SIGTERM)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", leaking_then_terminated)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, sorted(p.name for p in scratch.iterdir())) == (128 + signal.SIGTERM, [])


@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGHUP])
def test_cli_a_folder_the_conductor_leaks_into_its_tmpdir_is_gone_from_the_inherited_tmpdir_when_the_launcher_is_sent_sigint_or_sighup_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli, sig):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer = subprocess.run

    def leaking_then_signalled(args, *rest, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            (pathlib.Path(kwargs["env"]["TMPDIR"]) / "cdk.outAbC123").mkdir()
            os.kill(os.getpid(), sig)
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", leaking_then_signalled)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    run_cli(run_conductor, ["4242"], cwd=cwd)

    assert sorted(p.name for p in scratch.iterdir()) == []


def test_cli_a_launch_whose_run_has_no_tdd_directory_yet_still_records_the_veri_run_n_directory_and_the_launchers_pid_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    answer, seen = subprocess.run, []

    def reporting(args, *rest, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            seen.append(kwargs["env"]["TMPDIR"])
        return answer(args, *rest, **kwargs)

    monkeypatch.setattr(subprocess, "run", reporting)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    assert not (cwd / ".tdd").exists()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    recorded = "".join(f.read_text() for f in sorted((cwd / ".tdd").glob("*")) if f.is_file())
    assert (code, bool(seen) and seen[0] in recorded, str(os.getpid()) in recorded) == (0, True, True)


def test_cli_an_unpinned_launch_whose_run_has_no_tdd_directory_yet_still_records_the_veri_run_n_directory_and_the_launchers_pid_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_unresolvable(monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    recorded = "".join(f.read_text() for f in sorted((cwd / ".tdd").glob("*")) if f.is_file())
    assert (code, [launch["VERI_SKILL_UNPINNED"] for launch in launches],
            str(scratch / "veri-run-4242-") in recorded, str(os.getpid()) in recorded) == (0, ["1"], True, True)


def test_cli_a_launch_removes_every_recorded_veri_run_directory_whose_recorded_pid_is_dead_and_keeps_one_whose_pid_is_alive_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    for issue, name, pid in (("77", "veri-run-77-dead", 2**31 - 2), ("88", "veri-run-88-live", os.getpid())):
        (scratch / name / "cdk.outAbC123").mkdir(parents=True)
        (cwd / ".tdd" / ("issue-%s-tmpdir-skill-commit" % issue)).write_text("%s %d\n" % (scratch / name, pid))

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, sorted(p.name for p in scratch.iterdir())) == (0, ["veri-run-88-live"])


def test_cli_a_launch_keeps_a_veri_run_directory_whose_record_it_cannot_read_and_names_the_record_on_stderr_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    (scratch / "veri-run-77-torn" / "cdk.outAbC123").mkdir(parents=True)
    record = cwd / ".tdd" / "issue-77-tmpdir-skill-commit"
    record.write_text("%s not-a-pid\n" % (scratch / "veri-run-77-torn"))

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, (scratch / "veri-run-77-torn" / "cdk.outAbC123").is_dir(), record.name in err) == (0, True, True)


def test_cli_a_launch_keeps_a_directory_outside_the_inherited_tmpdir_that_a_dead_pid_record_names_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere" / "veri-run-77-dead"
    (elsewhere / "precious").mkdir(parents=True)
    (cwd / ".tdd" / "issue-77-tmpdir-skill-commit").write_text("%s %d\n" % (elsewhere, 2**31 - 2))

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, (elsewhere / "precious").is_dir()) == (0, True)


def test_cli_a_launch_keeps_a_directory_inside_the_inherited_tmpdir_not_named_veri_run_that_a_dead_pid_record_names_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    (scratch / "cdk.outXyz" / "precious").mkdir(parents=True)
    (cwd / ".tdd" / "issue-77-tmpdir-skill-commit").write_text("%s %d\n" % (scratch / "cdk.outXyz", 2**31 - 2))

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, (scratch / "cdk.outXyz" / "precious").is_dir()) == (0, True)


def test_cli_a_launch_keeps_a_record_and_its_directory_whose_pid_answers_permission_denied_and_goes_on_under_tdd_issue_2447(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    foreign = 2**31 - 3
    real_kill = os.kill

    def kill(pid, sig):
        if pid == foreign:
            raise PermissionError(1, "Operation not permitted")
        return real_kill(pid, sig)
    monkeypatch.setattr(os, "kill", kill)
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    (scratch / "veri-run-77-foreign" / "cdk.outAbC123").mkdir(parents=True)
    record = cwd / ".tdd" / "issue-77-tmpdir-skill-commit"
    record.write_text("%s %d\n" % (scratch / "veri-run-77-foreign", foreign))

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, record.is_file(), (scratch / "veri-run-77-foreign" / "cdk.outAbC123").is_dir()) == (0, True, True)


def test_cli_a_launch_still_removes_a_directory_whose_recorded_pid_answers_no_such_process_under_tdd_issue_2447(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    fake_claude_exiting(monkeypatch, 0, 0)
    gone = 2**31 - 4
    real_kill = os.kill

    def kill(pid, sig):
        if pid == gone:
            raise ProcessLookupError(3, "No such process")
        return real_kill(pid, sig)
    monkeypatch.setattr(os, "kill", kill)
    cwd = tmp_path / "cwd"
    (cwd / ".tdd").mkdir(parents=True)
    (scratch / "veri-run-78-gone" / "cdk.outAbC123").mkdir(parents=True)
    record = cwd / ".tdd" / "issue-78-tmpdir-skill-commit"
    record.write_text("%s %d\n" % (scratch / "veri-run-78-gone", gone))

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, (scratch / "veri-run-78-gone").exists()) == (0, False)


def test_cli_the_free_space_preflight_reads_the_directory_the_pytest_legs_pinned_scratch_path_constant_names_under_tdd_issue_2430(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    leg_tmpdir = importlib.import_module("veri.leg_tmpdir")
    run_conductor = importlib.import_module("veri.run_conductor")
    pinned = tmp_path / "pinned"
    pinned.mkdir()
    monkeypatch.setattr(leg_tmpdir, "PINNED_TMPDIR", str(pinned))
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb",
                        lambda path: 5 if os.path.realpath(path) == os.path.realpath(pinned) else 500,
                        raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, launches, "'%s' has 5 GB free" % pinned in err) == (2, [], True)
