"""Helpers, constants and the autouse fixture the test_verify_*_process.py files split from test_verify_process.py share."""
import os
import pathlib
import shutil
import subprocess
from pathlib import Path

import pytest

from repo_builder import new_repo, origin_head_at
from test_supervise_process import committed_head


def with_origin_head(work):
    head = committed_head(work)
    origin_head_at(work)
    return head


SCRIPTS = Path(__file__).resolve().parents[2]


def based(repo):
    """`--branch-base` and <repo>'s HEAD, the recorded base every phase takes (#4375, #4376); a hex sha naming no
    commit outside a git repository, where the verifier reads nothing at it."""
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    return ["--branch-base", head or "0000000"]


@pytest.fixture(autouse=True)
def no_ambient_leaf_args(monkeypatch):
    monkeypatch.delenv("VERIFY_LEAF_ARGS", raising=False)


def write_inputs(directory):
    directory = pathlib.Path(directory)
    (directory / "tests").mkdir(exist_ok=True)
    (directory / "spec.md").write_text("the behavior spec\n")
    (directory / "tests" / "x.test.sh").write_text("test\n")


def through_fixture(fake_processes, fake):
    """Hand the local <fake>(args, *rest, **kwargs), which answers with a CompletedProcess, to fake_processes as one callable answer."""
    holder = []

    def answer(line, **kwargs):
        done = holder[0].argvs[-1]
        done = fake(done, **kwargs)
        if not isinstance(done, subprocess.CompletedProcess):
            return 0, done, b""
        return done.returncode, done.stdout, done.stderr

    holder.append(fake_processes.answers({"": answer}))
    return holder[0]


FAKE_BASE = "3f9a1c0d5e7b4a2896fd01c3b5e7a9d2c4f60812"


SPEC = "slugify must lowercase the title and join words with hyphens."


def answering_leaf(monkeypatch, fake_processes, *leaf_outs, supervised=None):
    """Fake the verifier's processes: supervise.sh answers <leaf_outs> in turn, git merge-base FAKE_BASE, git ls-files
    every file under the cwd (a pin's test ids name tracked files), any other git 128."""
    launches = []

    def fake(args, *_, **kwargs):
        words = [str(a) for a in args]
        name = os.path.basename(words[0])
        if name == "git" and "ls-files" in words:
            root = kwargs.get("cwd") or os.getcwd()
            names = sorted(os.path.relpath(os.path.join(top, file), root) for top, _, files in os.walk(root) for file in files)
            return subprocess.CompletedProcess(args, 0, "".join(n + "\0" for n in names).encode(), None)
        if name == "supervise.sh":
            launches.append((words[1], pathlib.Path(words[3]).read_text()))
            if supervised is not None:
                supervised.append(words)
            out = leaf_outs[min(len(launches), len(leaf_outs)) - 1]
            return subprocess.CompletedProcess(args, 0, out if isinstance(out, bytes) else (out + "\n").encode(), None)
        if name == "git" and "merge-base" in words:
            return subprocess.CompletedProcess(args, 0, (FAKE_BASE + "\n").encode(), None)
        return subprocess.CompletedProcess(args, 128 if name == "git" else 0, b"", None)

    through_fixture(fake_processes, fake)
    return launches


def git_state(repo):
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout.decode()

    files = sorted(git("ls-files", "-co", "--exclude-standard").splitlines())
    return ["HEAD " + git("rev-parse", "HEAD").strip()] + [
        "%s %s" % (f, git("hash-object", "--", f).strip()) for f in files]


def git_without_root_read_override(tmp_path, monkeypatch):
    """As uid 0, puts first on PATH a `git` that runs the real one without CAP_DAC_OVERRIDE and CAP_DAC_READ_SEARCH,
    so a mode-000 file the leaf leaves is as unreadable to the git verify.py runs as it is to any other user (#5490);
    as any other user, PATH is left as it is. Out of the bounding set, an exec as root cannot regain them."""
    if os.getuid() != 0:
        return
    bin_dir = tmp_path / "git-without-root-read-override"
    bin_dir.mkdir()
    caps = "-dac_override,-dac_read_search"
    (bin_dir / "git").write_text('#!/bin/sh\nexec setpriv --bounding-set=%s -- %s "$@"\n'
                                 % (caps, os.path.realpath(shutil.which("git"))))
    (bin_dir / "git").chmod(0o755)
    monkeypatch.setenv("PATH", "%s%s%s" % (bin_dir, os.pathsep, os.environ["PATH"]))


def tamper_scratch(tmp_path, monkeypatch, gitignore, tracked, origin=True):
    monkeypatch.setenv("VERI_NO_VERDICT_RETRIES", "0")
    git_without_root_read_override(tmp_path, monkeypatch)
    repo = tmp_path / "repo"
    new_repo(repo)
    for key, value in (("user.name", "veri"), ("user.email", "veri@example.test")):
        subprocess.run(["git", "-C", str(repo), "config", key, value], check=True)
    (repo / "src.txt").write_text("the developer committed this\n")
    (repo / ".gitignore").write_bytes(gitignore)
    for path, text in tracked.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "initial"], check=True)
    if origin:
        subprocess.run(["git", "-C", str(repo), "update-ref", "refs/remotes/origin/main", "HEAD"], check=True)
        subprocess.run(["git", "-C", str(repo), "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"],
                       check=True)
    (tmp_path / "spec.md").write_text(SPEC)
    claude = tmp_path / "claude-mutate"
    claude.write_text('#!/bin/sh\neval "${VERI_TEST_FAKE_MUTATE:-}" >/dev/null 2>&1\nprintf \'%s\' "${VERI_TEST_FAKE_OUT_TEXT:-}"\nexit 0\n')
    claude.chmod(0o755)
    return repo, claude
