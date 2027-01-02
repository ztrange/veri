"""install-links.sh's info/exclude text and its not-a-repository refusal, through the real /bin/sh shim."""
import os
import subprocess
from pathlib import Path

import pytest

from repo_builder import git, new_repo

SHIM = Path(__file__).resolve().parents[2] / "install-links.sh"
OURS = b"".join(b"/.claude/skills/" + n + b"\n" for n in (b"vdev", b"vfile", b"vgroom", b"vhandoff", b"vplan", b"vpm"))

pytestmark = pytest.mark.process("git init of scratch repositories, then install-links.sh run as the /bin/sh shim it is")


def _run(*args, cwd):
    return subprocess.run(["/bin/sh", str(SHIM), *args], cwd=cwd, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def _project(tmp_path, exclude_text):
    project = new_repo((tmp_path / "project").resolve())
    exclude = project / ".git" / "info" / "exclude"
    exclude.parent.mkdir(exist_ok=True)
    exclude.write_bytes(exclude_text)
    return project, exclude


def _link_retired(tmp_path, project, *names):
    """Links at retired names that point where this veri's own links point."""
    probe = new_repo((tmp_path / "probe").resolve())
    assert _run(str(probe), cwd=tmp_path).returncode == 0
    veri_skills = os.path.dirname(os.readlink(probe / ".claude" / "skills" / "vdev"))
    (project / ".claude" / "skills").mkdir(parents=True)
    for name in names:
        os.symlink(os.path.join(veri_skills, name), project / ".claude" / "skills" / name)


@pytest.mark.parametrize("make", [lambda p: p.mkdir(), lambda p: p.write_text("x\n"), lambda p: None],
                         ids=["plain-folder", "file", "missing"])
def test_a_path_that_is_no_git_repository_gets_one_stderr_line_naming_it_and_exit_2(tmp_path, make):
    target = tmp_path.resolve() / "plain"
    make(target)
    done = _run(str(target), cwd=tmp_path)
    assert (done.returncode, done.stdout, done.stderr) == (
        2, "", f"install-links: not a git repository: {target}\n")


def test_a_relative_folder_that_is_no_git_repository_is_named_as_given(tmp_path):
    (tmp_path / "plain").mkdir()
    done = _run("plain", cwd=tmp_path)
    assert (done.returncode, done.stdout, done.stderr) == (2, "", "install-links: not a git repository: plain\n")


def test_with_no_argument_outside_git_the_current_directory_is_named(tmp_path):
    plain = tmp_path.resolve() / "plain"
    plain.mkdir()
    done = _run(cwd=plain)
    assert (done.returncode, done.stdout, done.stderr) == (
        2, "", f"install-links: not a git repository: {plain}\n")


@pytest.mark.parametrize("before, after", [
    (b"", OURS),
    (b"# mine\n*.log\n\nbuild/\n*.log\n", b"# mine\n*.log\n\nbuild/\n*.log\n" + OURS),
    (b"a\n/.claude/skills/vgroom\nb\n/.claude/skills/vdev\n",
     b"a\n/.claude/skills/vgroom\nb\n/.claude/skills/vdev\n"
     b"/.claude/skills/vfile\n/.claude/skills/vhandoff\n/.claude/skills/vplan\n/.claude/skills/vpm\n"),
    (OURS, OURS),
    (b".claude/skills/vdev\n/.claude/skills/vfile \n", b".claude/skills/vdev\n/.claude/skills/vfile \n" + OURS),
    (b"a\n*.log", b"a\n*.log" + OURS),
    (b"a\n/.claude/skills/vdev",
     b"a\n/.claude/skills/vdev/.claude/skills/vfile\n/.claude/skills/vgroom\n/.claude/skills/vhandoff\n"
     b"/.claude/skills/vplan\n/.claude/skills/vpm\n"),
    (b"a\r\n*.log\r\n", b"a\r\n*.log\r\n" + OURS),
    (b"a\n/.claude/skills/vstatus\nb\n", b"a\n/.claude/skills/vstatus\nb\n" + OURS),
], ids=["empty", "other-lines", "some-listed", "all-listed", "near-misses", "unterminated",
        "unterminated-listed", "crlf", "retired-line-without-a-link"])
def test_the_whole_exclude_text_after_a_run(tmp_path, before, after):
    project, exclude = _project(tmp_path, before)
    done = _run(str(project), cwd=tmp_path)
    assert (done.returncode, done.stderr, exclude.read_bytes()) == (0, "", after)


@pytest.mark.parametrize("before, after", [
    (b"# mine\n/.claude/skills/vstatus\n*.log\n\n/.claude/skills/vstop\nbuild/\n/.claude/skills/vready\nz\n",
     b"# mine\n*.log\n\nbuild/\n/.claude/skills/vready\nz\n" + OURS),
    (b"/.claude/skills/vstatus\na\n/.claude/skills/vfile\n/.claude/skills/vstatus\nb",
     b"a\n/.claude/skills/vfile\nb\n"
     b"/.claude/skills/vdev\n/.claude/skills/vgroom\n/.claude/skills/vhandoff\n/.claude/skills/vplan\n"
     b"/.claude/skills/vpm\n"),
    (b"a\r\n/.claude/skills/vstatus\r\nb\r\n", b"a\nb\n" + OURS),
], ids=["other-lines-kept-in-order", "repeated-and-unterminated", "crlf"])
def test_dropping_retired_entries_writes_the_other_exclude_lines_back_in_order(tmp_path, before, after):
    project, exclude = _project(tmp_path, before)
    _link_retired(tmp_path, project, "vstatus", "vstop")
    done = _run(str(project), cwd=tmp_path)
    assert (done.returncode, done.stderr, exclude.read_bytes()) == (0, "", after)


def test_a_repository_with_no_info_directory_gets_an_exclude_file_holding_only_the_links(tmp_path):
    project = tmp_path.resolve() / "project"
    project.mkdir()
    git(project, "init", "-q", "-b", "main", "--template=")
    assert not (project / ".git" / "info").exists()
    done = _run(str(project), cwd=tmp_path)
    assert (done.returncode, done.stderr, (project / ".git" / "info" / "exclude").read_bytes()) == (0, "", OURS)
