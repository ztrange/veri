"""merge-lock.sh gate's usage guard in veri/merge_lock.py."""
import os

from veri import merge_lock

USAGE = "usage: merge-lock.sh gate [--keep] --pid <pid> [--owner <token>] -- <cmd>"


def test_2414_gate_refuses_a_pid_that_is_not_a_positive_integer_without_running_the_command(
        tmp_path, capsys, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"git rev-parse --path-format=absolute --git-common-dir": (0, f"{tmp_path}/.git\n", "")})
    outcomes = {}
    for args in (["--pid", "--", "true"], ["--pid", "abc", "--", "true"], ["--keep", "--pid", "0", "--", "true"]):
        code = merge_lock.main(["gate", *args])
        err = capsys.readouterr().err
        outcomes[tuple(args)] = (code, USAGE in err)
    assert outcomes == {a: (2, True) for a in outcomes}
    assert [c for c in fake.calls if "true" in c] == []
    assert not (tmp_path / ".tdd").exists()


def test_4373_gate_with_no_lock_exits_2_without_running_the_command(tmp_path, capsys, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"git rev-parse --path-format=absolute --git-common-dir": (0, f"{tmp_path}/.git\n", "")})
    lock = tmp_path / ".tdd" / "merge.lock"
    code = merge_lock.main(["gate", "--keep", "--pid", "4242", "--owner", "tok", "--", "true"])
    err = capsys.readouterr().err
    assert (code, [c for c in fake.calls if "true" in c], "no merge lock is held; true not run" in err, lock.exists()) == (2, [], True, False)


def test_4373_gate_with_a_lock_held_by_another_pid_or_owner_exits_2_without_running_the_command_naming_the_holder(
        tmp_path, capsys, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"git rev-parse --path-format=absolute --git-common-dir": (0, f"{tmp_path}/.git\n", ""),
                                   "ps -o lstart=": (0, "t\n", ""), "true": (0, "", "")})
    me = str(os.getpid())
    lock = str(tmp_path / ".tdd" / "merge.lock")
    merge_lock.main(["take", "--pid", me, "--owner", "token-a"])
    capsys.readouterr()
    outcomes = {}
    for name, caller in (("other pid", ["--pid", str(int(me) + 1), "--owner", "token-a"]),
                         ("other owner", ["--pid", me, "--owner", "token-b"]),
                         ("no owner", ["--pid", me])):
        code = merge_lock.main(["gate", "--keep", *caller, "--", "true"])
        err = capsys.readouterr().err
        outcomes[name] = (code, f"{me} " in err and "token-a" in err, os.path.isdir(lock))
    assert outcomes == {n: (2, True, True) for n in outcomes}
    assert [c for c in fake.calls if "true" in c] == []


def test_4373_gate_with_a_lock_whose_holder_record_is_missing_or_empty_exits_2_without_running_the_command(
        tmp_path, capsys, monkeypatch, fake_processes):
    outcomes = {}
    for name, record_text in (("missing", None), ("empty", "")):
        root = tmp_path / name
        monkeypatch.chdir(tmp_path)
        fake = fake_processes.answers({"git rev-parse --path-format=absolute --git-common-dir": (0, f"{root}/.git\n", ""),
                                       "true": (0, "", "")})
        lock = root / ".tdd" / "merge.lock"
        lock.mkdir(parents=True)
        if record_text is not None:
            (lock / "holder").write_text(record_text)
        code = merge_lock.main(["gate", "--pid", "4242", "--", "true"])
        err = capsys.readouterr().err
        outcomes[name] = (code, "unreadable holder record" in err and "true not run" in err, lock.is_dir(),
                          [c for c in fake.calls if "true" in c])
    assert outcomes == {n: (2, True, True, []) for n in outcomes}


def test_6362_gate_keep_without_an_owner_runs_its_command_under_a_lock_its_pid_took_with_pr_and_no_owner_token(
        tmp_path, capsys, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({"git rev-parse --path-format=absolute --git-common-dir": (0, f"{tmp_path}/.git\n", ""),
                                   "ps -o lstart=": (0, "t\n", ""), "true": (0, "", "")})
    me = str(os.getpid())
    lock = tmp_path / ".tdd" / "merge.lock"
    taken = merge_lock.main(["take", "--pid", me, "--pr", "347"])
    code = merge_lock.main(["gate", "--keep", "--pid", me, "--", "true"])
    assert (taken, code, len([c for c in fake.calls if "true" in c]), lock.is_dir()) == (0, 0, 1, True)
