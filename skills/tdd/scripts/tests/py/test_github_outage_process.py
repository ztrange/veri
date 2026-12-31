"""Entry-point contract of github-outage.sh: the shim, run from a linked worktree, acts on the main working tree."""
import os
import subprocess

import pytest

from conftest import SCRIPTS

URL = "https://github.com/o/r/pull/3"


def _run(cwd, *args):
    done = subprocess.run([str(SCRIPTS / "github-outage.sh"), *args], cwd=cwd, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    return done.returncode, done.stdout


@pytest.mark.process("github-outage.sh and git in a scratch repository with a linked worktree")
def test_github_outage_sh_from_a_linked_worktree_reads_and_writes_the_main_working_trees_outage_file(tmp_path):
    main, linked = tmp_path / "main", tmp_path / "linked"
    main.mkdir()
    for args in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "i"],
                 ["worktree", "add", "-q", str(linked)]):
        subprocess.run(["git", *args], cwd=main, check=True, stdin=subprocess.DEVNULL, capture_output=True)

    off = _run(linked, "status")
    not_held = _run(linked, "hold", URL)
    refused = _run(linked, "enter", "not-a-url")
    (main / ".tdd").mkdir(exist_ok=True)
    (main / ".tdd" / "github-outage").write_text("Incident\thttps://github.com/o/r/pull/1\n-- held after review --\n")
    held = _run(linked, "hold", URL)

    assert (off, not_held, refused[0], held) == ((3, "mode off\nwait none\n"), (3, ""), 2, (0, "held\n"))
    assert (main / ".tdd" / "github-outage").read_text().endswith(URL + "\n")
    assert not (linked / ".tdd" / "github-outage").exists()


@pytest.mark.process("github-outage.sh and git in a scratch submodule checkout")
def test_github_outage_sh_in_a_submodule_checkout_reads_the_outage_file_of_that_checkout_6671(tmp_path):
    library, superproject = tmp_path / "library", tmp_path / "super"
    for repo in (library, superproject):
        repo.mkdir()
    identity = ["-c", "user.name=t", "-c", "user.email=t@t"]
    for repo, args in ((library, ["init", "-q"]), (library, [*identity, "commit", "-q", "--allow-empty", "-m", "i"]),
                       (superproject, ["init", "-q"]),
                       (superproject, ["-c", "protocol.file.allow=always", "submodule", "add", "-q", str(library), "lib/sub"])):
        subprocess.run(["git", *args], cwd=repo, check=True, stdin=subprocess.DEVNULL, capture_output=True)
    checkout = superproject / "lib" / "sub"
    (checkout / ".tdd").mkdir()
    (checkout / ".tdd" / "github-outage").write_text(URL + "\n")

    assert _run(checkout, "status") == (0, f"mode on\nheld {URL}\nwait none\n")


@pytest.mark.process("github-outage.sh and git in a scratch linked worktree of a bare repository")
def test_github_outage_sh_in_a_linked_worktree_of_a_bare_repository_refuses_6671(tmp_path):
    source, bare, linked = tmp_path / "source", tmp_path / "bare.git", tmp_path / "bwt"
    identity = ["-c", "user.name=t", "-c", "user.email=t@t"]
    for cwd, args in ((tmp_path, ["init", "-q", str(source)]),
                      (source, [*identity, "commit", "-q", "--allow-empty", "-m", "i"]),
                      (tmp_path, ["clone", "-q", "--bare", str(source), str(bare)]),
                      (bare, ["worktree", "add", "-q", str(linked)])):
        subprocess.run(["git", *args], cwd=cwd, check=True, stdin=subprocess.DEVNULL, capture_output=True)

    done = subprocess.run([str(SCRIPTS / "github-outage.sh"), "status"], cwd=linked, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

    assert (done.returncode, done.stdout) == (2, "")
    [line] = done.stderr.splitlines()
    assert line.startswith("github-outage.sh: no main working tree: ")
