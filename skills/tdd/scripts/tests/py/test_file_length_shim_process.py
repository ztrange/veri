"""The case for the file-length.sh shim, run as a real process."""
import pathlib
import subprocess

import pytest

import repo_builder

SCRIPTS = pathlib.Path(__file__).resolve().parents[2]


def lines(count):
    return "x\n" * count


@pytest.mark.process("the file-length.sh shim, and its git calls in a repository built by repo_builder")
def test_6766_file_length_sh_checks_the_files_new_since_the_base_it_is_given(tmp_path):
    repo = repo_builder.new_repo(tmp_path / "repo")
    base = repo_builder.commit_all(repo, "base", **{"old.py": lines(1)})
    repo_builder.commit_all(repo, "add", **{"long.py": lines(301)})
    repo_builder.commit_all(repo, "later", **{"short.py": lines(1)})

    ran = subprocess.run([str(SCRIPTS / "file-length.sh"), base], cwd=repo, capture_output=True, text=True)

    assert (ran.returncode, ran.stdout) == (1, "long.py 301 300\n"), ran.stderr
