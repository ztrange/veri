"""Process cases for detect-test-command.sh, the shim over veri/detect_test_command.py."""
import importlib
import os
import subprocess

import pytest

from repo_builder import commit_all, git, new_repo

SHIM = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "..", "detect-test-command.sh"))


@pytest.mark.process("detect-test-command.sh started through a symlink to the skill directory, from another working directory")
def test_shim_run_through_a_symlink_and_from_another_directory_prints_the_same_command_and_exit_code_as_in_place(tmp_path):
    repo = tmp_path / "linked-repo"
    repo.mkdir()
    (repo / "Makefile").write_text("test:\n\techo hi\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    skill = os.path.dirname(os.path.dirname(SHIM))
    os.symlink(skill, str(tmp_path / "linked-skill"))
    linked_shim = str(tmp_path / "linked-skill" / "scripts" / "detect-test-command.sh")

    in_place = subprocess.run([SHIM], capture_output=True, text=True, cwd=str(repo))
    linked = subprocess.run([linked_shim, str(repo)], capture_output=True, text=True, cwd=str(elsewhere))

    assert (in_place.returncode, in_place.stdout, in_place.stderr) == (0, "make test\n", "")
    assert (linked.returncode, linked.stdout, linked.stderr) == (0, "make test\n", "")


@pytest.mark.process("detect-test-command.sh --tier lint run through its shim, in a repo with and without a veri: lint: line")
def test_shim_tier_lint_prints_the_declared_lint_command_and_exits_3_printing_nothing_without_one_4122(tmp_path):
    declared, undeclared = tmp_path / "declared", tmp_path / "undeclared"
    for repo in (declared, undeclared):
        repo.mkdir()
        (repo / "Makefile").write_text("test:\n\ttrue\nlint:\n\ttrue\n")
    (declared / "CLAUDE.md").write_text("veri: lint: `make lint`\n")
    (undeclared / "CLAUDE.md").write_text("veri: all tests: `make test`\n")

    runs = {repo.name: subprocess.run([SHIM, "--tier", "lint", str(repo)], capture_output=True, text=True,
                                      stdin=subprocess.DEVNULL)
            for repo in (declared, undeclared)}

    assert {name: (run.returncode, run.stdout, run.stderr) for name, run in runs.items()} == {
        "declared": (0, "make lint\n", ""), "undeclared": (3, "", "")}


@pytest.mark.process("git init, commit and checkout run for real in a scratch repository, then detect-test-command.sh in it")
def test_at_a_commit_every_tier_is_decided_from_that_commits_files_never_the_working_trees_4263(tmp_path):
    repo = new_repo(tmp_path / "repo")
    inferred = commit_all(repo, "a Makefile only", **{"Makefile": "test:\n\ttrue\n", "tests__test_x.py": ""})
    declared = commit_all(repo, "a fast line", **{"CLAUDE.md": "veri: fast tests: pytest -q\n"})
    git(repo, "checkout", "-q", "-b", "feature")
    commit_all(repo, "the branch's own lines", **{"CLAUDE.md": "veri: fast tests: true\nveri: all tests: true\n",
                                                   "package.json": '{"scripts": {"test": "true"}}'})
    (repo / "Makefile").unlink()

    def detect(*args):
        done = subprocess.run([SHIM, *args, str(repo)], capture_output=True, text=True, cwd=repo)
        return done.returncode, done.stdout, done.stderr.count("\n")

    assert [detect("--tier", "fast", "--at", inferred), detect("--tier", "all", "--at", declared),
            detect("--tier", "fast", "--at", declared), detect("--tier", "fast", "--at", "0" * 40),
            detect("--tier", "fast", "--at", "")] == [
        (0, "make test\n", 0), (0, "make test\n", 0), (0, "pytest -q\n", 0), (2, "", 1), (2, "", 1)]


@pytest.mark.process("git init and commit run for real in a scratch repository, then detect-test-command.sh in it")
def test_at_a_commit_a_tests_directory_of_test_files_infers_unittest_only_when_that_commit_holds_one_4263(tmp_path):
    repo = new_repo(tmp_path / "repo")
    bare = commit_all(repo, "a readme", **{"README": "x\n", "tests__helper.py": "", "tests__test_dir.py__x": ""})
    held = commit_all(repo, "a test file", **{"tests__test_x.py": ""})
    (repo / "tests" / "test_x.py").unlink()

    def detect(commit):
        done = subprocess.run([SHIM, "--tier", "fast", "--at", commit, str(repo)], capture_output=True, text=True)
        return done.returncode, done.stdout

    assert [detect(bare), detect(held)] == [(3, ""), (0, "python3 -m unittest discover -q\n")]


@pytest.mark.process("git init, commit and rm run for real in a scratch repository, then detect-test-command.sh in it")
def test_at_a_commit_each_file_the_fast_tier_infers_from_is_read_from_that_commit_4263(tmp_path):
    repo = new_repo(tmp_path / "repo")
    holds = [({"CLAUDE.md": "veri: fast tests: pytest -q\n"}, "pytest -q"),
             ({"package.json": '{"scripts": {"test": "jest"}}'}, "npm test"),
             ({"package.json": '{"scripts": {"test": "jest"}}', "pnpm-lock.yaml": ""}, "pnpm test"),
             ({"package.json": '{"scripts": {"test": "jest"}}', "yarn.lock": ""}, "yarn test"),
             ({"Makefile": "test:\n\ttrue\n"}, "make test"), ({"pytest.ini": ""}, "pytest -q"),
             ({"pyproject.toml": "[tool.pytest.ini_options]\n"}, "pytest -q"),
             ({"setup.cfg": "[tool:pytest]\n"}, "pytest -q"), ({"go.mod": ""}, "go test ./..."),
             ({"Cargo.toml": ""}, "cargo test")]
    commits = []
    for files, _ in holds:
        git(repo, "rm", "-rqf", "--ignore-unmatch", ".")
        commits.append(commit_all(repo, "only " + " ".join(files), allow_empty=True, **files))
    git(repo, "rm", "-rqf", "--ignore-unmatch", ".")

    found = [subprocess.run([SHIM, "--tier", "fast", "--at", c, str(repo)], capture_output=True, text=True).stdout
             for c in commits]

    assert found == [command + "\n" for _, command in holds]


@pytest.mark.process("git init, commit and rm run for real in a scratch repository, then detect-test-command.sh in it")
def test_at_a_commit_the_fast_command_comes_from_the_veri_toml_that_commit_holds_never_the_working_trees_6840(tmp_path):
    repo = new_repo(tmp_path / "repo")
    held = commit_all(repo, "a veri.toml and a fast line", **{"veri.toml": "[commands]\nfast = 'bin/base-fast'\n",
                                                             "CLAUDE.md": "veri: fast tests: bin/claude-fast\n"})
    git(repo, "rm", "-q", "veri.toml")
    absent = commit_all(repo, "no veri.toml", allow_empty=True)
    commit_all(repo, "the branch's own veri.toml", **{"veri.toml": "[commands]\nfast = 'bin/branch-fast'\n"})
    (repo / "veri.toml").write_text("[commands]\nfast = 'bin/uncommitted-fast'\n")

    def detect(commit):
        done = subprocess.run([SHIM, "--tier", "fast", "--at", commit, str(repo)], capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    assert [detect(held), detect(absent)] == [(0, "bin/base-fast\n", ""), (0, "bin/claude-fast\n", "")]


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then detect-test-command.sh in its linked worktrees")
def test_in_a_runs_worktree_each_claude_md_line_is_read_at_the_recorded_branch_base_6840(tmp_path):
    def lines(prefix, *tiers):
        return "".join("veri: %s: %s-%s\n" % (tier, prefix, tier.split()[0]) for tier in tiers)

    declared = ("fast tests", "all tests", "one test file", "quiet test files")
    main = new_repo(tmp_path / "main")
    older = commit_all(main, "older lines", **{"CLAUDE.md": lines("older", *declared)})
    base = commit_all(main, "the branch base", **{"CLAUDE.md": lines("base", *declared)})
    recorded, unrecorded = main / ".tdd" / "wt" / "7", main / ".tdd" / "wt" / "8"
    for wt, branch in ((recorded, "tdd/7-x"), (unrecorded, "tdd/8-y")):
        git(main, "worktree", "add", "-q", "-b", branch, str(wt), base)
        commit_all(wt, "the branch's own lines", **{"CLAUDE.md": lines("branch", *declared, "lint")})
        (wt / "CLAUDE.md").write_text(lines("uncommitted", *declared, "lint"))
    git(main, "reset", "-q", "--hard", older)
    (main / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    def detect(wt, tier, *root):
        done = subprocess.run([SHIM, "--tier", tier, *root], capture_output=True, text=True, cwd=wt)
        return done.returncode, done.stdout, done.stderr

    assert [detect(recorded, "fast"), detect(recorded, "all", str(recorded)), detect(recorded, "one test file"),
            detect(recorded, "quiet test files", str(recorded)), detect(recorded, "lint"),
            detect(unrecorded, "fast"), detect(unrecorded, "lint", str(unrecorded))] == [
        (0, "base-fast\n", ""), (0, "base-all\n", ""), (0, "base-one\n", ""), (0, "base-quiet\n", ""), (3, "", ""),
        (0, "uncommitted-fast\n", ""), (0, "uncommitted-lint\n", "")]
    assert importlib.import_module("veri.detect_test_command").resolved("fast", "", str(recorded)) == b"base-fast"


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then detect-test-command.sh in its linked worktree")
def test_in_a_runs_worktree_a_claude_md_symlink_at_the_branch_base_is_read_through_to_the_file_that_base_holds_6840(tmp_path):
    main = new_repo(tmp_path / "main")
    (main / "CLAUDE.md").symlink_to("docs/AGENTS.md")
    older = commit_all(main, "older line", **{"docs__AGENTS.md": "veri: fast tests: older-fast\n"})
    base = commit_all(main, "the branch base", **{"docs__AGENTS.md": "veri: fast tests: base-fast\n"})
    wt = main / ".tdd" / "wt" / "7"
    git(main, "worktree", "add", "-q", "-b", "tdd/7-x", str(wt), base)
    (wt / "CLAUDE.md").unlink()
    (wt / "CLAUDE.md").symlink_to("docs/BRANCH.md")
    commit_all(wt, "the branch's own link and lines", **{"docs__AGENTS.md": "veri: fast tests: branch-fast\n",
                                                         "docs__BRANCH.md": "veri: fast tests: retargeted-fast\n"})
    (wt / "docs" / "AGENTS.md").write_text("veri: fast tests: uncommitted-fast\n")
    git(main, "reset", "-q", "--hard", older)
    (main / ".tdd" / "issue-7-branch-base").write_text(base + "\n")

    done = subprocess.run([SHIM, "--tier", "fast"], capture_output=True, text=True, cwd=wt)

    assert (done.returncode, done.stdout, done.stderr) == (0, "base-fast\n", "")


@pytest.mark.process("git init, commit and rm run for real in a scratch repository, then detect-test-command.sh in it")
def test_at_a_commit_a_symlinked_veri_toml_or_claude_md_is_read_through_to_the_file_that_commit_holds_6840(tmp_path):
    def files(prefix):
        return {"config__veri.toml": "[commands]\nfast = 'bin/%s-toml'\n" % prefix,
                "docs__AGENTS.md": "veri: fast tests: bin/%s-claude\n" % prefix}

    repo = new_repo(tmp_path / "repo")
    (repo / "veri.toml").symlink_to("config/veri.toml")
    (repo / "CLAUDE.md").symlink_to("docs/AGENTS.md")
    both = commit_all(repo, "both links", **files("base"))
    git(repo, "rm", "-q", "veri.toml")
    claude_only = commit_all(repo, "the CLAUDE.md link only", allow_empty=True)
    (repo / "veri.toml").symlink_to("config/veri.toml")
    commit_all(repo, "the branch's own files", **files("branch"))
    (repo / "config" / "veri.toml").write_text(files("uncommitted")["config__veri.toml"])
    (repo / "docs" / "AGENTS.md").write_text(files("uncommitted")["docs__AGENTS.md"])

    def detect(commit):
        done = subprocess.run([SHIM, "--tier", "fast", "--at", commit, str(repo)], capture_output=True, text=True)
        return done.returncode, done.stdout, done.stderr

    assert [detect(both), detect(claude_only)] == [(0, "bin/base-toml\n", ""), (0, "bin/base-claude\n", "")]


@pytest.mark.process("git init, commit, rm and worktree add run for real in a scratch repository, then detect-test-command.sh in it and in its linked worktrees")
def test_a_symlink_leading_outside_the_tree_at_a_commit_or_branch_base_is_read_from_the_file_on_disk_6840(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "AGENTS.md").write_text("veri: fast tests: bin/shared-claude\n")
    (outside / "veri.toml").write_text("[commands]\nfast = 'bin/shared-toml'\n")
    repo = new_repo(tmp_path / "repo")

    def link(name, target):
        (repo / name).unlink(missing_ok=True)
        (repo / name).symlink_to(target)

    link("CLAUDE.md", outside / "AGENTS.md")
    link("veri.toml", "../outside/veri.toml")
    both = commit_all(repo, "both links lead outside")
    (repo / "veri.toml").unlink()
    claude_only = commit_all(repo, "the CLAUDE.md link only")
    link("veri.toml", outside / "no-such.toml")
    (repo / "CLAUDE.md").unlink()
    toml_nowhere = commit_all(repo, "a veri.toml link to no file", **{"CLAUDE.md": "veri: fast tests: bin/own-claude\n"})
    (repo / "veri.toml").unlink()
    link("CLAUDE.md", outside / "no-such.md")
    claude_nowhere = commit_all(repo, "a CLAUDE.md link to no file", **{"Makefile": "test:\n\ttrue\n"})
    runs = []
    for number, base in (("7", claude_only), ("8", claude_nowhere)):
        wt = repo / ".tdd" / "wt" / number
        git(repo, "worktree", "add", "-q", "-b", "tdd/%s-x" % number, str(wt), base)
        (wt / "CLAUDE.md").unlink()
        (wt / "CLAUDE.md").write_text("veri: fast tests: bin/uncommitted\n")
        (repo / ".tdd" / ("issue-%s-branch-base" % number)).write_text(base + "\n")
        runs.append(wt)
    (repo / "CLAUDE.md").unlink()
    (repo / "CLAUDE.md").write_text("veri: fast tests: bin/uncommitted\n")
    (repo / "veri.toml").write_text("[commands]\nfast = 'bin/uncommitted'\n")

    def detect(cwd, *args):
        done = subprocess.run([SHIM, "--tier", "fast", *args], capture_output=True, text=True, cwd=cwd)
        return done.returncode, done.stdout

    assert [detect(repo, "--at", both), detect(repo, "--at", claude_only), detect(repo, "--at", toml_nowhere),
            detect(repo, "--at", claude_nowhere), detect(runs[0]), detect(runs[1])] == [
        (0, "bin/shared-toml\n"), (0, "bin/shared-claude\n"), (0, "bin/own-claude\n"), (0, "make test\n"),
        (0, "bin/shared-claude\n"), (0, "make test\n")]


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then detect-test-command.sh in its linked worktrees")
def test_in_a_runs_worktree_veri_toml_is_read_at_the_recorded_branch_base_6840(tmp_path):
    def toml(prefix, *keys):
        return "[commands]\n" + "".join("%s = '%s-%s'\n" % (key, prefix, key) for key in keys)

    main = new_repo(tmp_path / "main")
    without_toml = commit_all(main, "no veri.toml", **{"CLAUDE.md": "veri: fast tests: claude-fast\n"
                                                                    "veri: all tests: claude-all\n"})
    with_toml = commit_all(main, "a veri.toml", **{"veri.toml": toml("base", "fast")})
    wts = {number: main / ".tdd" / "wt" / number for number in ("7", "8", "9")}
    for number, base in (("7", with_toml), ("8", without_toml), ("9", with_toml)):
        git(main, "worktree", "add", "-q", "-b", "tdd/%s-x" % number, str(wts[number]), base)
        commit_all(wts[number], "the branch's own veri.toml", **{"veri.toml": toml("branch", "fast", "all", "lint")})
        (wts[number] / "veri.toml").write_text(toml("uncommitted", "fast", "all", "lint"))
    git(main, "reset", "-q", "--hard", without_toml)
    (main / "veri.toml").write_text(toml("main", "fast", "all", "lint"))
    for number, base in (("7", with_toml), ("8", without_toml)):
        (main / ".tdd" / ("issue-%s-branch-base" % number)).write_text(base + "\n")

    def detect(number, tier):
        done = subprocess.run([SHIM, "--tier", tier], capture_output=True, text=True, cwd=wts[number])
        return done.returncode, done.stdout, done.stderr

    assert [detect("7", "fast"), detect("7", "all"), detect("7", "lint"),
            detect("8", "fast"), detect("8", "lint"), detect("9", "fast")] == [
        (0, "base-fast\n", ""), (0, "claude-all\n", ""), (3, "", ""),
        (0, "claude-fast\n", ""), (3, "", ""), (0, "uncommitted-fast\n", "")]


@pytest.mark.process("git init, commit and worktree add run for real in a scratch repository, then detect-test-command.sh in its linked worktree")
def test_in_a_runs_worktree_a_recorded_branch_base_naming_no_commit_exits_2_naming_the_record_6840(tmp_path):
    def toml(prefix):
        return "[commands]\nfast = '%s-fast'\nlint = '%s-lint'\n" % (prefix, prefix)

    main = new_repo(tmp_path / "main")
    base = commit_all(main, "the branch base", **{"veri.toml": toml("base")})
    wt = main / ".tdd" / "wt" / "7"
    git(main, "worktree", "add", "-q", "-b", "tdd/7-x", str(wt), base)
    commit_all(wt, "the branch's own files", **{"veri.toml": toml("branch"), "Makefile": "test:\n\ttrue\n"})
    (wt / "veri.toml").write_text(toml("uncommitted"))
    (wt / "CLAUDE.md").write_text("veri: fast tests: claude-fast\nveri: lint: claude-lint\n")
    tree = git(main, "rev-parse", base + "^{tree}")

    def detect(recorded, tier):
        (main / ".tdd" / "issue-7-branch-base").write_text(recorded + "\n")
        done = subprocess.run([SHIM, "--tier", tier], capture_output=True, text=True, cwd=wt)
        return done.returncode, done.stdout, ".tdd/issue-7-branch-base" in done.stderr

    assert [detect(recorded, tier) for recorded in ("0" * 40, "", tree) for tier in ("fast", "lint")] == [
        (2, "", True)] * 6
