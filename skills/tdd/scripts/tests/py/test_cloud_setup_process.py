"""Entry-point contract cases for cloud-setup.sh, the shim over veri/cloud_setup.py."""
import hashlib
import importlib
import os
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo, origin_head_at
from stub_script import write_stub


@pytest.mark.process("cloud-setup.sh started for real with a python3 reporting 3.11.9 first on PATH and no venv")
def test_its_shim_runs_its_module_on_a_python3_below_the_floor(tmp_path):
    fake, venv, started = tmp_path / "fake", tmp_path / "venv", tmp_path / "started"
    fake.mkdir()
    venv.mkdir()
    write_stub(fake / "python3",
               'case "$1 $2" in "-c import platform"*) echo 3.11.9; exit 0 ;; esac\n'
               'if [ "$1" = --version ]; then echo "Python 3.11.9"; exit 0; fi\n'
               'printf "%%s\\n" "$1" >>"%s"\n'
               'exec "%s" "$@"\n' % (started, sys.executable))
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_REMOTE"}
    env.update(PATH=os.pathsep.join((str(fake), os.environ["PATH"])), VERI_VENV=str(venv))

    ran = subprocess.run([str(SCRIPTS / "cloud-setup.sh")], env=env, stdin=subprocess.DEVNULL,
                         capture_output=True, text=True)

    scripts_started = started.read_text().splitlines() if started.exists() else []
    assert (ran.returncode, ran.stdout, ran.stderr, scripts_started) == (
        0, "", "", [str(SCRIPTS / "veri" / "cloud_setup.py")])


@pytest.mark.process("real git: a clone with no refs/remotes/origin/HEAD, of an origin whose default branch is trunk")
def test_6495_in_a_cloud_session_it_sets_a_clones_missing_origin_head_to_origins_default_branch(
        tmp_path, run_cli, monkeypatch):
    cloud_setup = importlib.import_module("veri.cloud_setup")
    origin, clone, venv = new_repo(tmp_path / "origin", "trunk"), tmp_path / "clone", tmp_path / "venv"
    lock = "pytest\n"
    commit_all(origin, "lock", **{"requirements-dev.txt": lock})
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    git(clone, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    venv.mkdir()
    (venv / ".veri-lock-sha256").write_text(hashlib.sha256(lock.encode()).hexdigest())
    monkeypatch.setattr(cloud_setup, "ROOT", str(clone))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)},
                             cwd=tmp_path)

    assert code == 0, err
    assert git(clone, "for-each-ref", "--format=%(symref)", "refs/remotes/origin/HEAD") == "refs/remotes/origin/trunk"


@pytest.mark.process("real git: a clone with refs/remotes/origin/HEAD naming trunk, of an origin whose default branch moved to other")
def test_6495_in_a_cloud_session_it_keeps_a_clones_set_origin_head_when_origins_default_branch_is_another(
        tmp_path, run_cli, monkeypatch):
    cloud_setup = importlib.import_module("veri.cloud_setup")
    origin, clone, venv = new_repo(tmp_path / "origin", "trunk"), tmp_path / "clone", tmp_path / "venv"
    lock = "pytest\n"
    commit_all(origin, "lock", **{"requirements-dev.txt": lock})
    git(origin, "branch", "other")
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    git(origin, "symbolic-ref", "HEAD", "refs/heads/other")
    venv.mkdir()
    (venv / ".veri-lock-sha256").write_text(hashlib.sha256(lock.encode()).hexdigest())
    monkeypatch.setattr(cloud_setup, "ROOT", str(clone))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)},
                             cwd=tmp_path)

    assert code == 0, err
    assert git(clone, "for-each-ref", "--format=%(symref)", "refs/remotes/origin/HEAD") == "refs/remotes/origin/trunk"


@pytest.mark.process("real git: a target repository's clone of an origin, and a second repository standing in for veri's")
@pytest.mark.parametrize("ref", ["missing", "set"])
def test_6801_in_a_cloud_session_run_from_another_repository_it_leaves_that_repositorys_origin_head_naming_trunk(
        tmp_path, run_cli, monkeypatch, ref):
    cloud_setup = importlib.import_module("veri.cloud_setup")
    origin, target = new_repo(tmp_path / "origin", "trunk"), tmp_path / "target"
    veri, venv = new_repo(tmp_path / "veri"), tmp_path / "venv"
    commit_all(origin, "base", allow_empty=True)
    git(origin, "branch", "other")
    git(tmp_path, "clone", "-q", str(origin), str(target))
    git(target, "checkout", "-q", "-b", "work")
    if ref == "missing":
        git(target, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    else:
        git(origin, "symbolic-ref", "HEAD", "refs/heads/other")
    lock = "pytest\n"
    commit_all(veri, "lock", **{"requirements-dev.txt": lock})
    origin_head_at(veri)
    venv.mkdir()
    (venv / ".veri-lock-sha256").write_text(hashlib.sha256(lock.encode()).hexdigest())
    monkeypatch.setattr(cloud_setup, "ROOT", str(veri))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.delenv("CLAUDE_ENV_FILE", raising=False)

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)},
                             cwd=target)

    assert code == 0, err
    assert git(target, "for-each-ref", "--format=%(symref)", "refs/remotes/origin/HEAD") == "refs/remotes/origin/trunk"


