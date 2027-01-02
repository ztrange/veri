"""Cases for a run-conductor.sh launch that cannot reach origin: a git-operations outage or a failed fetch."""
import importlib
import subprocess

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (
    FakeProcess,
    fake_pin,
    fake_snapshot,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    patch_process_boundary,
    runs_update_veri,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


class RefusedProcess(FakeProcess):
    """A started git that could not reach origin."""

    def __init__(self, args):
        super().__init__(args)
        self.returncode = 128

    def communicate(self, *_, **__):
        return "", "fatal: unable to access 'origin': connection refused\n"

    def wait(self, *_, **__):
        return 128

    def poll(self):
        return 128


def talks_to_origin(args):
    return args[:1] == ["git"] and any(word in args for word in ("fetch", "ls-remote", "push"))


def fake_refusing_origin(monkeypatch, commit, carried=None):
    """git faked as a process: origin exists and refuses every connection (fetch, ls-remote, push, run or
    Popen); `rev-parse` resolves `commit`, `cat-file -e` accepts it; the local refs/veri/runs/4242 carries the
    skill commit `carried`, never an ancestor (None: no such ref); whatever else is launched exits 0."""
    calls = []

    def answer(args, *_, **kwargs):
        args = list(args)
        calls.append(args)
        code, out, err = 0, "", ""
        if talks_to_origin(args):
            code, err = 128, "fatal: unable to access 'origin': connection refused\n"
        elif args[:1] == ["git"] and "remote" in args and "get-url" in args:
            out = "https://example.invalid/skill.git\n"
        elif args[:1] == ["git"] and "rev-parse" in args:
            out = commit + "\n"
        elif args[:2] == ["git", "show"] and args[2:] == ["refs/veri/runs/4242:.tdd/issue-4242-skill-commit"]:
            code, out = (0, carried + "\n") if carried else (128, "")
        elif args[:1] == ["git"] and ("show" in args or "--is-ancestor" in args):
            code = 128 if "show" in args else 1
        elif args[:1] == ["git"] and "for-each-ref" in args:
            out = "refs/heads/tdd/4242-run\n"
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
        return RefusedProcess(list(args)) if talks_to_origin(list(args)) else FakeProcess(list(args))

    patch_process_boundary(
        monkeypatch,
        {"run": answer, "call": lambda *a, **k: answer(*a, **k).returncode,
         "check_call": lambda *a, **k: answer(*a, **k).returncode, "check_output": check_output, "Popen": popen},
        lambda _name, *args, **__: calls.append(list(args)))
    return calls


def outage_launch(tmp_path, monkeypatch, components, carried=None):
    """A launch of run 4242 with `.tdd/github-outage` naming `components` and an origin refusing every connection:
    the calls made, and the conductor launches."""
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "github-outage").write_text(
        "Incident with Git\t%s\t2026-11-16 05:59\t42\nhttps://example.invalid/o/r/pull/7\n" % ", ".join(components))
    calls = fake_refusing_origin(monkeypatch, "1" * 40, carried)
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    return calls, launches


def test_a_git_operations_outage_launch_runs_no_fetch_and_reaches_preflight(tmp_path, monkeypatch, capfdbinary):
    base = str(SCRIPTS.parent)

    calls, launches = outage_launch(tmp_path, monkeypatch, ["Git Operations", "Pull Requests"])
    capfdbinary.readouterr()

    launch_network = [call for call in calls if talks_to_origin(call) and call[1:3] == ["-C", base]]
    assert (launch_network, len(launches)) == ([], 1)


def test_a_git_operations_outage_fresh_launch_runs_no_update_veri_self_update(tmp_path, monkeypatch, capfdbinary):
    calls, launches = outage_launch(tmp_path, monkeypatch, ["Git Operations"])
    capfdbinary.readouterr()

    assert ([call for call in calls if runs_update_veri(call)], len(launches)) == ([], 1)


def test_a_git_operations_outage_launch_reads_the_carried_records_from_the_local_run_ref_without_fetching_it(
        tmp_path, monkeypatch, capfdbinary):
    calls, launches = outage_launch(tmp_path, monkeypatch, ["Git Operations"])
    capfdbinary.readouterr()

    run_ref = [call for call in calls if call[:1] == ["git"] and "refs/veri/runs/4242" in " ".join(call)]
    assert ([call for call in run_ref if talks_to_origin(call)],
            ["show", "refs/veri/runs/4242:.tdd/issue-4242-skill-commit"] in [call[1:] for call in run_ref],
            len(launches)) == ([], True, 1)


def test_a_git_operations_outage_launch_whose_local_carried_pin_is_rejected_runs_no_update_veri_self_update(
        tmp_path, monkeypatch, capfdbinary):
    calls, launches = outage_launch(tmp_path, monkeypatch, ["Git Operations"], carried="3" * 40)
    err = capfdbinary.readouterr().err.decode()

    assert ("3" * 40 in err, [call for call in calls if runs_update_veri(call)], len(launches)) == (True, [], 1)


@pytest.mark.parametrize("reachable", ["Issues", "API Requests"])
def test_an_outage_file_naming_issues_or_api_requests_beside_git_operations_leaves_every_fetch_of_the_launch(
        reachable, tmp_path, monkeypatch, capfdbinary):
    base = str(SCRIPTS.parent)

    calls, launches = outage_launch(tmp_path, monkeypatch, ["Git Operations", reachable])
    capfdbinary.readouterr()

    assert ([call for call in calls if runs_update_veri(call)] != [],
            ["git", "fetch", "-q", "origin", "+refs/veri/runs/4242:refs/veri/runs/4242"] in calls,
            ["git", "-C", base, "fetch", "-q", "origin"] in calls, launches) == (True, True, True, [])


