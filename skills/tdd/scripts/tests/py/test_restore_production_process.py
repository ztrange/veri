"""Cases for restore-production.sh that start the real entry point and real git."""
import importlib
import os
import shutil
import subprocess

import pytest

from conftest import SCRIPTS

GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True,
                          env={"PATH": __import__("os").environ["PATH"], **GIT_ENV}).stdout


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2495_restore_production_drops_a_rejected_greens_edits_and_keeps_the_reds_test(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "test_new.py").write_text("def test_new():\n    assert False\n")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "src" / "added.py").write_text("EXTRA = 1\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_new.py"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 1\n"
    assert not (repo / "src" / "added.py").exists()
    assert (repo / "test_new.py").read_text() == "def test_new():\n    assert False\n"


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2495_restore_production_keeps_a_tracked_test_the_red_changed(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    (repo / "test_old.py").write_text("def test_old():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "test_old.py").write_text("def test_old():\n    assert True\n\n\ndef test_red():\n    assert False\n")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_old.py"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 1\n"
    assert (repo / "test_old.py").read_text() == "def test_old():\n    assert True\n\n\ndef test_red():\n    assert False\n"


@pytest.mark.process("restore-production.sh run outside any git repository in tmp_path")
def test_issue_2579_restore_production_exits_2_with_gits_stderr_when_git_refuses(tmp_path):
    outside = tmp_path / "not-a-repo"
    outside.mkdir()

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_new.py"], cwd=outside,
                         capture_output=True, text=True,
                         env={**__import__("os").environ, "GIT_CEILING_DIRECTORIES": str(tmp_path)})

    assert ran.returncode == 2, ran.stderr
    assert ran.stderr.startswith("restore-production.sh: ")
    assert "not a git repository" in ran.stderr


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_names_a_partial_restore_when_clean_fails_after_checkout(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "src" / "added.py").write_text("EXTRA = 1\n")
    shim = tmp_path / "bin"
    shim.mkdir()
    (shim / "git").write_text('#!/bin/sh\n[ "$1" = clean ] && { echo "fatal: clean refused" >&2; exit 128; }\n'
                              'exec "%s" "$@"\n' % shutil.which("git"))
    (shim / "git").chmod(0o755)

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_new.py"], cwd=repo,
                         capture_output=True, text=True,
                         env={**__import__("os").environ, "PATH": f"{shim}:{__import__('os').environ['PATH']}"})

    assert (repo / "src" / "prod.py").read_text() == "VALUE = 1\n"
    assert (repo / "src" / "added.py").exists()
    assert ran.returncode == 2, ran.stderr
    assert "partial restore" in ran.stderr
    assert "production" in ran.stderr and "untracked" in ran.stderr


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path with a PATH-first git that fails git checkout")
def test_issue_2579_restore_production_does_not_claim_a_partial_restore_when_checkout_fails(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    stub = _git_failing_on(tmp_path, "checkout")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_new.py"], cwd=repo,
                         capture_output=True, text=True,
                         env={**os.environ, "PATH": stub + ":" + os.environ["PATH"]})

    assert ran.returncode == 2, ran.stderr
    assert "stubbed checkout failure" in ran.stderr
    assert "partial restore" not in ran.stderr


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_leaves_a_dirty_ledger_and_graded_untouched(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".tdd").mkdir(parents=True)
    (repo / "skills" / "tdd").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / ".tdd" / "issue-7.md").write_text("- [ ] step\n")
    (repo / "skills" / "tdd" / "GRADED").write_text("sig-1\n")
    (repo / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / ".tdd" / "issue-7.md").write_text("- [x] step\n")
    (repo / "skills" / "tdd" / "GRADED").write_text("sig-2\n")
    (repo / "prod.py").write_text("VALUE = 2\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_new.py"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert (repo / "prod.py").read_text() == "VALUE = 1\n"
    assert (repo / ".tdd" / "issue-7.md").read_text() == "- [x] step\n"
    assert (repo / "skills" / "tdd" / "GRADED").read_text() == "sig-2\n"


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_refuses_a_pytest_node_id_with_exit_2_and_restores_nothing(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    (repo / "test_old.py").write_text("def test_old():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "test_old.py").write_text("def test_old():\n    assert False\n")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "src" / "added.py").write_text("EXTRA = 1\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_old.py::test_old"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 2, ran.stderr
    assert (repo / "test_old.py").read_text() == "def test_old():\n    assert False\n"
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 2\n"
    assert (repo / "src" / "added.py").read_text() == "EXTRA = 1\n"


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_refuses_a_pathspec_magic_prefix_with_exit_2_and_restores_nothing(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "src" / "added.py").write_text("EXTRA = 1\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), ":(bogus)x"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 2, ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 2\n"
    assert (repo / "src" / "added.py").read_text() == "EXTRA = 1\n"


@pytest.mark.process("restore-production.sh run from a subdirectory of a real git repository in tmp_path")
def test_issue_2579_restore_production_from_a_subdirectory_restores_the_whole_worktree_or_refuses(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "other").mkdir()
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    (repo / "other" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "other" / "prod.py").write_text("VALUE = 2\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "test_new.py"], cwd=repo / "src",
                         capture_output=True, text=True)

    left = (ran.returncode, (repo / "src" / "prod.py").read_text(), (repo / "other" / "prod.py").read_text())
    assert left in [(0, "VALUE = 1\n", "VALUE = 1\n"), (2, "VALUE = 2\n", "VALUE = 2\n")], ran.stderr


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_keeps_an_untracked_test_file_the_red_wrote_outside_the_named_path(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "tests" / "test_named.py").write_text("def test_named():\n    assert False\n")
    (repo / "tests" / "helper_scratch.py").write_text("HELPER = 1\n")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "tests/test_named.py"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 1\n"
    assert (repo / "tests" / "helper_scratch.py").read_text() == "HELPER = 1\n"


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_keeps_a_tracked_test_file_the_red_edited_outside_the_named_path(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "tests").mkdir()
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    (repo / "tests" / "test_named.py").write_text("def test_named():\n    assert True\n")
    (repo / "tests" / "test_other.py").write_text("def test_other():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "tests" / "test_named.py").write_text("def test_named():\n    assert False\n")
    (repo / "tests" / "test_other.py").write_text("def test_other():\n    assert False\n")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "tests/test_named.py"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 1\n"
    assert (repo / "tests" / "test_other.py").read_text() == "def test_other():\n    assert False\n"


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path")
def test_issue_2579_restore_production_keeps_an_untracked_js_test_beside_source(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "foo.js").write_text("exports.v = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "foo.test.js").write_text("test('x', () => {})\n")
    (repo / "src" / "foo.js").write_text("exports.v = 2\n")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "src/named.test.js"], cwd=repo,
                         capture_output=True, text=True)

    assert ran.returncode == 0, ran.stderr
    assert (repo / "src" / "foo.js").read_text() == "exports.v = 1\n"
    assert (repo / "src" / "foo.test.js").read_text() == "test('x', () => {})\n"


def _git_failing_on(tmp_path, subcommand):
    stub = tmp_path / "stub-bin"
    stub.mkdir()
    real = shutil.which("git")
    (stub / "git").write_text(
        '#!/bin/sh\nif [ "$1" = "%s" ]; then echo "fatal: stubbed %s failure" >&2; exit 128; fi\nexec %s "$@"\n'
        % (subcommand, subcommand, real))
    (stub / "git").chmod(0o755)
    return str(stub)


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path with a PATH-first git that fails git diff")
def test_issue_2579_restore_production_exits_2_touching_nothing_when_git_cannot_list_the_test_files(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "test_red.py").write_text("def test_red():\n    assert False\n")
    stub = _git_failing_on(tmp_path, "diff")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "src/other.py"], cwd=repo,
                         capture_output=True, text=True,
                         env={**__import__("os").environ, "PATH": stub + ":" + __import__("os").environ["PATH"]})

    assert ran.returncode == 2, ran.stderr
    assert "stubbed diff failure" in ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 2\n"
    assert (repo / "test_red.py").read_text() == "def test_red():\n    assert False\n"


@pytest.mark.process("restore-production.sh run against a real git repository in tmp_path with a PATH-first git that fails git ls-files")
def test_issue_2579_restore_production_exits_2_touching_nothing_when_git_ls_files_fails(tmp_path):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "src" / "prod.py").write_text("VALUE = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "src" / "prod.py").write_text("VALUE = 2\n")
    (repo / "test_red.py").write_text("def test_red():\n    assert False\n")
    stub = _git_failing_on(tmp_path, "ls-files")

    ran = subprocess.run(["sh", str(SCRIPTS / "restore-production.sh"), "src/other.py"], cwd=repo,
                         capture_output=True, text=True,
                         env={**__import__("os").environ, "PATH": stub + ":" + __import__("os").environ["PATH"]})

    assert ran.returncode == 2, ran.stderr
    assert "stubbed ls-files failure" in ran.stderr
    assert (repo / "src" / "prod.py").read_text() == "VALUE = 2\n"
    assert (repo / "test_red.py").read_text() == "def test_red():\n    assert False\n"


@pytest.mark.process("restore_production run in-process against a real git repository in tmp_path")
def test_issue_6179_restore_production_hands_a_reverted_file_to_the_leaf_user_in_a_cloud_root_run(
        tmp_path, monkeypatch, run_cli):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "src").mkdir()
    git(repo, "init", "-q")
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo / "src" / "lib.py").write_text("LIMIT = 1\n")
    (repo / "tests" / "test_app.py").write_text("def test_app():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "app.py").write_text("VALUE = 2\n")
    (repo / "src" / "lib.py").write_text("LIMIT = 2\n")
    handed = {}

    def record_owner(path, uid, gid, **kwargs):
        if os.path.isfile(path):
            with open(path) as owned:
                handed[os.path.realpath(path)] = (uid, gid, owned.read())

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)

    code, _, err = run_cli(importlib.import_module("veri.restore_production"), ["tests/test_app.py"],
                           env={"CLAUDE_CODE_REMOTE": "true"}, cwd=repo)

    assert code == 0, err
    assert [handed.get(os.path.realpath(repo / name)) for name in ("app.py", "src/lib.py")] == [
        (1000, 1000, "VALUE = 1\n"), (1000, 1000, "LIMIT = 1\n")]


