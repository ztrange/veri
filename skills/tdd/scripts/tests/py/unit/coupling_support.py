"""Helpers shared by the test_coupling*.py files: the git answers of a run and a tree writer."""
import os


def range_git(fake_processes, changed, tracked=()):
    """Answers the git calls of a run: the base resolves, `diff --name-only` names <changed>, and `ls-files` lists
    <tracked> as the files git does not ignore."""
    def answer(line, **kwargs):
        if line.startswith("git rev-parse --show-toplevel"):
            return 0, os.getcwd() + "\n", ""
        if line.startswith("git rev-parse"):
            return 0, "abc\n", ""
        if line.startswith("git diff"):
            return 0, "".join(f + "\0" for f in changed), ""
        if line.startswith("git ls-files"):
            return 0, "".join(f + "\0" for f in tracked), ""
        raise AssertionError("unexpected command: %s" % line)

    return fake_processes.answers({"git": answer})


def write(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
