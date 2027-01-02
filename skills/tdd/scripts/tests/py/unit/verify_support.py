"""Helpers and constants the in-process cases for veri/verify.py share."""
import os
import pathlib
import subprocess

import pytest


@pytest.fixture(autouse=True)
def no_ambient_leaf_args(monkeypatch):
    monkeypatch.delenv("VERIFY_LEAF_ARGS", raising=False)


BRANCH = ["--branch-base", "0123abc"]  # the run's recorded branch base every phase takes (#4375, #4376)


USAGE = (b"usage: verify.sh [--step '<STEP>'] [--fast-cmd '<CMD>'] [--supersede-base <sha>|--frozen-edit <sha>] [--step-green <sha>]"
         b" --branch-base <sha> <phase> <issue-spec-file> <test-path> [<target-test-id>]"
         b"\n       verify.sh [--step '<STEP>'] --branch-base <sha> pin <issue-spec-file> <test-id>..."
         b"\n       verify.sh --branch-base <sha> test-change <issue-spec-file> <file>::<case>..."
         b"\n       verify.sh --fast-cmd '<CMD>' --branch-base <sha> branch <issue-spec-file>")


def write_inputs(directory):
    directory = pathlib.Path(directory)
    (directory / "tests").mkdir(exist_ok=True)
    (directory / "spec.md").write_text("the behavior spec\n")
    (directory / "tests" / "x.test.sh").write_text("test\n")


def assert_prompt_rendered(directory="."):
    prompts = sorted((pathlib.Path(directory) / ".tdd").glob("verify-*.prompt"))
    assert [b"the behavior spec" in prompt.read_bytes() for prompt in prompts] == [True]


def record(event, *pairs, issue="", step="", phase="green"):
    named = {"name": "verify-" + phase} if event == "verdict" else {}
    return {"issue": issue, "actor": "verifier", "phase": phase, "step": step, "event": event, "attempt": "1",
            "skill_commit": "", **dict(pair.split("=", 1) for pair in pairs), **named}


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


NO_VERDICT = b"I looked around and have no opinion\n"


FAKE_BASE = "3f9a1c0d5e7b4a2896fd01c3b5e7a9d2c4f60812"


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


FAST = ["--fast-cmd", "make unit"]


GREEN_REASON = "Target test and full suite are green."


GREEN = "VERDICT: PASS\nREASON: " + GREEN_REASON
