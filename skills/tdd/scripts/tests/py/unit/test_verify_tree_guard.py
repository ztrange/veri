"""In-process cases for veri/verify.py: the tamper check around a launch, its snapshot and its restore."""
import importlib
import os
import pathlib
import subprocess

import pytest
from verify_support import (
    BRANCH,
    assert_prompt_rendered,
    no_ambient_leaf_args,  # noqa: F401
    record,
    through_fixture,
    write_inputs,
)


def test_main_snapshots_the_tree_through_a_temporary_index_and_head_around_the_launch_and_returns_2_naming_the_changed_paths_then_head_with_no_verdict_event_or_preservation(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_STEP", "2")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", b"2" * 40 + b"\n"]
    order = []
    updated = []
    indexes = []
    diffed = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        env = dict(kwargs.get("env") or os.environ)
        if os.path.basename(words[0]) == "env":
            words = words[1:]
            while words and "=" in words[0]:
                key, _, value = words.pop(0).partition("=")
                env[key] = value
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            order.append(verb)
            if verb == "update-ref":
                updated.append(words[2])
            if verb in ("add", "write-tree"):
                indexes.append((verb, env.get("GIT_INDEX_FILE")))
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[order.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[order.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                diffed.append(words[2:])
                return subprocess.CompletedProcess(args, 0, b"src.txt\0new.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        order.append(name)
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: REJECT\nbad\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out) == (
        2, "verifier leaf modified the repository — verdict not accepted"
           " (see .tdd/verify-green.log); changed:\nsrc.txt\nnew.txt\nHEAD\n".encode())
    launch = order.index("supervise.sh")
    assert [v for v in order[:launch] if v in ("add", "write-tree", "rev-parse")] == [
        "add", "write-tree", "rev-parse"]
    assert [v for v in order[launch:] if v in ("add", "write-tree", "rev-parse")][:3] == [
        "add", "write-tree", "rev-parse"]
    assert diffed == [["-r", "-z", "--name-only", "--no-commit-id", "a" * 40, "b" * 40]]
    snapshots = indexes[:4]
    assert all(index and not pathlib.Path(index).is_relative_to(tmp_path) for _, index in snapshots)
    assert (snapshots[0][1] == snapshots[1][1], snapshots[2][1] == snapshots[3][1]) == (True, True)
    assert ([r for r in updated if r.startswith("refs/veri/attempts/")], events.records()) == ([], [])


@pytest.mark.parametrize("failing", ["add", "git-missing", "write-tree", "diff-tree"])
def test_main_takes_a_git_call_that_fails_as_no_snapshot_or_no_change_whatever_it_printed_and_returns_the_verdict(
        failing, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if failing == "git-missing":
                raise FileNotFoundError(2, "No such file or directory", "git")
            code = 128 if verb == failing else 0
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, code, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, code, b"src.txt\n", b"")
            return subprocess.CompletedProcess(args, code, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    no_snapshot = failing in ("add", "git-missing", "write-tree")
    assert (code, captured.out, "diff-tree" in verbs, "write-tree" in verbs) == (
        0, b"fine\n", not no_snapshot, failing in ("write-tree", "diff-tree"))


@pytest.mark.parametrize("head_moved", [True, False])
def test_main_restores_a_modified_tree_through_a_fresh_temporary_index_and_a_moved_head_with_update_ref(
        head_moved, tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    trees = [b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    heads = [b"1" * 40 + b"\n", (b"2" if head_moved else b"1") * 40 + b"\n"]
    verbs = []
    indexes = []
    restored = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        env = dict(kwargs.get("env") or os.environ)
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if verb in ("add", "write-tree", "read-tree"):
                indexes.append((verb, env.get("GIT_INDEX_FILE")))
            if verb in ("read-tree", "update-ref"):
                restored.append(words[1:])
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, trees[verbs.count("write-tree") - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, heads[verbs.count("rev-parse") - 1], b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    capfdbinary.readouterr()
    expected = [["read-tree", "-u", "--reset", "a" * 40]]
    if head_moved:
        expected.append(["update-ref", "HEAD", "1" * 40])
    assert (code, restored) == (2, expected)
    snapshot_indexes = {index for verb, index in indexes if verb == "write-tree"}
    read_tree_index = [index for verb, index in indexes if verb == "read-tree"][0]
    assert read_tree_index and read_tree_index not in snapshot_indexes
    assert not pathlib.Path(read_tree_index).is_relative_to(tmp_path)


def test_main_runs_the_tamper_check_after_a_relaunchs_launch_and_refuses_a_relaunched_leaf_that_modified_the_repository(
        tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    trees = [b"a" * 40 + b"\n", b"a" * 40 + b"\n", b"b" * 40 + b"\n"]
    leaf_outs = [b"no verdict here\n", b"VERDICT: PASS\nfine\n"]
    supervised = []
    writes = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            if verb == "write-tree":
                writes.append(verb)
                return subprocess.CompletedProcess(args, 0, trees[min(len(writes), 3) - 1], b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                out = b"src.txt\0" if words[-2] != words[-1] else b""
                return subprocess.CompletedProcess(args, 0, out, b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            supervised.append(words)
            return subprocess.CompletedProcess(args, 0, leaf_outs[len(supervised) - 1], None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, len(supervised), captured.out, events.records()) == (
        2, 2, "verifier leaf modified the repository — verdict not accepted"
              " (see .tdd/verify-green.log); changed:\nsrc.txt\n".encode(),
        [record("relaunch", "cause=no-verdict")])


@pytest.mark.parametrize("where", ["not-a-repository", "git-missing", "add-fails"])
def test_main_outside_a_repository_without_git_or_with_a_failing_add_takes_no_snapshot_runs_no_tamper_check_or_preservation_and_returns_the_verdict(
        where, tmp_path, monkeypatch, capfdbinary, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_STEP", "2")
    verbs = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            verbs.append(verb)
            if where == "git-missing":
                raise FileNotFoundError(2, "No such file or directory", "git")
            if where == "not-a-repository" or verb == "add":
                return subprocess.CompletedProcess(args, 128, b"", b"fatal: not a git repository\n")
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, b"a" * 40 + b"\n", b"")
            if verb == "rev-parse":
                return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
            if verb == "diff-tree":
                return subprocess.CompletedProcess(args, 0, b"src.txt\0", b"")
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: REJECT\nbad\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out) == (1, b"bad\n")
    assert [v for v in verbs if v in ("write-tree", "diff-tree", "read-tree", "update-ref")] == []
    assert events.records() == [record("verdict", "verdict=REJECT", "reason=bad", issue="7", step="2")]


def test_4221_main_names_on_the_verdict_event_the_tree_the_guard_took_before_the_leaf_it_judged(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "7")
    monkeypatch.setenv("VERI_STEP", "2")

    def fake(args, *_, **__):
        words = [w for w in (str(a) for a in args) if os.path.basename(w) != "env" and "=" not in w]
        name = os.path.basename(words[0])
        if name == "git" and words[1] == "write-tree":
            return subprocess.CompletedProcess(args, 0, b"c" * 40 + b"\n", b"")
        if name == "git" and words[1] == "rev-parse":
            return subprocess.CompletedProcess(args, 0, b"1" * 40 + b"\n", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    assert (code, events.records()) == (
        0, [record("verdict", "verdict=PASS", "reason=fine", "tree=" + "c" * 40, issue="7", step="2")])


def test_main_in_a_repository_with_no_commit_reports_a_leaf_that_commits_as_head_and_makes_no_update_ref_call(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    heads = [subprocess.CompletedProcess([], 128, b"", b"fatal: Needed a single revision\n"),
             subprocess.CompletedProcess([], 0, b"2" * 40 + b"\n", b"")]
    reads = []
    updated = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        if os.path.basename(words[0]) == "env":
            words = [w for w in words[1:] if "=" not in w]
        name = os.path.basename(words[0])
        if name == "git":
            verb = words[1]
            if verb == "update-ref":
                updated.append(words[1:])
            if verb == "write-tree":
                return subprocess.CompletedProcess(args, 0, b"a" * 40 + b"\n", b"")
            if verb == "rev-parse":
                reads.append(verb)
                return heads[min(len(reads), 2) - 1]
            return subprocess.CompletedProcess(args, 0, b"", b"")
        if name == "supervise.sh":
            return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nfine\n", None)
        return subprocess.CompletedProcess(args, 0, b"", b"")

    through_fixture(fake_processes, fake)
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    assert_prompt_rendered()

    captured = capfdbinary.readouterr()
    assert (code, captured.out, updated) == (
        2, "verifier leaf modified the repository — verdict not accepted"
           " (see .tdd/verify-green.log); changed:\nHEAD\n".encode(), [])