def test_main_in_a_git_operations_outage_with_veri_new_skill_unset_and_an_unheld_recorded_commit_launches_on_the_clones_head_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    head, unheld = "1" * 40, "2" * 40
    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text(unheld + "\n")
    (tmp_path / ".tdd" / "github-outage").write_text(
        "Incident with Git\tGit Operations\t2026-11-16 05:59\t42\nhttps://example.invalid/o/r/pull/7\n")
    calls = fake_refusing_origin(monkeypatch, head)
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run = subprocess.run

    def clone_lacks_the_record(args, *a, **kwargs):
        if unheld + "^{commit}" in list(args):
            return subprocess.CompletedProcess(list(args), 128, "", "")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", clone_lacks_the_record)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err.decode()
    assert (code, "refusing to re-pin" in err, record.read_text(),
            [(launch["VERI_SKILL_REF"], launch["VERI_SKILL_COMMIT"]) for launch in launches]) == (
        0, False, head + "\n", [("HEAD", head)])


def test_main_in_a_git_operations_outage_with_veri_new_skill_unset_launches_from_the_held_recorded_commit_and_says_so_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    head, held = "1" * 40, "2" * 40
    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text(held + "\n")
    (tmp_path / ".tdd" / "github-outage").write_text(
        "Incident with Git\tGit Operations\t2026-11-16 05:59\t42\nhttps://example.invalid/o/r/pull/7\n")
    calls = fake_refusing_origin(monkeypatch, head)
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err.decode()
    assert (code, [launch["VERI_SKILL_COMMIT"] for launch in launches], record.read_text(),
            ["cannot reach origin" in line for line in err.splitlines() if held in line]) == (
        0, [held], held + "\n", [True])


def test_main_in_a_git_operations_outage_with_veri_new_skill_unset_and_no_local_record_launches_from_the_carried_commit_and_says_so_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    head, carried = "1" * 40, "2" * 40
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "github-outage").write_text(
        "Incident with Git\tGit Operations\t2026-11-16 05:59\t42\nhttps://example.invalid/o/r/pull/7\n")
    calls = fake_refusing_origin(monkeypatch, head, carried)
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run = subprocess.run

    def clone_accepts_the_carried_pin(args, *a, **kwargs):
        if "--is-ancestor" in list(args):
            return subprocess.CompletedProcess(list(args), 0, "", "")
        if "^{commit}" in list(args):
            return subprocess.CompletedProcess(list(args), 128, "", "")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", clone_accepts_the_carried_pin)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err.decode()
    assert (code, [launch["VERI_SKILL_COMMIT"] for launch in launches],
            ["cannot reach origin" in line for line in err.splitlines() if carried in line]) == (
        0, [carried], [True])


def test_main_with_a_held_recorded_commit_and_a_failed_non_lock_fetch_of_origin_launches_from_it_and_says_so_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    head, held = "1" * 40, "2" * 40
    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text(held + "\n")
    calls = fake_pin(monkeypatch, head, {held + "^{commit}"})
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run = subprocess.run

    def origin_refuses_the_fetch(args, *a, **kwargs):
        if list(args)[3:] == ["remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(list(args), 0, "https://example.invalid/skill.git\n", "")
        if list(args)[3:] == ["fetch", "-q", "origin"]:
            return subprocess.CompletedProcess(list(args), 128, "", "fatal: unable to access 'origin': no route\n")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", origin_refuses_the_fetch)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err.decode()
    assert (code, [launch["VERI_SKILL_COMMIT"] for launch in launches], record.read_text(),
            ["cannot reach origin" in line for line in err.splitlines() if held in line]) == (
        0, [held], held + "\n", [True])


def test_main_with_an_unheld_recorded_commit_and_a_failed_non_lock_fetch_of_origin_launches_on_the_clones_head_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    head, unheld = "1" * 40, "2" * 40
    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text(unheld + "\n")
    calls = fake_pin(monkeypatch, head, set())
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run = subprocess.run

    def origin_refuses_the_fetch(args, *a, **kwargs):
        if list(args)[3:] == ["remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(list(args), 0, "https://example.invalid/skill.git\n", "")
        if list(args)[3:] == ["fetch", "-q", "origin"]:
            return subprocess.CompletedProcess(list(args), 128, "", "fatal: unable to access 'origin': no route\n")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", origin_refuses_the_fetch)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err.decode()
    assert (code, "refusing to re-pin" in err, record.read_text(),
            [(launch["VERI_SKILL_REF"], launch["VERI_SKILL_COMMIT"]) for launch in launches]) == (
        0, False, head + "\n", [("HEAD", head)])


def test_main_with_no_local_record_and_a_failed_non_lock_fetch_of_origin_launches_from_the_carried_commit_and_says_so_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    head, carried = "1" * 40, "2" * 40
    calls = fake_pin(monkeypatch, head, {carried + "^{commit}"}, carried=carried)
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run = subprocess.run

    def origin_refuses_the_fetch(args, *a, **kwargs):
        if list(args)[3:] == ["remote", "get-url", "origin"]:
            return subprocess.CompletedProcess(list(args), 0, "https://example.invalid/skill.git\n", "")
        if list(args)[3:] == ["fetch", "-q", "origin"]:
            return subprocess.CompletedProcess(list(args), 128, "", "fatal: unable to access 'origin': no route\n")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", origin_refuses_the_fetch)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    err = capfdbinary.readouterr().err.decode()
    assert (code, [launch["VERI_SKILL_COMMIT"] for launch in launches],
            ["cannot reach origin" in line for line in err.splitlines() if carried in line]) == (
        0, [carried], [True])