@pytest.mark.process("restore_production run in-process against a real git repository in tmp_path")
@pytest.mark.parametrize("euid, remote", [(1000, "true"), (0, None)], ids=["not-root", "root-not-cloud"])
def test_issue_6179_restore_production_changes_no_ownership_outside_a_cloud_root_run(
        tmp_path, monkeypatch, run_cli, euid, remote):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    git(repo, "init", "-q")
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo / "tests" / "test_app.py").write_text("def test_app():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "app.py").write_text("VALUE = 2\n")
    chowned = []
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda path, *args, **kwargs: chowned.append(path))
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)

    code, _, err = run_cli(importlib.import_module("veri.restore_production"), ["tests/test_app.py"],
                           env={"CLAUDE_CODE_REMOTE": remote} if remote else {}, cwd=repo)

    assert code == 0, err
    assert (repo / "app.py").read_text() == "VALUE = 1\n"
    assert chowned == []


@pytest.mark.process("restore_production run in-process against a real git repository in tmp_path")
def test_issue_6179_restore_production_hands_over_a_reverted_symlink_itself_without_following_it(
        tmp_path, monkeypatch, run_cli):
    repo = tmp_path / "repo"
    outside = tmp_path / "outside"
    (repo / "tests").mkdir(parents=True)
    (outside / "dir").mkdir(parents=True)
    (outside / "file.txt").write_text("outside\n")
    (outside / "dir" / "inner.txt").write_text("outside\n")
    git(repo, "init", "-q")
    links = {"aa_dangling": "../outside/missing", "ab_to_file": "../outside/file.txt", "ac_to_dir": "../outside/dir"}
    for name, target in links.items():
        (repo / name).symlink_to(target)
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo / "tests" / "test_app.py").write_text("def test_app():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    for name in links:
        (repo / name).unlink()
        (repo / name).symlink_to("app.py")
    (repo / "app.py").write_text("VALUE = 2\n")
    handed = {}

    def record_owner(path, uid, gid, *, follow_symlinks=True):
        os.stat(path, follow_symlinks=follow_symlinks)
        reached = os.path.realpath(path) if follow_symlinks else os.path.join(
            os.path.realpath(os.path.dirname(os.path.abspath(path))), os.path.basename(path))
        handed[reached] = (uid, gid)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)
    monkeypatch.setattr(os, "lchown", lambda path, uid, gid: record_owner(path, uid, gid, follow_symlinks=False))

    code, _, err = run_cli(importlib.import_module("veri.restore_production"), ["tests/test_app.py"],
                           env={"CLAUDE_CODE_REMOTE": "true"}, cwd=repo)

    assert code == 0, err
    assert {name: os.readlink(repo / name) for name in links} == links
    assert handed == {os.path.join(os.path.realpath(repo), name): (1000, 1000) for name in [*links, "app.py"]}


