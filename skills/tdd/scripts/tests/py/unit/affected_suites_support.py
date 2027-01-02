"""Helpers shared by the in-process cases for veri/affected_suites.py."""
import os
import subprocess


def _install(fake_processes, fake_run):
    """Answers every git call through <fake_run>(args, **kwargs), which returns a CompletedProcess, and records it; the
    base commit is veri's own tree (`git cat-file -t <base>:skills/tdd/scripts/tests/py` is `tree`) when the working
    directory holds that directory, as the commit the case's tree stands for would."""
    def answer(line, **kwargs):
        args = fake.argvs[-1]
        if list(args[:3]) == ["git", "cat-file", "-t"]:
            own = args[3].endswith(":skills/tdd/scripts/tests/py") and os.path.isdir("skills/tdd/scripts/tests/py")
            return (0, b"tree\n", b"") if own else (128, b"", b"fatal: not a valid object name\n")
        done = fake_run(args, **kwargs)
        return done.returncode, done.stdout, done.stderr

    fake = fake_processes.answers({"git": answer})
    return fake


def _touch(path):
    path.write_text("")


def fake_git(touched, diff_code=0):
    def run(args, **kwargs):
        if list(args[:2]) == ["git", "rev-parse"]:
            return subprocess.CompletedProcess(args, 0, "abc\n", "")
        if list(args[:3]) == ["git", "diff", "--name-only"] and "--diff-filter=AD" in args:
            return subprocess.CompletedProcess(args, 0, "", "")
        if list(args[:3]) == ["git", "diff", "--name-only"]:
            return subprocess.CompletedProcess(args, diff_code, "".join(f + "\n" for f in touched), "")
        raise AssertionError("unexpected command: %r" % (args,))
    return run


SCRIPTS_REL = "skills/tdd/scripts/"


SUITES = SCRIPTS_REL + "tests/"


def cli_git(touched, unresolvable=None, counted=()):
    def run(args, **kwargs):
        if list(args[:2]) == ["git", "rev-parse"]:
            bad = unresolvable is not None and unresolvable in args[-1]
            return subprocess.CompletedProcess(args, 1 if bad else 0, "" if bad else "abc\n", "")
        if list(args[:3]) == ["git", "diff", "--name-only"] and "--diff-filter=AD" in args:
            return subprocess.CompletedProcess(args, 0, "".join(f + "\n" for f in counted), "")
        if list(args[:3]) == ["git", "diff", "--name-only"]:
            return subprocess.CompletedProcess(args, 0, "".join(f + "\n" for f in touched), "")
        if list(args[:3]) == ["git", "diff", "-U0"]:
            return subprocess.CompletedProcess(args, 1, "", "")
        raise AssertionError("unexpected command: %r" % (args,))
    return run


def plant(root, files):
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


def affected_by(fake_processes, run_cli, affected, tmp_path, touched, files, range_="base..head", counted=()):
    _install(fake_processes, cli_git(touched, counted=counted))
    plant(tmp_path, files)
    return run_cli(affected, [range_], cwd=tmp_path)
