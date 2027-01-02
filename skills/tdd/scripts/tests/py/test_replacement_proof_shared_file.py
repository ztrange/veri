"""In-process cases for veri/replacement_proof.py: a ready group that extends a component an earlier group created."""
import importlib

import pytest

from replacement_proof_support import (
    MIGRATE_DONE,
    MIGRATE_OPEN,
    REPLACEMENT_DONE,
    SEAM_DONE,
    make_fed_commits,
)


@pytest.fixture
def fed_commits(fed_commits, fake_processes, tmp_path):
    return make_fed_commits(fed_commits, fake_processes, tmp_path)


def test_6916_files_also_prints_the_component_file_the_ready_group_extended_that_an_earlier_group_added(
    tmp_path, run_cli, fed_commits, fake_processes
):
    replacement_proof = importlib.import_module("veri.replacement_proof")
    repo = fed_commits(branch="tdd/7-x")
    records = tmp_path / ".tdd"
    records.mkdir()
    (tmp_path / "tests").mkdir()
    ledger = records / "issue-7.md"
    lines = [
        SEAM_DONE,
        REPLACEMENT_DONE,
        MIGRATE_DONE.replace("the callers", "the first callers"),
        SEAM_DONE.replace("parse", "dump"),
        REPLACEMENT_DONE.replace("reads", "writes"),
        REPLACEMENT_DONE.replace("reads", "drops"),
        MIGRATE_OPEN,
    ]
    opened = [line.replace("[x]", "[ ]").split(" ⟂ ")[0].rstrip("\n") + "\n" for line in lines]

    def commit(done, *written, gone=()):
        ledger.write_text("".join(lines[:done] + opened[done:]), encoding="utf-8")
        for path in written:
            (tmp_path / path).write_text(f"# {path} after {done}\n", encoding="utf-8")
        for path in gone:
            (tmp_path / path).unlink()
        repo.add(".tdd/issue-7.md", *written, *gone)
        repo.commit(f"step {done}")

    commit(0, "existing.py")
    commit(1)
    commit(2, "component.py", "kept.py", "pinned.py", "dropped.py", "existing.py", "tests/test_component.py")
    commit(3, "caller.py")
    commit(4, "pinned.py")
    commit(5, "component.py", "own.py", "dropped.py", "existing.py", "caller.py", "tests/test_component.py")
    commit(6, gone=("dropped.py",))
    (records / "issue-7-preflight").write_text(f"worktree={tmp_path}\n", encoding="utf-8")

    def tree(rev):
        name = rev.rstrip("^").removesuffix("~1")
        number = int((repo.head if name == "HEAD" else name)[1:]) - (name != rev)
        return repo.snapshots[f"c{number}"][1]

    def listed(line, paths):
        end = "\0" if " -z " in line else "\n"
        return 0, "".join(path + end for path in sorted(paths)), ""

    def diff(line, **kwargs):
        words = line.split()
        revs = [word for part in words[2:] for word in part.split("..") if word[:1] == "c" or word[:4] == "HEAD"]
        before, after = tree(revs[0]), tree(revs[1])
        changed = {path: "A" if path not in before else "D" if path not in after else "M"
                   for path in set(before) | set(after) if before.get(path) != after.get(path)}
        wanted = next((word.split("=")[1] for word in words if word.startswith("--diff-filter=")), "AMD")
        return listed(line, [path for path, kind in changed.items() if kind in wanted])

    fake_processes.answers({
        **repo.git_answers(),
        "git diff-tree": diff,
        "git diff": diff,
        "git ls-tree": lambda line, **kwargs: listed(
            line, tree(next(word for word in line.split() if word == "HEAD" or word[1:2].isdigit()))),
    })

    code, out, _ = run_cli(replacement_proof, ["7", "--files"], cwd=tmp_path)

    assert (code, sorted(out.splitlines())) == (0, ["component.py", "own.py"])