@pytest.mark.process("restore_production run in-process against a real git repository in tmp_path")
def test_issue_6179_restore_production_hands_a_recreated_deleted_or_renamed_away_file_to_the_leaf_user(
        tmp_path, monkeypatch, run_cli):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "src").mkdir()
    git(repo, "init", "-q")
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo / "src" / "lib.py").write_text("LIMIT = 1\n")
    (repo / "tests" / "test_app.py").write_text("def test_app():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "app.py").unlink()
    git(repo, "mv", "src/lib.py", "src/moved.py")
    handed = {}

    def record_owner(path, uid, gid, **kwargs):
        if os.path.isfile(path):
            with open(path) as owned:
                handed[os.path.realpath(path)] = (uid, gid, owned.read())

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)

    code, _, err = run_cli(importlib.import_module("veri.restore_production"), ["tests/test_app.py"],
                           env={"CLAUDE_CODE_REMOTE": "true"}, cwd=repo)

    assert code == 0, err
    assert [handed.get(os.path.realpath(repo / name)) for name in ("app.py", "src/lib.py")] == [
        (1000, 1000, "VALUE = 1\n"), (1000, 1000, "LIMIT = 1\n")]


@pytest.mark.process("restore_production run in-process against a real git repository in tmp_path")
def test_issue_6179_restore_production_hands_over_every_reverted_file_when_a_file_became_a_directory(
        tmp_path, monkeypatch, run_cli):
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / "src").mkdir()
    git(repo, "init", "-q")
    (repo / "app.py").write_text("VALUE = 1\n")
    (repo / "src" / "lib.py").write_text("LIMIT = 1\n")
    (repo / "tests" / "test_app.py").write_text("def test_app():\n    assert True\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    (repo / "app.py").unlink()
    (repo / "app.py").mkdir()
    (repo / "app.py" / "inner.py").write_text("INNER = 1\n")
    git(repo, "add", "-A")
    (repo / "src" / "lib.py").write_text("LIMIT = 2\n")
    handed = {}

    def record_owner(path, uid, gid, **kwargs):
        os.stat(path, **kwargs)
        if os.path.isfile(path):
            with open(path) as owned:
                handed[os.path.realpath(path)] = (uid, gid, owned.read())

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)

    code, _, err = run_cli(importlib.import_module("veri.restore_production"), ["tests/test_app.py"],
                           env={"CLAUDE_CODE_REMOTE": "true"}, cwd=repo)

    assert code == 0, err
    assert [handed.get(os.path.realpath(repo / name)) for name in ("app.py", "src/lib.py")] == [
        (1000, 1000, "VALUE = 1\n"), (1000, 1000, "LIMIT = 1\n")]
