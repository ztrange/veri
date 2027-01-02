"""Cases for run-conductor.sh updating veri and re-pinning a run to a newer skill commit."""
import importlib
import subprocess

import pytest

from run_conductor_process_support import (
    FakeProcess,
    fake_pin,
    fake_snapshot,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    patch_process_boundary,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


def test_main_with_veri_new_skill_unset_and_no_local_record_re_pins_to_the_newest_commit_over_the_carried_one_and_logs_skill_repin_6438(
        tmp_path, monkeypatch, capfdbinary, events):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head, carried = "1" * 40, "2" * 40
    calls = fake_pin(monkeypatch, head, {head + "^{commit}", carried + "^{commit}"}, carried=carried)
    events.refuse_event_sh()
    fake_snapshot(monkeypatch, calls, 0, 0)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])
    capfdbinary.readouterr()

    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    repin = {"issue": "4242", "actor": "", "phase": "", "step": "", "event": "skill-repin", "attempt": "",
             "skill_commit": "", "commit": head}
    worktree = tmp_path / ".tdd" / "wt" / "4242"
    assert (record.read_text() if record.is_file() else None, events.records(worktree), code) == (head + "\n", [repin], 0)


def test_main_with_veri_new_skill_unset_over_a_carried_pin_updates_veris_clone_before_it_takes_the_newest_skill_6438(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    old, new, carried = "1" * 40, "2" * 40, "3" * 40
    calls = fake_pin(monkeypatch, old, {new + "^{commit}", carried + "^{commit}"}, carried=carried)
    unupdated = subprocess.run

    def updating(args, *a, **kwargs):
        done = unupdated(args, *a, **kwargs)
        updated = any(str(call[0]).endswith("update-veri.sh") for call in calls)
        if updated and list(args)[3:] == ["rev-parse", "HEAD"]:
            done.stdout = new + "\n" if isinstance(done.stdout, str) else (new + "\n").encode()
        return done

    monkeypatch.setattr(subprocess, "run", updating)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")

    run_conductor.main(["4242"])
    capfdbinary.readouterr()

    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    assert (record.read_text() if record.is_file() else None) == new + "\n"


def test_main_on_a_fresh_run_runs_update_veri_before_resolving_the_pin_so_the_recorded_commit_is_the_updated_one(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    old, new = "1" * 40, "2" * 40
    updated = []

    def answer(args, *_, **kwargs):
        args = list(args)
        code, out = 0, ""
        if any("update-veri" in str(arg) for arg in args):
            updated.append(args)
            code = 0
        elif args[:1] == ["git"] and args[3:] == ["remote", "get-url", "origin"]:
            code = 2
        elif args[:1] == ["git"] and args[3:4] == ["rev-parse"]:
            code, out = (0, (new if updated else old) + "\n") if args[4:] == ["HEAD"] else (128, "")
        elif args[:1] == ["git"] and "for-each-ref" in args:
            out = "refs/heads/tdd/4242-run\n"
        if not (kwargs.get("text") or kwargs.get("universal_newlines") or kwargs.get("encoding")):
            out = out.encode()
        return subprocess.CompletedProcess(args, code, out, b"" if not kwargs.get("text") else "")

    def check_output(args, *a, **kwargs):
        done = answer(args, *a, **kwargs)
        if done.returncode:
            raise subprocess.CalledProcessError(done.returncode, done.args, done.stdout, done.stderr)
        return done.stdout

    def popen(args, *_, **__):
        return FakeProcess(list(args))

    patch_process_boundary(
        monkeypatch,
        {"run": answer, "call": lambda *a, **k: answer(*a, **k).returncode,
         "check_call": lambda *a, **k: answer(*a, **k).returncode, "check_output": check_output, "Popen": popen},
        lambda _name, *args, **__: updated.append(list(args)) if any("update-veri" in str(a) for a in args) else None)
    monkeypatch.chdir(tmp_path)
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    assert (tmp_path / ".tdd" / "issue-4242-skill-commit").read_text() == new + "\n"


@pytest.mark.parametrize("update_code", [1, 2, 3])
def test_main_on_a_fresh_run_whose_update_veri_exits_non_zero_still_pins_the_unupdated_commit_and_launches_the_conductor(
        update_code, tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    old = "1" * 40
    calls = fake_pin(monkeypatch, old, set())
    snapshots, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run, updated = subprocess.run, []

    def update_fails(args, *a, **kwargs):
        if any("update-veri" in str(word) for word in args):
            updated.append(list(args))
            return subprocess.CompletedProcess(list(args), update_code, b"", b"")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", update_fails)
    run_conductor = importlib.import_module("veri.run_conductor")
    code = run_conductor.main(["4242"])
    capfdbinary.readouterr()
    assert (code, (tmp_path / ".tdd" / "issue-4242-skill-commit").read_text(), len(updated), len(launches)) == (
        0, old + "\n", 1, 1)


def test_main_on_a_resume_with_a_readable_skill_commit_record_never_runs_update_veri(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text("1" * 40 + "\n")
    calls = fake_pin(monkeypatch, "1" * 40, {"1" * 40 + "^{commit}"})
    run_conductor = importlib.import_module("veri.run_conductor")
    run_conductor.main(["4242"])
    capfdbinary.readouterr()
    assert [call for call in calls if any("update-veri" in str(word) for word in call)] == []


def test_main_with_veri_new_skill_exactly_1_rewrites_a_readable_record_then_appends_a_skill_repin_event_in_the_run_worktree_returning_2_on_its_failure_and_logs_nothing_on_a_first_launch_or_any_other_value(
        tmp_path, monkeypatch, capfdbinary, events):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1111111111111111111111111111111111111111"
    run_conductor = importlib.import_module("veri.run_conductor")
    scenarios = {
        "re-pin": ("1", "2222222\n", True),
        "re-pin-event-fails": ("1", "2222222\n", False),
        "first-launch": ("1", None, True),
        "other-value": ("0", "2222222\n", True),
    }
    answers = {}
    for name, (new_skill, record, appendable) in scenarios.items():
        cwd = tmp_path / name
        cwd.mkdir()
        monkeypatch.chdir(cwd)
        monkeypatch.setenv("VERI_NEW_SKILL", new_skill)
        path = cwd / ".tdd" / "issue-4242-skill-commit"
        if record is not None:
            (cwd / ".tdd").mkdir()
            path.write_text(record)
        worktree = cwd / ".tdd" / "wt" / "4242"
        if not appendable:
            events.unappendable(worktree)
        calls = fake_pin(monkeypatch, commit, set())
        events.refuse_event_sh()
        fake_snapshot(monkeypatch, calls, 0, 0)
        code = run_conductor.main(["4242"])
        capfdbinary.readouterr()
        answers[name] = (path.read_text() if path.is_file() else None,
                         worktree.is_dir(), events.records(worktree), events.records(cwd),
                         code)
    repin = {"issue": "4242", "actor": "", "phase": "", "step": "", "event": "skill-repin", "attempt": "",
             "skill_commit": "", "commit": commit}
    assert answers == {
        "re-pin": (commit + "\n", True, [repin], [], 0),
        "re-pin-event-fails": (commit + "\n", True, [], [], 2),
        "first-launch": (commit + "\n", True, [], [], 0),
        "other-value": ("2222222\n", False, [], [], 2),
    }


def test_main_after_release_issue_released_the_issue_re_pins_to_the_current_skill_without_veri_new_skill_and_logs_skill_repin_3647(
        tmp_path, monkeypatch, capfdbinary, events):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    commit = "1111111111111111111111111111111111111111"
    path = tmp_path / ".tdd" / "issue-4242-skill-commit"
    path.parent.mkdir()
    path.write_text("2222222\n")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "parked\nready-for-agent" if field == "labels" else "")
    monkeypatch.setattr(github, "gh_label_ensure", lambda name: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: None)
    release_issue = importlib.import_module("veri.release_issue")
    monkeypatch.setattr(release_issue.run_records, "delete", lambda issue, cwd: None)  # origin is not what this case pins
    released = release_issue.main(["4242"])
    run_conductor = importlib.import_module("veri.run_conductor")
    worktree = tmp_path / ".tdd" / "wt" / "4242"
    calls = fake_pin(monkeypatch, commit, {"2222222^{commit}"})
    events.refuse_event_sh()
    fake_snapshot(monkeypatch, calls, 0, 0)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    repin = {"issue": "4242", "actor": "", "phase": "", "step": "", "event": "skill-repin", "attempt": "",
             "skill_commit": "", "commit": commit}
    assert (released, path.read_text(), events.records(worktree), code) == (0, commit + "\n", [repin], 0)


def test_main_relaunching_an_issue_not_released_since_its_last_launch_keeps_its_pin_and_logs_no_second_skill_repin_3647(
        tmp_path, monkeypatch, capfdbinary, events):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    first, second = "1111111111111111111111111111111111111111", "3333333333333333333333333333333333333333"
    path = tmp_path / ".tdd" / "issue-4242-skill-commit"
    path.parent.mkdir()
    path.write_text("2222222\n")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: "parked\nready-for-agent" if field == "labels" else "")
    monkeypatch.setattr(github, "gh_label_ensure", lambda name: None)
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    monkeypatch.setattr(github, "gh_issue_remove_label", lambda number, label: None)
    release_issue = importlib.import_module("veri.release_issue")
    monkeypatch.setattr(release_issue.run_records, "delete", lambda issue, cwd: None)  # origin is not what this case pins
    release_issue.main(["4242"])
    run_conductor = importlib.import_module("veri.run_conductor")
    worktree = tmp_path / ".tdd" / "wt" / "4242"
    calls = fake_pin(monkeypatch, first, {"2222222^{commit}", first + "^{commit}"})
    events.refuse_event_sh()
    fake_snapshot(monkeypatch, calls, 0, 0)
    run_conductor.main(["4242"])
    calls = fake_pin(monkeypatch, second, {"2222222^{commit}", first + "^{commit}", second + "^{commit}"})
    fake_snapshot(monkeypatch, calls, 0, 0)
    monkeypatch.setenv("VERI_NEW_SKILL", "0")

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    repin = {"issue": "4242", "actor": "", "phase": "", "step": "", "event": "skill-repin", "attempt": "",
             "skill_commit": "", "commit": first}
    assert (path.read_text(), events.records(worktree), code) == (first + "\n", [repin], 0)


def test_main_on_a_re_pin_records_the_ambient_veri_context_in_the_skill_repin_event_with_the_argument_as_its_issue(
        tmp_path, monkeypatch, capfdbinary, events):
    past_the_guards(monkeypatch)
    scratch_tmpdir(tmp_path, monkeypatch)
    commit = "1111111111111111111111111111111111111111"
    run_conductor = importlib.import_module("veri.run_conductor")
    monkeypatch.chdir(tmp_path)
    for name, value in (("VERI_NEW_SKILL", "1"), ("CLAUDE_CODE_SESSION_ID", "sess-1353"), ("VERI_ISSUE", "9999"),
                        ("VERI_ACTOR", "conductor"), ("VERI_PHASE", "red"), ("VERI_STEP", "3"),
                        ("VERI_ATTEMPT", "2"), ("VERI_SKILL_COMMIT", "ambient")):
        monkeypatch.setenv(name, value)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-4242-skill-commit").write_text("2222222\n")
    calls = fake_pin(monkeypatch, commit, set())
    events.refuse_event_sh()
    fake_snapshot(monkeypatch, calls, 0, 0)
    code = run_conductor.main(["4242"])
    capfdbinary.readouterr()
    assert (code, events.records(tmp_path / ".tdd" / "wt" / "4242")) == (0, [
        {"issue": "4242", "actor": "conductor", "phase": "red", "step": "3", "event": "skill-repin", "attempt": "2",
         "skill_commit": "ambient", "commit": commit}])


def test_main_runs_the_procedure_from_the_recorded_skill_commit_refuses_an_unresolvable_one_with_2_and_re_pins_only_under_veri_new_skill_2483(
        tmp_path, monkeypatch, capfdbinary):
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    head = "1111111111111111111111111111111111111111"
    recorded = "2222222222222222222222222222222222222222"
    run_conductor = importlib.import_module("veri.run_conductor")
    scenarios = {
        "recorded": ("0", recorded, {recorded + "^{commit}"}),
        "unresolvable": ("0", recorded, set()),
        "re-pin": ("1", recorded, set()),
    }
    answers = {}
    for name, (new_skill, record, accepted) in scenarios.items():
        cwd = tmp_path / name
        (cwd / ".tdd").mkdir(parents=True)
        monkeypatch.chdir(cwd)
        monkeypatch.setenv("VERI_NEW_SKILL", new_skill)
        path = cwd / ".tdd" / "issue-4242-skill-commit"
        path.write_text(record + "\n")
        calls = fake_pin(monkeypatch, head, accepted)
        snapshots, launches = fake_snapshot(monkeypatch, calls, 0, 0)
        code = run_conductor.main(["4242"])
        capfdbinary.readouterr()
        archived = [call[4] for call in snapshots if call[3:4] == ["archive"]]
        answers[name] = (code, path.read_text(), archived, [launch["VERI_SKILL_COMMIT"] for launch in launches])
    assert answers == {
        "recorded": (0, recorded + "\n", [recorded], [recorded]),
        "unresolvable": (2, recorded + "\n", [], []),
        "re-pin": (0, head + "\n", [head], [head]),
    }


def test_main_over_a_readable_record_with_veri_new_skill_unset_updates_veri_then_re_pins_the_record_and_skip_verify_and_logs_one_skill_repin_6438(
        tmp_path, monkeypatch, capfdbinary, events):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_SKIP_VERIFY", "refactor")
    scratch_tmpdir(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    recorded, before_update, newest = "2" * 40, "1" * 40, "3" * 40
    record = tmp_path / ".tdd" / "issue-4242-skill-commit"
    record.parent.mkdir()
    record.write_text(recorded + "\n")
    skip = tmp_path / ".tdd" / "issue-4242-skip-verify"
    skip.write_text("pin\n")
    calls = fake_pin(monkeypatch, before_update, {recorded + "^{commit}"})
    events.refuse_event_sh()
    _, launches = fake_snapshot(monkeypatch, calls, 0, 0)
    run, updated = subprocess.run, []

    def update_moves_head(args, *a, **kwargs):
        line = [str(word) for word in args]
        if any("update-veri" in word for word in line):
            updated.append(line)
        elif updated and line[:1] == ["git"] and line[3:] == ["rev-parse", "HEAD"]:
            return subprocess.CompletedProcess(line, 0, newest + "\n", "")
        return run(args, *a, **kwargs)

    monkeypatch.setattr(subprocess, "run", update_moves_head)
    run_conductor = importlib.import_module("veri.run_conductor")

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    repins = [(e["event"], e["commit"]) for e in events.records(tmp_path / ".tdd" / "wt" / "4242")]
    assert (code, len(updated), record.read_text(), repins, skip.read_text(),
            [launch["VERI_SKILL_COMMIT"] for launch in launches]) == (
        0, 1, newest + "\n", [("skill-repin", newest)], "refactor\n", [newest])
