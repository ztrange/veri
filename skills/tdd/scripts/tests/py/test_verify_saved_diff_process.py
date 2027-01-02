"""Cases for veri/verify.py that start a real process: the diff saved when a verifier changed a tracked file."""
import importlib
import os
import re
import subprocess

import pytest

from repo_builder import new_repo, origin_head_at
from verify_process_support import (
    based,
    no_ambient_leaf_args,  # noqa: F401
    write_inputs,
)


@pytest.mark.process("a real git scratch repository and a stub verifier leaf that rewrites a tracked file")
def test_main_saves_the_content_diff_of_a_verifier_that_modified_a_tracked_file_under_dot_tdd_named_after_the_leaf_and_names_it_in_the_refusal_1846(
        tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    write_inputs(repo)
    (repo / "tracked.txt").write_text("one\ntwo\nthree\n")
    (repo / ".gitignore").write_text(".tdd/\n")

    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo, stdout=subprocess.PIPE, check=True).stdout

    new_repo(repo)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    origin_head_at(repo)
    expected = []
    verify = importlib.import_module("veri.verify")
    real_start = verify.leaf_tree_guard.start

    def stub_start(args, **kwargs):
        if os.path.basename(str(args[0])) != "supervise.sh":
            return real_start(args, **kwargs)
        (repo / "tracked.txt").write_text("one\nTWO\nthree\n")
        expected.append(git("diff", "HEAD", "--", "tracked.txt"))
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nREASON: ok\n")

    monkeypatch.setattr(verify.leaf_tree_guard, "start", stub_start)

    code = verify.main([*based("."), "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    out = capfd.readouterr().out
    named = [m for m in re.findall(r"\.tdd/verify-green[\w.-]*", out)
             if not m.endswith((".log", ".prompt"))]
    saved = [(repo / m).read_bytes() for m in named if (repo / m).is_file()]
    assert (code, len(named), saved, (repo / "tracked.txt").read_text()) == (
        2, 1, expected, "one\ntwo\nthree\n")


@pytest.mark.process("a real git scratch repository and a stub verifier leaf that changes a tracked binary file")
def test_main_saves_a_binary_change_of_a_verifier_in_a_diff_that_applies_with_binary_1846(
        tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    write_inputs(repo)
    before = bytes([0, 1, 2, 255, 254, 0, 7]) * 40
    after = bytes([0, 9, 8, 255, 0, 0, 3, 128]) * 40
    (repo / "blob.bin").write_bytes(before)
    (repo / ".gitignore").write_text(".tdd/\n")

    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo, stdout=subprocess.PIPE, check=True).stdout

    new_repo(repo)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    origin_head_at(repo)
    verify = importlib.import_module("veri.verify")
    real_start = verify.leaf_tree_guard.start

    def stub_start(args, **kwargs):
        if os.path.basename(str(args[0])) != "supervise.sh":
            return real_start(args, **kwargs)
        (repo / "blob.bin").write_bytes(after)
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nREASON: ok\n")

    monkeypatch.setattr(verify.leaf_tree_guard, "start", stub_start)

    code = verify.main([*based("."), "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    out = capfd.readouterr().out
    named = [m for m in re.findall(r"\.tdd/verify-green[\w.-]*", out)
             if not m.endswith((".log", ".prompt"))]
    applied = None
    if len(named) == 1 and (repo / named[0]).is_file():
        patch = (repo / named[0]).resolve()
        subprocess.run(["git", "apply", "--binary", str(patch)], cwd=repo,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        applied = (repo / "blob.bin").read_bytes()
    assert (code, len(named), applied) == (2, 1, after)


@pytest.mark.process("a real git scratch repository and a stub verifier leaf that rewrites a tracked file and leaves a directory at the diff path")
def test_main_still_refuses_with_2_and_resets_the_tree_saying_the_diff_could_not_be_saved_when_its_path_is_a_directory_1846(
        tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    write_inputs(repo)
    (repo / "tracked.txt").write_text("one\ntwo\nthree\n")
    (repo / ".gitignore").write_text(".tdd/\n")

    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo, stdout=subprocess.PIPE, check=True).stdout

    new_repo(repo)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    origin_head_at(repo)
    verify = importlib.import_module("veri.verify")
    real_start = verify.leaf_tree_guard.start

    def stub_start(args, **kwargs):
        if os.path.basename(str(args[0])) != "supervise.sh":
            return real_start(args, **kwargs)
        (repo / "tracked.txt").write_text("one\nTWO\nthree\n")
        (repo / ".tdd" / "verify-green.diff").mkdir()
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nREASON: ok\n")

    monkeypatch.setattr(verify.leaf_tree_guard, "start", stub_start)

    try:
        code = verify.main([*based("."), "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])
    except OSError as error:
        code = repr(error)

    out = capfd.readouterr().out
    assert (code, "verifier leaf modified the repository" in out,
            bool(re.search(r"diff could not be saved", out)),
            (repo / "tracked.txt").read_text()) == (2, True, True, "one\ntwo\nthree\n")


@pytest.mark.process("a real git scratch repository and a stub verifier leaf that rewrites a tracked file while git diff is made to fail")
def test_main_still_refuses_with_2_saying_the_diff_could_not_be_saved_and_writes_no_diff_when_git_diff_fails_1878(
        tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    write_inputs(repo)
    (repo / "tracked.txt").write_text("one\ntwo\nthree\n")
    (repo / ".gitignore").write_text(".tdd/\n")

    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo, stdout=subprocess.PIPE, check=True).stdout

    new_repo(repo)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    origin_head_at(repo)
    verify = importlib.import_module("veri.verify")
    real_start = verify.leaf_tree_guard.start

    def stub_start(args, **kwargs):
        if os.path.basename(str(args[0])) != "supervise.sh":
            return real_start(args, **kwargs)
        (repo / "tracked.txt").write_text("one\nTWO\nthree\n")
        git("config", "diff.orderFile", str(tmp_path / "no-such-order-file"))
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nREASON: ok\n")

    monkeypatch.setattr(verify.leaf_tree_guard, "start", stub_start)

    code = verify.main([*based("."), "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    out = capfd.readouterr().out
    assert (code, "verifier leaf modified the repository" in out,
            bool(re.search(r"diff could not be saved to \.tdd/verify-green\.diff", out)),
            sorted(p.name for p in (repo / ".tdd").glob("*.diff"))) == (2, True, True, [])


@pytest.mark.process("a real git scratch repository and a stub verifier leaf that rewrites a tracked file while git diff is made to fail over an earlier refusal's diff")
def test_main_removes_an_earlier_refusals_diff_when_this_refusals_diff_could_not_be_saved_1878(
        tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    write_inputs(repo)
    (repo / "tracked.txt").write_text("one\ntwo\nthree\n")
    (repo / ".gitignore").write_text(".tdd/\n")

    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo, stdout=subprocess.PIPE, check=True).stdout

    new_repo(repo)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    origin_head_at(repo)
    (repo / ".tdd").mkdir(exist_ok=True)
    (repo / ".tdd" / "verify-green.diff").write_text("an earlier refusal's diff\n")
    verify = importlib.import_module("veri.verify")
    real_start = verify.leaf_tree_guard.start

    def stub_start(args, **kwargs):
        if os.path.basename(str(args[0])) != "supervise.sh":
            return real_start(args, **kwargs)
        (repo / "tracked.txt").write_text("one\nTWO\nthree\n")
        git("config", "diff.orderFile", str(tmp_path / "no-such-order-file"))
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nREASON: ok\n")

    monkeypatch.setattr(verify.leaf_tree_guard, "start", stub_start)

    code = verify.main([*based("."), "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    out = capfd.readouterr().out
    assert (code, bool(re.search(r"diff could not be saved to \.tdd/verify-green\.diff", out)),
            sorted(p.name for p in (repo / ".tdd").glob("*.diff"))) == (2, True, [])


@pytest.mark.process("a real git scratch repository, a stub verifier leaf that rewrites a tracked file, and a real git apply --check")
def test_main_saves_a_diff_that_passes_git_apply_check_whatever_the_users_prefix_context_and_abbreviation_config_says_1878(
        tmp_path, monkeypatch, capfd):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    (tmp_path / "home").mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    write_inputs(repo)
    (repo / "tracked.txt").write_text("one\ntwo\nthree\nfour\nfive\n")
    (repo / ".gitignore").write_text(".tdd/\n")

    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo, stdout=subprocess.PIPE, check=True).stdout

    new_repo(repo)
    git("add", "-A")
    git("commit", "-q", "-m", "base")
    origin_head_at(repo)
    verify = importlib.import_module("veri.verify")
    real_start = verify.leaf_tree_guard.start

    def stub_start(args, **kwargs):
        if os.path.basename(str(args[0])) != "supervise.sh":
            return real_start(args, **kwargs)
        (repo / "tracked.txt").write_text("one\ntwo\nTHREE\nfour\nfive\n")
        git("config", "diff.noprefix", "true")
        git("config", "diff.context", "0")
        git("config", "core.abbrev", "4")
        return subprocess.CompletedProcess(args, 0, b"VERDICT: PASS\nREASON: ok\n")

    monkeypatch.setattr(verify.leaf_tree_guard, "start", stub_start)

    code = verify.main([*based("."), "--fast-cmd", "make unit", "green", "spec.md", "tests/x.test.sh"])

    capfd.readouterr()
    saved = list((repo / ".tdd").glob("*.diff"))
    checked = None
    if len(saved) == 1:
        checked = subprocess.run(["git", "apply", "--check", str(saved[0])], cwd=repo,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode
    assert (code, len(saved), checked) == (2, 1, 0)
