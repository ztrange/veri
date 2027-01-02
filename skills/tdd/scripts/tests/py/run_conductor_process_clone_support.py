"""What the cases split from test_run_conductor_process.py share: the real skill clone, the caller's repository and a claude that records its launch."""
import json
import os
import pathlib
import shutil
import subprocess
import sys

from conftest import SCRIPTS
from run_conductor_process_support import past_the_guards, scratch_tmpdir


def tree_contents(root):
    """Every file and symlink under root but .git, and veri's own root-level .veri-snapshot marker, by relative path: its bytes, or the target it links to."""
    contents = {}
    for path in sorted(pathlib.Path(root).rglob("*")):
        relative = path.relative_to(root)
        if relative.parts[0] == ".git" or relative.parts == (".veri-snapshot",):
            continue
        if path.is_symlink():
            contents[str(relative)] = ("->", os.readlink(path))
        elif path.is_file():
            contents[str(relative)] = path.read_bytes()
    return contents


def git_as_veri(repository):
    """The git argv prefix that runs in repository under a fixed committer identity."""
    return ["git", "-C", str(repository), "-c", "user.name=veri", "-c", "user.email=veri@example.test"]


def load_run_conductor(module_name, skill):
    """The run_conductor module loaded from skill's scripts/veri directory under module_name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(module_name, str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    return run_conductor


def head_commit(repository):
    """The commit repository's HEAD names."""
    return subprocess.run(["git", "-C", str(repository), "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


def skill_clone(tmp_path, monkeypatch, module_name, files, directory="skill", commit=True):
    """A skill directory holding files (path: text, .sh files executable), committed unless commit is False, and its run_conductor module loaded from that directory."""
    past_the_guards(monkeypatch)
    for name in ("VERI_NEW_SKILL", "VERI_SKILL_COMMIT", "VERI_SKILL_CLONE", "VERI_SKILL_REF", "VERI_SKILL_UNPINNED"):
        monkeypatch.delenv(name, raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    skill = tmp_path / directory
    (skill / "scripts" / "veri").mkdir(parents=True)
    # A copy, not a link: a link out of the repository is unpacked by some tars as a plain file holding its target (#5488).
    shutil.copyfile(SCRIPTS / "veri" / "run_conductor.py", skill / "scripts" / "veri" / "run_conductor.py")
    for relative, text in files.items():
        (skill / relative).parent.mkdir(parents=True, exist_ok=True)
        (skill / relative).write_text(text)
        if relative.endswith(".sh"):
            (skill / relative).chmod(0o755)
    if commit:
        git = git_as_veri(skill)
        subprocess.run(["git", "init", "-q", str(skill)], check=True)
        subprocess.run(git + ["add", "-A"], check=True)
        subprocess.run(git + ["commit", "-q", "-m", "the skill commit"], check=True)
    # Importing no longer switches bytecode writing off (only the entry-point run does), so a load here would
    # write a __pycache__ into the skill, in tree_contents but never in the snapshot, whichever case loads first.
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    return skill, load_run_conductor(module_name, skill)


def commit_appended_line(repository, relative, message):
    """Commit to repository a line appended to relative, saying message."""
    with open(repository / relative, "a") as appended:
        appended.write("# " + message + "\n")
    subprocess.run(git_as_veri(repository) + ["commit", "-q", "-am", message], check=True)


def repin_commits(log):
    """The commit of every skill-repin event in the events log at log, none when the log does not exist."""
    if not log.is_file():
        return []
    return [json.loads(line)["commit"] for line in log.read_text().splitlines() if '"skill-repin"' in line]


def clone_behind_origin(tmp_path, remote, relative):
    """A clone of remote at tmp_path/clone, cut before one more commit, appending a line to relative, lands on remote."""
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True)
    commit_appended_line(remote, relative, "a commit that landed on the remote after the clone was cut")
    return clone


def caller_repository(tmp_path, files=None):
    """A committed caller repository at tmp_path/caller holding files (path: text); its commit is empty when there are none."""
    caller = tmp_path / "caller"
    caller.mkdir()
    for relative, text in (files or {}).items():
        (caller / relative).write_text(text)
    subprocess.run(["git", "init", "-q", str(caller)], check=True)
    subprocess.run(git_as_veri(caller) + ["add", "-A"], check=True)
    subprocess.run(git_as_veri(caller) + ["commit", "-q", "--allow-empty", "-m", "base"], check=True)
    return caller


def base_directories(stdin):
    """The base directories the procedure on a launched claude's stdin names."""
    stdin = stdin.decode() if isinstance(stdin, bytes) else stdin
    return [line[len("Base directory for this skill: "):] for line in stdin.splitlines()
            if line.startswith("Base directory for this skill: ")]


def claude_records_per_launch(monkeypatch, record):
    """Fake the launched claude; the returned list gains record(base directory, its call kwargs) per launch."""
    run, seen = subprocess.run, []

    def claude_reads_its_base(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        (base,) = base_directories(kwargs.get("input"))
        seen.append(record(base, kwargs))
        return subprocess.CompletedProcess(args, 0, None, None)

    monkeypatch.setattr(subprocess, "run", claude_reads_its_base)
    return seen


def claude_records_its_base_trees(monkeypatch):
    """Fake the launched claude; the returned list gains the tree under its base directory per launch."""
    return claude_records_per_launch(monkeypatch, lambda base, kwargs: tree_contents(base))


def claude_that_runs(monkeypatch, hook=lambda: None, code=0):
    """Fake the launched claude; the first launch runs hook(), every launch exits code, and the returned list gains (base tree, prompt) per launch."""
    run, seen = subprocess.run, []

    def claude_leaves_its_mark(args, *a, **kwargs):
        if list(args)[:1] != ["fake-claude"]:
            return run(args, *a, **kwargs)
        prompt = kwargs["input"].decode()
        (base,) = base_directories(prompt)
        seen.append((tree_contents(base), prompt))
        if len(seen) == 1:
            hook()
        return subprocess.CompletedProcess(args, code, None, None)

    monkeypatch.setattr(subprocess, "run", claude_leaves_its_mark)
    return seen


def skill_and_caller(tmp_path, monkeypatch, module_name):
    skill, run_conductor = skill_clone(
        tmp_path, monkeypatch, module_name,
        {"SKILL.md": "# the committed procedure\n", "scripts/supervise.sh": "#!/bin/sh\necho the first supervisor\n"})
    return skill, run_conductor, caller_repository(tmp_path)
