"""Cases for the tree of the pinned commit run-conductor.sh materialises, hands claude as its procedure and removes."""
import importlib
import os
import pathlib
import signal
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_clone_support import (
    base_directories,
    caller_repository,
    claude_records_its_base_trees,
    claude_that_runs,
    clone_behind_origin,
    git_as_veri,
    load_run_conductor,
    skill_and_caller,
    skill_clone,
    tree_contents,
)
from run_conductor_process_support import (
    after_update_veri,
    answering_the_claims_start_time,
    fake_claude_launch,
    fake_pin,
    fake_snapshot,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    runs_update_veri,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def test_main_snapshots_the_pinned_commit_by_git_archive_into_tar_under_tmpdir_hands_the_launch_the_commit_clone_and_ref_and_removes_the_snapshot_on_every_return_mapping_tar_5_to_2_1_to_1_3_to_3_and_a_failed_archive_to_2(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    base = str(SCRIPTS.parent)
    commit = "1111111111111111111111111111111111111111"
    run_conductor = importlib.import_module("veri.run_conductor")
    scenarios = {
        "pinned": (0, 0),
        "tar-5": (0, 5),
        "tar-1": (0, 1),
        "tar-3": (0, 3),
        "archive-fails": (128, 0),
    }
    answers = {}
    for name, (archive_code, tar_code) in scenarios.items():
        cwd = tmp_path / name
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        calls = fake_pin(monkeypatch, commit, set())
        snapshots, launches = fake_snapshot(monkeypatch, calls, archive_code, tar_code)
        code = run_conductor.main(["4242"])
        capfdbinary.readouterr()
        answers[name] = (code, snapshots, launches, sorted(os.listdir(scratch)))
    archive = ["git", "-C", base, "archive", commit, "."]
    tar = ["tar", "-x", "-C", (str(scratch), "veri-snapshot-", True)]
    assert answers == {
        "pinned": (0, [archive, tar],
                   [{"VERI_SKILL_COMMIT": commit, "VERI_SKILL_CLONE": base, "VERI_SKILL_REF": "HEAD",
                     "VERI_SKILL_UNPINNED": None}], []),
        "tar-5": (2, [archive, tar], [], []),
        "tar-1": (1, [archive, tar], [], []),
        "tar-3": (3, [archive, tar], [], []),
        "archive-fails": (2, [archive, tar], [], []),
    }


def test_main_on_a_pinned_launch_whose_snapshot_holds_no_readable_skill_md_names_it_launches_no_claude_removes_the_snapshot_and_returns_2(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    calls = fake_pin(monkeypatch, "1111111111111111111111111111111111111111", set())
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    snapshots, popen = [], subprocess.Popen

    def tar_leaves_a_directory(args, *a, **kwargs):
        process = popen(args, *a, **kwargs)
        if list(args)[:1] == ["tar"]:
            snapshots.append(args[-1])
            os.remove(os.path.join(args[-1], "SKILL.md"))
            os.mkdir(os.path.join(args[-1], "SKILL.md"))
        return process

    monkeypatch.setattr(subprocess, "Popen", tar_leaves_a_directory)

    code = run_conductor.main(["4242"])

    captured = capfdbinary.readouterr()
    assert len(snapshots) == 1
    assert (code, captured.out, captured.err, launches, os.listdir(scratch)) == (
        2, b"", ("run-conductor: cannot read '%s/SKILL.md'\n" % snapshots[0]).encode(), [], [])


def test_main_makes_the_snapshot_a_veri_snapshot_prefixed_directory_holding_a_marker_naming_the_runs_worktree(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    calls = fake_pin(monkeypatch, "1111111111111111111111111111111111111111", set())
    fake_snapshot(monkeypatch, calls, 0, 0)
    seen, extracted, popen, run = [], [], subprocess.Popen, subprocess.run

    def tar_is_noted(args, *a, **kwargs):
        if list(args)[:1] == ["tar"]:
            extracted.append(args[-1])
        return popen(args, *a, **kwargs)

    def launch_is_watched(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            marker = os.path.join(extracted[0], ".veri-snapshot")
            seen.append((os.path.basename(extracted[0]),
                         open(marker).read() if os.path.isfile(marker) else None))
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", tar_is_noted)
    monkeypatch.setattr(subprocess, "run", launch_is_watched)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert code == 0
    assert [(name.startswith("veri-snapshot-"), marker) for name, marker in seen] == [
        (True, os.path.realpath(cwd) + "/.tdd/wt/4242\n")]


def test_main_hands_claude_the_snapshots_committed_skill_md_never_the_skill_clones_working_tree_skill_md_when_the_two_differ(
        tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the working tree's uncommitted edit\n")
    spec = importlib.util.spec_from_file_location("run_conductor_committed", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    calls = fake_pin(monkeypatch, "1111111111111111111111111111111111111111", set())
    fake_snapshot(monkeypatch, calls, 0, 0)
    popen, run, stdins = subprocess.Popen, subprocess.run, []

    def tar_extracts_the_committed_skill_md(args, *a, **kwargs):
        process = popen(args, *a, **kwargs)
        if list(args)[:1] == ["tar"]:
            pathlib.Path(args[-1], "SKILL.md").write_text("# the committed procedure\n")
        return process

    def claude_reads_stdin(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            data = kwargs.get("input")
            stdins.append(data.encode() if isinstance(data, str) else (data or b""))
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", tar_extracts_the_committed_skill_md)
    monkeypatch.setattr(subprocess, "run", claude_reads_stdin)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert code == 0
    assert [(stdin.startswith(b"# the committed procedure"), b"uncommitted edit" in stdin) for stdin in stdins] == [
        (True, False)]


def test_main_hands_claude_skill_md_stripped_of_trailing_newlines_then_the_base_line_the_pinned_line_only_when_pinned_and_the_solve_line_naming_the_unvalidated_issue_ignoring_further_arguments(
        tmp_path, monkeypatch, capfdbinary):
    import importlib.util
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED", "REVISE_BUDGET"):
        monkeypatch.delenv(name, raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure\n\nlast line\n\n\n")
    spec = importlib.util.spec_from_file_location("run_conductor_prompt", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    commit = "1111111111111111111111111111111111111111"
    answers = {}

    unpinned = tmp_path / "unpinned"
    unpinned.mkdir()
    monkeypatch.chdir(unpinned)
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)
    codes = [run_conductor.main(["4242", "extra", "more"])]
    capfdbinary.readouterr()
    recorded = "".join(f.read_text() for f in sorted((unpinned / ".tdd").glob("*")) if f.is_file())
    answers["unpinned"] = ([launch["stdin"] for launch in after_update_veri(launches)],
                           (str(scratch / "veri-run-4242-") in recorded, str(os.getpid()) in recorded))

    pinned = tmp_path / "pinned"
    pinned.mkdir()
    monkeypatch.chdir(pinned)
    calls = fake_pin(monkeypatch, commit, set())
    fake_snapshot(monkeypatch, calls, 0, 0)
    answering_the_claims_start_time(monkeypatch)
    popen, run, stdins, snapshots, updates = subprocess.Popen, subprocess.run, [], [], []

    def tar_extracts_a_skill_md_with_trailing_newlines(args, *a, **kwargs):
        process = popen(args, *a, **kwargs)
        if list(args)[:1] == ["tar"]:
            snapshots.append(args[-1])
            pathlib.Path(args[-1], "SKILL.md").write_text("# the committed procedure\n\n")
        return process

    check_output = subprocess.check_output

    def update_noted(args, *a, **kwargs):
        if runs_update_veri(args):
            updates.append(len(snapshots))
        return check_output(args, *a, **kwargs)

    def claude_reads_stdin(args, *a, **kwargs):
        if runs_update_veri(args):
            updates.append(len(snapshots))
        if list(args)[:1] == ["fake-claude"]:
            data = kwargs.get("input")
            stdins.append(data.encode() if isinstance(data, str) else (data or b""))
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "Popen", tar_extracts_a_skill_md_with_trailing_newlines)
    monkeypatch.setattr(subprocess, "run", claude_reads_stdin)
    monkeypatch.setattr(subprocess, "check_output", update_noted)
    codes.append(run_conductor.main(["4242", "extra"]))
    capfdbinary.readouterr()
    answers["pinned"] = (stdins, (pinned / ".tdd" / "issue-4242-skill-commit").read_text())

    assert (len(snapshots), codes, updates) == (1, [0, 0], [0])
    assert answers == {
        "unpinned": ([("# the procedure\n\nlast line"
                       "\n\nBase directory for this skill: %s\n"
                       "\nSolve issue #4242 by the procedure above.\n" % skill).encode()], (True, True)),
        "pinned": ([("# the committed procedure"
                     "\n\nBase directory for this skill: %s\n"
                     "\nPinned skill commit (name it in the plan comment): %s\n"
                     "\nSolve issue #4242 by the procedure above.\n" % (snapshots[0], commit)).encode()],
                   commit + "\n"),
    }


def test_main_two_launches_of_one_run_with_the_same_pinned_commit_pipe_claude_byte_identical_prompts_each_from_its_own_removed_veri_snapshot(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    run_conductor = importlib.import_module("veri.run_conductor")
    commit = "1111111111111111111111111111111111111111"
    launched, extracted, faked = [], [], {}

    def tar_is_noted(args, *a, **kwargs):
        if list(args)[:1] == ["tar"]:
            extracted.append(args[-1])
        return faked["popen"](args, *a, **kwargs)

    def launch_is_watched(args, *a, **kwargs):
        if list(args)[:1] == ["fake-claude"]:
            data = kwargs.get("input")
            marker = os.path.join(extracted[-1], ".veri-snapshot")
            launched.append((data.encode() if isinstance(data, str) else (data or b""),
                             os.path.dirname(extracted[-1]), os.path.basename(extracted[-1]).startswith("veri-snapshot-"),
                             open(marker).read() if os.path.isfile(marker) else None))
        return faked["run"](args, *a, **kwargs)

    codes = []
    for _ in range(2):
        calls = fake_pin(monkeypatch, commit, {commit + "^{commit}"})
        fake_snapshot(monkeypatch, calls, 0, 0)
        faked.update(popen=subprocess.Popen, run=subprocess.run)
        monkeypatch.setattr(subprocess, "Popen", tar_is_noted)
        monkeypatch.setattr(subprocess, "run", launch_is_watched)
        codes.append(run_conductor.main(["4242"]))

    capfdbinary.readouterr()
    prompts = [entry[0] for entry in launched]
    base_lines = [[line for line in prompt.decode().splitlines() if line.startswith("Base directory for this skill:")]
                  for prompt in prompts]
    assert (codes, len(prompts), prompts[0] == prompts[-1], [len(lines) for lines in base_lines]) == (
        [0, 0], 2, True, [1, 1])
    assert [entry[1:] for entry in launched] == [
        (str(scratch), True, os.path.realpath(cwd) + "/.tdd/wt/4242\n")] * 2
    assert [path for path in extracted if os.path.exists(path)] == []


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's commit into the snapshot")
def test_cli_the_conductors_base_directory_holds_the_skill_commits_files_not_the_clones_uncommitted_edit_is_not_the_clone_and_is_gone_after_the_launch(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_snapshot",
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the committed supervisor\n"})
    committed = tree_contents(skill)
    with open(skill / "scripts" / "supervise.sh", "a") as edit:
        edit.write("# uncommitted edit after the skill commit\n")
    run, seen = subprocess.run, []

    def claude_reads_its_base(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        bases = base_directories(kwargs.get("input"))
        seen.append((bases, tree_contents(bases[0]) if bases else None))
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_reads_its_base)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert len(seen) == 1 and len(seen[0][0]) == 1
    (base,), contents = seen[0]
    assert (code, os.path.realpath(base) == os.path.realpath(skill), contents == committed, os.path.exists(base)) == (
        0, False, True, False)


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's recorded commit twice, and a real caller repository holding the tdd branch that keeps the record")
def test_cli_a_resume_of_the_run_is_handed_a_re_materialised_snapshot_of_the_recorded_commit_not_the_clones_new_head(
        tmp_path, monkeypatch, run_cli):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, "run_conductor_resume",
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the recorded supervisor\n"})
    recorded = tree_contents(skill)
    caller = caller_repository(tmp_path)
    subprocess.run(git_as_veri(caller) + ["branch", "tdd/4242-past-preflight"], check=True)
    run, seen = subprocess.run, []

    def claude_reads_its_base(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        (base,) = base_directories(kwargs.get("input"))
        seen.append((base, tree_contents(base)))
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_reads_its_base)

    first_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller)
    (skill / "scripts" / "supervise.sh").write_text("#!/bin/sh\necho the pulled supervisor\n")
    subprocess.run(git_as_veri(skill) + ["commit", "-q", "-am", "pulled after the run started"], check=True)
    resumed_code, _, _ = run_cli(run_conductor, ["4242"], cwd=caller, env={"VERI_NEW_SKILL": "0"})

    assert len(seen) == 2
    (first_base, _), (resumed_base, resumed_contents) = seen
    assert (first_code, resumed_code, os.path.exists(first_base), resumed_contents == recorded) == (0, 0, False, True)


def launch_reading_procedure(tmp_path, monkeypatch, run_cli, run_conductor, examine):
    """(exit code, stderr, [examine(stdin) per claude started]) for run_conductor launched with 4242 from an empty directory."""
    run, seen = subprocess.run, []

    def claude_reads_its_procedure(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        stdin = kwargs.get("input")
        seen.append(examine(stdin.decode() if isinstance(stdin, bytes) else stdin))
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_reads_its_procedure)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)
    return code, stderr, seen


@pytest.mark.process("real git archive and tar materialising a scratch skill clone's commit, with a marker line prepended to its SKILL.md in the tree")
def test_cli_a_working_tree_edit_to_skill_md_never_reaches_the_conductor_the_committed_skill_md_does(
        tmp_path, monkeypatch, run_cli):
    committed = "---\nname: tdd\n---\n# the committed procedure\n"
    marker = "uncommitted edit to the procedure, never to reach the conductor"
    skill, run_conductor = skill_clone(tmp_path, monkeypatch, "run_conductor_prepended_edit", {"SKILL.md": committed})
    (skill / "SKILL.md").write_text(marker + "\n" + committed)

    code, stderr, seen = launch_reading_procedure(
        tmp_path, monkeypatch, run_cli, run_conductor,
        lambda stdin: (marker in stdin, stdin.startswith(committed.rstrip("\n"))))

    assert (code, seen) == (0, [(False, True)]), stderr


@pytest.mark.process("real git clone, fetch and archive of a scratch skill clone whose origin has moved on, and tar materialising origin's tip")
def test_cli_a_launch_from_a_clone_behind_origin_default_is_handed_a_snapshot_of_origins_tip(
        tmp_path, monkeypatch, run_cli):
    remote, _ = skill_clone(tmp_path, monkeypatch, "run_conductor_tip_remote",
                            {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the cut supervisor\n"},
                            directory="remote")
    clone = clone_behind_origin(tmp_path, remote, "scripts/supervise.sh")
    tip = tree_contents(remote)
    behind = tree_contents(clone)
    run_conductor = load_run_conductor("run_conductor_tip_clone", clone)
    caller = caller_repository(tmp_path)
    seen = claude_records_its_base_trees(monkeypatch)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)

    assert tip != behind
    assert (code, seen == [tip]) == (0, True), stderr


def run_signalled_while_claude_runs(signum, claude_code, tmp_path, monkeypatch, run_cli, module_name):
    """Launch with a claude that is sent signum while it runs; answers (exit code, stderr, snapshot while claude still ran, snapshot after the exit)."""
    skill, run_conductor, caller = skill_and_caller(tmp_path, monkeypatch, module_name)
    during = []

    def signalled():
        os.kill(os.getpid(), signum)
        (snapshot,) = base_directories(seen[0][1])
        during.append(os.path.isdir(snapshot))

    seen = claude_that_runs(monkeypatch, signalled, code=claude_code)
    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=caller)
    (snapshot,) = base_directories(seen[0][1])
    return code, stderr, during, os.path.exists(snapshot)


@pytest.mark.process("a real SIGTERM sent to the conductor's own process while its claude runs, and git archive and tar materialising the snapshot")
def test_cli_sent_sigterm_while_its_claude_runs_keeps_the_snapshot_until_claude_exits_then_removes_it_and_exits_143(
        tmp_path, monkeypatch, run_cli):
    code, stderr, during, left = run_signalled_while_claude_runs(
        signal.SIGTERM, 0, tmp_path, monkeypatch, run_cli, "run_conductor_sigterm")

    assert (code, during, left) == (143, [True], False), stderr


@pytest.mark.process("a real SIGINT alone sent to the conductor's own process while its claude runs, and git archive and tar materialising the snapshot")
def test_cli_sent_sigint_alone_while_its_claude_runs_waits_for_claude_removes_the_snapshot_prints_no_traceback_and_exits_with_claudes_status_1219(
        tmp_path, monkeypatch, run_cli):
    code, stderr, during, left = run_signalled_while_claude_runs(
        signal.SIGINT, 5, tmp_path, monkeypatch, run_cli, "run_conductor_sigint")

    assert (code, during, left, "Traceback" in stderr) == (5, [True], False, False), stderr


@pytest.mark.process("a real SIGHUP alone sent to the conductor's own process while its claude runs, and git archive and tar materialising the snapshot")
def test_cli_sent_sighup_alone_while_its_claude_runs_waits_for_claude_removes_the_snapshot_prints_no_traceback_and_exits_with_claudes_status_1219(
        tmp_path, monkeypatch, run_cli):
    code, stderr, during, left = run_signalled_while_claude_runs(
        signal.SIGHUP, 5, tmp_path, monkeypatch, run_cli, "run_conductor_sighup")

    assert (code, during, left, "Traceback" in stderr) == (5, [True], False, False), stderr
