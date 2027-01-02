"""run_line.run_lines: its `changed` command run for real by `sh`."""
import importlib
import shlex
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo
from stub_script import write_stub


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_skips_a_path_no_runner_owns_and_says_so_on_its_last_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "PASS $1";; *) echo "no runner owns $1" >&2; exit 2;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 0, ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert "docs/audits/look.spec.ts" in last and "skipped" in last and "no runner owns" in last, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_keeps_exit_2_for_a_path_refused_for_another_reason(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "PASS $1";; *) echo "cannot load $1" >&2; exit 2;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    assert ran.stdout.splitlines() == ["cannot load docs/audits/look.spec.ts", "PASS src/a.test.ts"], ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_keeps_exit_1_for_a_failing_suite_that_prints_the_no_runner_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "PASS $1";; *) echo "no runner owns $1" >&2; exit 1;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_exits_1_for_a_failing_suite_beside_a_path_no_runner_owns(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh",
               'case $1 in src/*) echo "FAIL $1"; exit 1;; *) echo "no runner owns $1" >&2; exit 2;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout
    assert ran.stdout.splitlines()[-2:] == ["FAIL src/a.test.ts",
                                            "skipped, no runner owns: docs/audits/look.spec.ts"], ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub one-test-file command")
def test_6123_changed_run_with_no_path_any_runner_owns_answers_as_no_result(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\n')
    write_stub(tmp_path / "one.sh", 'echo "no runner owns $1" >&2; exit 2\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts scripts/old.spec.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert "no result" in last and "no path had a runner" in last, ran.stdout


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then quiet_prefix over its linked worktrees")
def test_in_a_runs_worktree_the_quiet_command_is_the_one_the_two_files_give_at_the_recorded_branch_base_6840(tmp_path):
    def files(prefix):
        return {"veri.toml": "[commands]\nquiet = '%s-toml'\n" % prefix,
                "CLAUDE.md": "veri: quiet test files: %s-claude\n" % prefix}

    main = new_repo(tmp_path / "main")
    neither = commit_all(main, "no quiet command", **{"CLAUDE.md": "# notes\n"})
    line_only = commit_all(main, "a quiet line", **{"CLAUDE.md": files("base")["CLAUDE.md"]})
    both = commit_all(main, "both quiet commands", **files("base"))
    run_line = importlib.import_module("veri.run_line")
    commands = ["%s-%s" % (prefix, source) for prefix in ("base", "branch", "uncommitted")
                for source in ("toml", "claude")]
    seen = {}
    for number, base in (("7", both), ("8", line_only), ("9", neither)):
        wt = main / ".tdd" / "wt" / number
        git(main, "worktree", "add", "-q", "-b", "tdd/%s-x" % number, str(wt), base)
        commit_all(wt, "the branch's own quiet commands", **files("branch"))
        for name, text in files("uncommitted").items():
            (wt / name).write_text(text)
        (main / ".tdd" / ("issue-%s-branch-base" % number)).write_text(base + "\n")
        prefix = run_line.quiet_prefix(str(wt))
        seen[number] = prefix and [command for command in commands if command in prefix[2]]

    assert seen == {"7": ["base-toml"], "8": ["base-claude"], "9": None}


@pytest.mark.process("git init and commit run for real in a scratch repository, then run_lines at commits of it")
def test_run_lines_with_a_branch_base_takes_the_one_file_command_of_the_veri_toml_that_commit_holds_6840(tmp_path):
    def files(prefix):
        return {"veri.toml": "[commands]\none_file = '%s-toml \"$1\"'\n" % prefix,
                "CLAUDE.md": 'veri: one test file: %s-claude "$1"\n' % prefix}

    repo = new_repo(tmp_path)
    line_only = commit_all(repo, "a one-test-file line", **{"CLAUDE.md": files("base")["CLAUDE.md"]})
    both = commit_all(repo, "both one-test-file commands", **files("base"))
    commit_all(repo, "the branch's own commands", **files("branch"))
    for name, text in files("uncommitted").items():
        (repo / name).write_text(text)
    run_line = importlib.import_module("veri.run_line")

    seen = {held: shlex.split(run_line.run_lines(str(repo), base)[1].decode())[2]
            for held, base in (("both", both), ("line_only", line_only))}

    assert seen == {"both": 'base-toml "$1"', "line_only": 'base-claude "$1"'}


@pytest.mark.process("git init and commit run for real in a scratch repository, then run_lines at commits of it")
def test_run_lines_with_a_branch_base_runs_the_quiet_command_of_the_veri_toml_that_commit_holds_6840(tmp_path):
    def files(prefix):
        return {"veri.toml": "[commands]\nquiet = '%s-toml'\n" % prefix,
                "CLAUDE.md": "veri: quiet test files: %s-claude\n" % prefix}

    repo = new_repo(tmp_path)
    line_only = commit_all(repo, "a quiet line", **{"CLAUDE.md": files("base")["CLAUDE.md"]})
    both = commit_all(repo, "both quiet commands", **files("base"))
    commit_all(repo, "the branch's own quiet commands", **files("branch"))
    for name, text in files("uncommitted").items():
        (repo / name).write_text(text)
    run_line = importlib.import_module("veri.run_line")
    commands = ["%s-%s" % (prefix, source) for prefix in ("base", "branch", "uncommitted")
                for source in ("toml", "claude")]

    seen = {}
    for held, base in (("both", both), ("line_only", line_only)):
        script = shlex.split(run_line.run_lines(str(repo), base)[0].decode())[2]
        seen[held] = [command for command in commands if command in script]

    assert seen == {"both": ["base-toml"], "line_only": ["base-claude"]}


@pytest.mark.process("git init and commit run for real in a scratch repository, then full_line at commits of it")
def test_full_line_with_a_branch_base_is_the_all_command_of_the_veri_toml_that_commit_holds_6840(tmp_path):
    def files(prefix):
        return {"veri.toml": "[commands]\nall = '%s-toml'\n" % prefix,
                "CLAUDE.md": "veri: all tests: %s-claude\n" % prefix}

    repo = new_repo(tmp_path)
    line_only = commit_all(repo, "an all-tests line", **{"CLAUDE.md": files("base")["CLAUDE.md"]})
    both = commit_all(repo, "both all-tests commands", **files("base"))
    commit_all(repo, "the branch's own commands", **files("branch"))
    for name, text in files("uncommitted").items():
        (repo / name).write_text(text)
    run_line = importlib.import_module("veri.run_line")

    seen = {held: run_line.full_line(str(repo), base) for held, base in (("both", both), ("line_only", line_only))}

    assert seen == {"both": b"base-toml", "line_only": b"base-claude"}


@pytest.mark.process("git init and commit run for real in a scratch repository, then run_lines at commits of it")
def test_run_lines_with_a_branch_base_and_no_one_file_command_fall_back_to_that_commits_fast_then_all_6840(tmp_path):
    def toml(prefix, *tiers):
        return "[commands]\n" + "".join("%s = '%s-%s-toml'\n" % (tier, prefix, tier) for tier in tiers)

    def claude(prefix, *tiers):
        return "".join("veri: %s tests: %s-%s-claude\n" % (tier, prefix, tier) for tier in tiers)

    repo = new_repo(tmp_path)
    line_only = commit_all(repo, "two tier lines", **{"CLAUDE.md": claude("base", "fast", "all")})
    both = commit_all(repo, "both tiers in both files", **{"veri.toml": toml("base", "fast", "all")})
    all_only = commit_all(repo, "only all-tests commands", **{"veri.toml": toml("base", "all"),
                                                             "CLAUDE.md": claude("base", "all")})
    fast_line = commit_all(repo, "a fast line beside a veri.toml all", **{"CLAUDE.md": claude("base", "fast")})
    commit_all(repo, "the branch's own commands", **{"veri.toml": toml("branch", "fast", "all"),
                                                    "CLAUDE.md": claude("branch", "fast", "all")})
    (repo / "veri.toml").write_text(toml("uncommitted", "fast", "all"))
    (repo / "CLAUDE.md").write_text(claude("uncommitted", "fast", "all"))
    run_line = importlib.import_module("veri.run_line")

    seen = {held: run_line.run_lines(str(repo), base)
            for held, base in (("both", both), ("all_only", all_only), ("fast_line", fast_line),
                               ("line_only", line_only))}

    assert seen == {"both": (b"base-fast-toml",) * 2, "all_only": (b"base-all-toml",) * 2,
                    "fast_line": (b"base-fast-claude",) * 2, "line_only": (b"base-fast-claude",) * 2}


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_keeps_exit_2_of_a_quiet_command_that_refuses_no_path_as_unowned(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh", 'echo "cannot load $*" >&2; exit 2\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    assert "cannot load docs/audits/look.spec.ts src/a.test.ts" in ran.stdout, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_keeps_exit_1_of_a_quiet_command_that_prints_the_no_runner_line(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh",
               'case "$*" in *docs/*) echo "no runner owns docs/audits/look.spec.ts" >&2; exit 1;; esac\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_skips_every_path_a_quiet_command_refuses_one_at_a_time_as_unowned(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh",
               'for f; do case $f in src/*) ;; *) echo "no runner owns $f" >&2; exit 2;; esac; done\n'
               'for f; do echo "PASS $f"; done\n')
    run_line = importlib.import_module("veri.run_line")
    changed = run_line.run_lines(str(tmp_path))[0].decode()
    paths = "docs/audits/look.spec.ts scripts/old.spec.ts src/a.test.ts"

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", paths)],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 0, ran.stdout
    assert "PASS src/a.test.ts" in ran.stdout.splitlines(), ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert all(part in last for part in ("docs/audits/look.spec.ts", "scripts/old.spec.ts", "skipped",
                                         "no runner owns")), ran.stdout
    prefix = run_line.quiet_prefix(str(tmp_path))
    assert shlex.split(changed)[:len(prefix)] == prefix, changed


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_exits_1_for_a_failing_suite_beside_a_path_a_quiet_command_refuses_as_unowned(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh",
               'for f; do case $f in src/*) ;; *) echo "no runner owns $f" >&2; exit 2;; esac; done\n'
               'for f; do echo "FAIL $f"; done; exit 1\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts src/a.test.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 1, ran.stdout
    assert "FAIL src/a.test.ts" in ran.stdout.splitlines(), ran.stdout


@pytest.mark.process("the changed command run by a real sh over a stub quiet test files command")
def test_6123_changed_run_with_no_path_a_quiet_command_owns_answers_as_no_result(tmp_path):
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: ./one.sh "$1"\nveri: quiet test files: ./quiet.sh\n')
    write_stub(tmp_path / "one.sh", 'echo "PASS $1"\n')
    write_stub(tmp_path / "quiet.sh", 'for f; do echo "no runner owns $f" >&2; exit 2; done\n')
    changed = importlib.import_module("veri.run_line").run_lines(str(tmp_path))[0].decode()

    ran = subprocess.run(["sh", "-c", changed.replace("<those paths>", "docs/audits/look.spec.ts scripts/old.spec.ts")],
                         cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    assert ran.returncode == 2, ran.stdout
    last = ran.stdout.splitlines()[-1]
    assert "no result" in last and "no path had a runner" in last, ran.stdout


@pytest.mark.process("git init and commit run for real in a scratch repository, then run_line's three commands at a commit of it")
def test_with_a_branch_base_a_symlinked_veri_toml_is_read_through_to_the_file_that_commit_holds_6840(tmp_path):
    def toml(prefix):
        return "[commands]\n" + "".join("%s = '%s-%s'\n" % (key, prefix, key) for key in ("fast", "all", "lint"))

    repo = new_repo(tmp_path)
    (repo / "veri.toml").symlink_to("config/veri.toml")
    base = commit_all(repo, "a linked veri.toml", **{"config__veri.toml": toml("base")})
    (repo / "veri.toml").unlink()
    (repo / "veri.toml").symlink_to("config/branch.toml")
    commit_all(repo, "the branch's own link and files", **{"config__veri.toml": toml("changed"),
                                                          "config__branch.toml": toml("retargeted")})
    (repo / "config" / "veri.toml").write_text(toml("uncommitted"))
    run_line = importlib.import_module("veri.run_line")

    seen = [run_line.lint_command(str(repo), base), run_line.full_line(str(repo), base),
            run_line.run_lines(str(repo), base)]

    assert seen == [b"base-lint", b"base-all", (b"base-fast",) * 2]


@pytest.mark.process("git init and commit run for real in a scratch repository, then run_line's three commands at a commit of it")
def test_with_a_branch_base_a_veri_toml_link_out_of_the_tree_to_no_file_gives_no_command_6840(tmp_path):
    def toml(prefix):
        return "[commands]\n" + "".join("%s = '%s-%s'\n" % (key, prefix, key) for key in ("fast", "all", "lint"))

    repo = new_repo(tmp_path / "repo")
    (repo / "veri.toml").symlink_to("../no-such.toml")
    base = commit_all(repo, "a veri.toml link to no file",
                      **{"CLAUDE.md": "veri: fast tests: base-fast\nveri: all tests: base-all\n"})
    (repo / "veri.toml").unlink()
    commit_all(repo, "the branch's own veri.toml", **{"veri.toml": toml("branch")})
    (repo / "veri.toml").write_text(toml("uncommitted"))
    run_line = importlib.import_module("veri.run_line")

    seen = [run_line.lint_command(str(repo), base), run_line.full_line(str(repo), base),
            run_line.run_lines(str(repo), base)]

    assert seen == [None, b"base-all", (b"base-fast",) * 2]


@pytest.mark.process("git init and commit run for real in a scratch repository, then run_line's three commands at a commit of it")
def test_with_a_branch_base_a_symlinked_claude_md_is_read_through_to_the_file_that_commit_holds_6840(tmp_path):
    def lines(prefix):
        return "".join("veri: %s: %s-%s\n" % (marker, prefix, key)
                       for marker, key in (("fast tests", "fast"), ("all tests", "all"), ("lint", "lint")))

    repo = new_repo(tmp_path)
    (repo / "CLAUDE.md").symlink_to("docs/AGENTS.md")
    base = commit_all(repo, "a linked CLAUDE.md", **{"docs__AGENTS.md": lines("base")})
    (repo / "CLAUDE.md").unlink()
    (repo / "CLAUDE.md").symlink_to("docs/BRANCH.md")
    commit_all(repo, "the branch's own link and files", **{"docs__AGENTS.md": lines("changed"),
                                                          "docs__BRANCH.md": lines("retargeted")})
    (repo / "docs" / "AGENTS.md").write_text(lines("uncommitted"))
    run_line = importlib.import_module("veri.run_line")

    seen = [run_line.lint_command(str(repo), base), run_line.full_line(str(repo), base),
            run_line.run_lines(str(repo), base)]

    assert seen == [b"base-lint", b"base-all", (b"base-fast",) * 2]