@pytest.mark.process("real git: a target repository whose origin names no default branch, and a second repository standing in for veri's")
def test_6801_in_a_cloud_session_run_from_a_repository_whose_origin_names_no_default_branch_it_exits_2_naming_ref_and_repository(
        tmp_path, run_cli, monkeypatch):
    cloud_setup = importlib.import_module("veri.cloud_setup")
    origin, target = new_repo(tmp_path / "origin", "trunk"), tmp_path / "target"
    veri, venv = new_repo(tmp_path / "veri"), tmp_path / "venv"
    commit_all(origin, "base", allow_empty=True)
    git(origin, "symbolic-ref", "HEAD", "refs/heads/gone")
    git(tmp_path, "clone", "-q", str(origin), str(target))
    lock = "pytest\n"
    commit_all(veri, "lock", **{"requirements-dev.txt": lock})
    origin_head_at(veri)
    venv.mkdir()
    (venv / ".veri-lock-sha256").write_text(hashlib.sha256(lock.encode()).hexdigest())
    monkeypatch.setattr(cloud_setup, "ROOT", str(veri))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.delenv("CLAUDE_ENV_FILE", raising=False)
    assert git(target, "for-each-ref", "refs/remotes/origin/HEAD") == ""

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)},
                             cwd=target)

    lines = err.splitlines()
    assert (code, out, len(lines)) == (2, "", 1), err
    assert "refs/remotes/origin/HEAD" in lines[0]
    assert str(target) in lines[0]


@pytest.mark.process("real git: a target repository whose only remote is upstream, and a second repository standing in for veri's")
def test_6801_in_a_cloud_session_run_from_a_repository_with_no_origin_remote_it_exits_0_leaving_it_alone(
        tmp_path, run_cli, monkeypatch):
    cloud_setup = importlib.import_module("veri.cloud_setup")
    upstream, target = new_repo(tmp_path / "upstream", "trunk"), new_repo(tmp_path / "target")
    veri, venv = new_repo(tmp_path / "veri"), tmp_path / "venv"
    commit_all(upstream, "base", allow_empty=True)
    commit_all(target, "base", allow_empty=True)
    git(target, "remote", "add", "upstream", str(upstream))
    lock = "pytest\n"
    commit_all(veri, "lock", **{"requirements-dev.txt": lock})
    origin_head_at(veri)
    venv.mkdir()
    (venv / ".veri-lock-sha256").write_text(hashlib.sha256(lock.encode()).hexdigest())
    monkeypatch.setattr(cloud_setup, "ROOT", str(veri))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.delenv("CLAUDE_ENV_FILE", raising=False)
    before = (git(target, "for-each-ref"), (target / ".git" / "config").read_text())

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)},
                             cwd=target)

    assert (code, out, err) == (0, "", "")
    assert (git(target, "for-each-ref"), (target / ".git" / "config").read_text()) == before


@pytest.mark.process("real git: a target repository's clone and a clone standing in for veri's, each of its own origin")
def test_6801_in_a_cloud_session_run_from_a_repository_with_an_origin_it_still_sets_veris_clones_missing_origin_head(
        tmp_path, run_cli, monkeypatch):
    cloud_setup = importlib.import_module("veri.cloud_setup")
    origin, target = new_repo(tmp_path / "origin", "trunk"), tmp_path / "target"
    veri_origin, veri = new_repo(tmp_path / "veri-origin", "stable"), tmp_path / "veri"
    venv = tmp_path / "venv"
    lock = "pytest\n"
    commit_all(origin, "base", allow_empty=True)
    commit_all(veri_origin, "lock", **{"requirements-dev.txt": lock})
    for source, clone in ((origin, target), (veri_origin, veri)):
        git(tmp_path, "clone", "-q", str(source), str(clone))
        git(clone, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    venv.mkdir()
    (venv / ".veri-lock-sha256").write_text(hashlib.sha256(lock.encode()).hexdigest())
    monkeypatch.setattr(cloud_setup, "ROOT", str(veri))
    monkeypatch.setattr(os, "geteuid", lambda: 1000)
    monkeypatch.delenv("CLAUDE_ENV_FILE", raising=False)

    code, out, err = run_cli(cloud_setup, [], env={"CLAUDE_CODE_REMOTE": "true", "VERI_VENV": str(venv)},
                             cwd=target)

    assert code == 0, err
    heads = [git(repo, "for-each-ref", "--format=%(symref)", "refs/remotes/origin/HEAD") for repo in (veri, target)]
    assert heads == ["refs/remotes/origin/stable", "refs/remotes/origin/trunk"]
