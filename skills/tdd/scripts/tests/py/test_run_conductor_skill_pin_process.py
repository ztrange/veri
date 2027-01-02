"""Cases for the skill commit run-conductor.sh pins on a launch and the pin files it writes beside it."""
import importlib
import os
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (
    FakeProcess,
    fake_pin,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    patch_process_boundary,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def fake_resolution(monkeypatch, origin, verifies, ls_remote):
    """git faked as a process: fetch succeeds, `rev-parse -q --verify` finds only `verifies`,
    `ls-remote` answers (code, out, err), a plain `rev-parse` resolves nothing."""
    calls = []

    def answer(args, *_, **kwargs):
        args = list(args)
        calls.append(args)
        code, out, err = 1, "", ""
        if args[:1] == ["git"] and args[3:] == ["remote", "get-url", "origin"]:
            code = 0 if origin else 2
            out = "https://example.invalid/skill.git\n" if origin else ""
            err = "" if origin else "error: No such remote 'origin'\n"
        elif args[:1] == ["git"] and args[3:] == ["fetch", "-q", "origin"]:
            code = 0
        elif args[:1] == ["git"] and args[3:6] == ["rev-parse", "-q", "--verify"]:
            code = 0 if args[6:] and args[6] in verifies else 1
        elif args[:1] == ["git"] and args[3:4] == ["ls-remote"]:
            code, out, err = ls_remote
        elif args[:1] == ["git"] and args[3:4] == ["rev-parse"]:
            code, err = 128, "fatal: ambiguous argument\n"
        elif args[:1] == ["fake-claude"]:
            code = 0
        if kwargs.get("stderr") is None and not kwargs.get("capture_output") and err:
            os.write(2, err.encode())
            err = ""
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out, err = out.encode(), err.encode()
        return subprocess.CompletedProcess(args, code, out, err)

    def check_output(args, *a, **kwargs):
        done = answer(args, *a, **kwargs)
        if done.returncode:
            raise subprocess.CalledProcessError(done.returncode, done.args, done.stdout, done.stderr)
        return done.stdout

    def popen(args, *_, **__):
        calls.append(list(args))
        return FakeProcess(list(args))

    patch_process_boundary(
        monkeypatch,
        {"run": answer, "call": lambda *a, **k: answer(*a, **k).returncode,
         "check_call": lambda *a, **k: answer(*a, **k).returncode, "check_output": check_output, "Popen": popen},
        lambda _name, *args, **__: calls.append(list(args)))
    return calls


def test_main_resolves_the_pin_ref_through_origin_head_else_origins_default_from_ls_remote_symref_refusing_unpinned_with_two_exact_lines_silently_on_a_failed_ls_remote_and_as_head_with_no_origin(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    base = str(SCRIPTS.parent)
    run_conductor = importlib.import_module("veri.run_conductor")
    symref = (0, "ref: refs/heads/trunk\tHEAD\n1111111111111111111111111111111111111111\tHEAD\n", "warning: ls-remote noise\n")
    scenarios = {
        "origin-head": (True, {"refs/remotes/origin/HEAD"}, symref),
        "default": (True, {"refs/remotes/origin/trunk"}, symref),
        "no-default": (True, set(), (0, "1111111111111111111111111111111111111111\tHEAD\n", "warning: ls-remote noise\n")),
        "no-local-default": (True, set(), symref),
        "ls-remote-fails": (True, set(), (128, "", "fatal: unable to access 'origin'\n")),
        "no-origin": (False, set(), symref),
    }
    answers = {}
    for name, (origin, verifies, ls_remote) in scenarios.items():
        cwd = tmp_path / name
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        calls = fake_resolution(monkeypatch, origin, verifies, ls_remote)
        code = run_conductor.main(["4242"])
        captured = capfdbinary.readouterr()
        ls_remotes = [call for call in calls if call[:1] == ["git"] and call[3:4] == ["ls-remote"]]
        resolved = [call[4] for call in calls
                    if call[:1] == ["git"] and call[3:4] == ["rev-parse"] and call[4:5] != ["-q"]][:1]
        if name in ("origin-head", "default", "no-origin"):
            answers[name] = (resolved, len(ls_remotes),
                             b"refusing to run unpinned" in captured.err, b"ls-remote noise" in captured.err)
        else:
            answers[name] = (code, captured.out, captured.err, ls_remotes, resolved)
    ls_remote = [["git", "-C", base, "ls-remote", "--symref", "origin", "HEAD"]]
    assert answers == {
        "origin-head": (["refs/remotes/origin/HEAD"], 0, False, False),
        "default": (["refs/remotes/origin/trunk"], 1, False, False),
        "no-default": (2, b"", (
            "run-conductor: refs/remotes/origin/HEAD is not set in '%s' and origin names no default branch"
            " — refusing to run unpinned\n" % base).encode(), ls_remote, []),
        "no-local-default": (2, b"", (
            "run-conductor: refs/remotes/origin/HEAD is not set in '%s' and origin's default branch 'trunk'"
            " has no refs/remotes/origin/trunk — refusing to run unpinned\n" % base).encode(), ls_remote, []),
        "ls-remote-fails": (2, b"", b"", ls_remote, []),
        "no-origin": (["HEAD"], 0, False, False),
    }


SEED_LINES = {".gitignore", "issue-*-skill-commit", "issue-*-conductor-model"}


def test_main_on_a_pinned_launch_seeds_the_gitignore_only_when_absent_writes_an_unreadable_record_keeps_an_accepted_one_as_given_and_refuses_any_other_with_2(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    scratch_tmpdir(tmp_path, monkeypatch)
    base = str(SCRIPTS.parent)
    commit = "1111111111111111111111111111111111111111"
    accepted = {"1111111^{commit}", "main^{commit}"}
    run_conductor = importlib.import_module("veri.run_conductor")
    refusal = ("run-conductor: recorded skill commit '%s' is not in '" + base
               + "' — refusing to re-pin")
    scenarios = {
        "fresh": (None, None),
        "own-gitignore": ("mine\n", None),
        "abbreviation": (None, "1111111\n\n"),
        "ref-name": (None, "main\n"),
        "foreign": (None, "2222222\n"),
        "directory": (None, ""),
    }
    answers = {}
    for name, (gitignore, record) in scenarios.items():
        cwd = tmp_path / name
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        path = cwd / ".tdd" / "issue-4242-skill-commit"
        if gitignore is not None or record is not None:
            (cwd / ".tdd").mkdir()
        if gitignore is not None:
            (cwd / ".tdd" / ".gitignore").write_text(gitignore)
        if record == "":
            path.mkdir()
        elif record is not None:
            path.write_text(record)
        calls = fake_pin(monkeypatch, commit, accepted)
        code = run_conductor.main(["4242"])
        captured = capfdbinary.readouterr()
        seed = cwd / ".tdd" / ".gitignore"
        seeded = seed.read_text() if seed.is_file() else None
        if seeded is not None and SEED_LINES <= set(seeded.splitlines()):
            seeded = "seeded"
        kept = path.read_text() if path.is_file() else None
        cat_files = [call[5] for call in calls if call[:1] == ["git"] and call[3:5] == ["cat-file", "-e"]]
        expanded = [call for call in calls if commit in call and call[3:4] != ["rev-parse"]]
        if name in ("foreign", "directory"):
            last = captured.err.decode().splitlines(True)[-1:]
            answers[name] = (code, captured.out, ["".join(line.partition(" — refusing to re-pin")[:2]) for line in last], kept)
        else:
            answers[name] = (seeded, kept, cat_files,
                             expanded if record else None, b"refusing to re-pin" in captured.err)
    assert answers == {
        "fresh": ("seeded", commit + "\n", [], None, False),
        "own-gitignore": ("mine\n", commit + "\n", [], None, False),
        "abbreviation": ("seeded", "1111111\n\n", ["1111111^{commit}"], [], False),
        "ref-name": ("seeded", "main\n", ["main^{commit}"], [], False),
        "foreign": (2, b"", [refusal % "2222222"], "2222222\n"),
        "directory": (2, b"", [refusal % ""], None),
    }


def test_main_with_no_local_skill_commit_record_pins_the_run_to_the_commit_origins_refs_veri_runs_n_records(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "2" * 40
    calls = fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    capfdbinary.readouterr()

    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    archived = [call[4] for call in calls if call[:1] == ["git"] and call[3:4] == ["archive"]]
    assert (record.read_text() if record.is_file() else None, archived) == (carried + "\n", [carried])


def test_main_ignores_a_carried_skill_pin_that_is_not_an_ancestor_of_the_skill_clones_default_naming_it_and_pins_fresh(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "3" * 40
    fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried, ancestor=False)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    err = capfdbinary.readouterr().err.decode()

    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    assert (record.read_text() if record.is_file() else None, carried in err) == (head + "\n", True)


def test_main_whose_carried_skill_pin_is_rejected_runs_update_veri_as_a_fresh_launch_does(tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "3" * 40
    calls = fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried, ancestor=False)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    capfdbinary.readouterr()

    assert [call[0].rsplit("/", 1)[-1] for call in calls if str(call[0]).endswith("update-veri.sh")] == ["update-veri.sh"]


def test_main_whose_carried_skill_pin_is_rejected_restores_no_carried_timeout_pin_either(tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "3" * 40
    fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried, ancestor=False,
             carried_timeout="3600\n")
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    capfdbinary.readouterr()

    assert (tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "issue-4242-timeout").exists() is False


def test_main_on_a_first_launch_restores_the_carried_timeout_pin_into_the_runs_worktree(tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "2" * 40
    fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried, carried_timeout="3600\n")
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    capfdbinary.readouterr()

    pin = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "issue-4242-timeout"
    assert (pin.read_text() if pin.is_file() else None) == "3600\n"


@pytest.mark.parametrize("carried_timeout", ["0\n", "ten\n", "\n"])
def test_main_ignores_a_carried_timeout_pin_that_is_not_a_whole_number_of_seconds_naming_it_on_stderr(
        tmp_path, monkeypatch, capfdbinary, carried_timeout):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "2" * 40
    fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried, carried_timeout=carried_timeout)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    err = capfdbinary.readouterr().err.decode()

    pin = tmp_path / ".tdd" / "wt" / "4242" / ".tdd" / "issue-4242-timeout"
    said = [line for line in err.splitlines() if "issue-4242-timeout" in line]
    assert (pin.exists(), len(said)) == (False, 1)


def test_main_on_a_fresh_launch_with_skip_verify_refactor_writes_the_list_refactor_to_the_skip_verify_file_beside_the_skill_commit_pin(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "refactor")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    assert (skip.read_text() if skip.is_file() else None) == "refactor\n"


def test_main_on_a_fresh_launch_with_skip_verify_pin_writes_the_list_pin_to_the_skip_verify_file_3938(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "pin")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    assert (skip.read_text() if skip.is_file() else None) == "pin\n"


def test_main_on_a_fresh_launch_with_skip_verify_green_and_refactor_writes_the_list_to_the_skip_verify_file_3935(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "green,refactor")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    assert (skip.read_text() if skip.is_file() else None) == "green,refactor\n"


def test_main_on_a_fresh_launch_with_skip_verify_red_writes_the_list_red_to_the_skip_verify_file_3936(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "red")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    assert (skip.read_text() if skip.is_file() else None) == "red\n"


def test_main_on_a_fresh_launch_with_skip_verify_diff_writes_the_list_diff_to_the_skip_verify_file_3937(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "diff")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    assert (skip.read_text() if skip.is_file() else None) == "diff\n"


def test_main_on_a_fresh_launch_with_skip_verify_unset_writes_an_empty_skip_verify_file(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_SKIP_VERIFY", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    assert (skip.read_text() if skip.is_file() else None) == ""


def test_main_on_a_fresh_launch_with_baseline_full_tier_run_writes_run_to_the_baseline_full_tier_file_beside_the_skip_verify_pin_3436(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_BASELINE_FULL_TIER", "run")
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    pin = tmp_path / ".tdd" / "issue-4242-baseline-full-tier"
    assert (pin.read_text() if pin.is_file() else None) == "run\n"


def test_main_on_a_fresh_launch_with_baseline_full_tier_unset_writes_reuse_to_the_baseline_full_tier_file(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_BASELINE_FULL_TIER", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    pin = tmp_path / ".tdd" / "issue-4242-baseline-full-tier"
    assert (pin.read_text() if pin.is_file() else None) == "reuse\n"


def test_main_run_from_a_subdirectory_of_the_repo_makes_the_run_state_at_the_repo_root_and_leaves_no_tdd_in_the_subdirectory_1895(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    sub = root / "skills"
    sub.mkdir()
    monkeypatch.chdir(sub)
    commit = "1111111111111111111111111111111111111111"
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])

    seed = root / ".tdd" / ".gitignore"
    lines = set(seed.read_text().splitlines()) if seed.is_file() else set()
    assert (SEED_LINES <= lines, (sub / ".tdd").exists()) == (True, False)


def test_main_on_a_fresh_launch_seeds_a_gitignore_listing_issue_star_skip_verify(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1" * 40
    fake_pin(monkeypatch, commit, {commit + "^{commit}"})
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    seed = tmp_path / ".tdd" / ".gitignore"
    assert "issue-*-skip-verify" in (seed.read_text().splitlines() if seed.is_file() else [])
