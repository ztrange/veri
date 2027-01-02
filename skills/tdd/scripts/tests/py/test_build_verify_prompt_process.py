"""Cases for veri/build_verify_prompt.py that start a real process: a symlinked entry point, a rewritten git history."""
import importlib
import re
import subprocess
from pathlib import Path

import pytest

from repo_builder import commit_all, git, new_repo

SCRIPTS = Path(__file__).resolve().parents[2]
SPEC_TEXT = 'slugify("Hello & World/Foo") must return "hello-world-foo" — see {ref}\\n done.\n'


@pytest.mark.process("build-verify-prompt.sh run through a symlink to the scripts directory from another working directory")
def test_red_green_and_diff_calls_through_a_symlink_to_the_scripts_directory_answer_as_in_place_but_name_the_symlink_in_the_timed_test_run_path(
        tmp_path):
    spec = tmp_path / "spec.md"
    spec.write_bytes(SPEC_TEXT.encode())
    linked = tmp_path / "linked"
    linked.mkdir()
    (linked / "veri-scripts").symlink_to(SCRIPTS, target_is_directory=True)
    in_place = SCRIPTS / "timed-test-run.sh"
    through_link = linked / "veri-scripts" / "timed-test-run.sh"
    problems = []

    def same_through_link(label, args):
        want = subprocess.run([str(SCRIPTS / "build-verify-prompt.sh"), *args], cwd=linked,
                              stdin=subprocess.DEVNULL, capture_output=True)
        got = subprocess.run(["./veri-scripts/build-verify-prompt.sh", *args], cwd=linked,
                             stdin=subprocess.DEVNULL, capture_output=True)
        if str(in_place).encode() not in want.stdout:
            problems.append(f"{label} in place names no {in_place}")
        want_out = want.stdout.replace(str(in_place).encode(), str(through_link).encode())
        want_out = want_out.replace(str(SCRIPTS / "mutation-probe.sh").encode(),
                                    str(linked / "veri-scripts" / "mutation-probe.sh").encode())
        want_out = want_out.replace(str(SCRIPTS / "discarded-exit.sh").encode(),
                                    str(linked / "veri-scripts" / "discarded-exit.sh").encode())
        want_out = want_out.replace(str(SCRIPTS / "affected-suites.sh").encode(),
                                    str(linked / "veri-scripts" / "affected-suites.sh").encode())
        if got.returncode != want.returncode:
            problems.append(f"{label} exited {got.returncode} through the link, {want.returncode} in place")
        if got.stdout != want_out:
            problems.append(f"{label} stdout differs through the link")
        if got.stderr != want.stderr:
            problems.append(f"{label} stderr differs through the link")

    same_through_link("red", ["red", str(spec), "tests/test_slugify.py", "test_slugify_lowercases"])
    same_through_link("green", ["--fast-cmd", "make unit", "green", str(spec), "tests/test_slugify.py",
                                "test_slugify_lowercases"])
    same_through_link("diff", ["--step", "s", "--fast-cmd", "make unit", "--branch-base", "0123abc", "diff", str(spec), "4567def"])

    assert problems == []


@pytest.mark.process("git history a rebase left behind, reachable only by the sha recorded in the run directory")
def test_test_change_prompt_finds_the_locked_body_and_its_helper_in_the_history_of_a_commit_rebased_from_names_6484(
        tmp_path, monkeypatch, run_cli):
    tests_frozen = importlib.import_module("veri.tests_frozen")
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")
    prompts = tmp_path / "prompts-6484"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("SLOT-BEGIN\n{{TEST_CHANGES}}\nSLOT-END\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(build_verify_prompt, "PROMPTS", str(prompts))
    repo = tmp_path / "repo"
    suite = "tests/test_suite.py"
    earlier = "step one adds a case"
    locked, later, at_head = (
        f"def check_6484(total):\n    assert total == {n}\n\n\n"
        f"def test_pinned_6484():\n    check_6484({n})\n" for n in ("6111", "6222", "6333"))
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    (repo / suite).write_text("# base\n")
    new_repo(repo, "tdd/6484-rebased")
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "base")
    base = git(repo, "rev-parse", "HEAD")
    (repo / suite).write_text(locked)
    run_cli(tests_frozen, ["record", "--step", earlier, suite], cwd=repo)
    (repo / ".tdd" / "issue-6484.md").write_text("- [x] %s\n" % earlier)
    git(repo, "add", "-f", "tests", ".tdd")
    git(repo, "commit", "-q", "-m", "locked")
    (repo / suite).write_text(later)
    git(repo, "commit", "-q", "-a", "-m", "later")
    pre_rebase = git(repo, "rev-parse", "HEAD")
    git(repo, "reset", "-q", "--soft", base)
    (repo / suite).write_text(at_head)
    git(repo, "add", "tests")
    git(repo, "commit", "-q", "-m", "rebased")
    (repo / ".tdd" / "issue-6484-rebased-from").write_text(f"{base}\n{pre_rebase}\n")
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")

    code, out, _ = run_cli(build_verify_prompt, ["--branch-base", base, "test-change", str(spec),
                                                 suite + "::test_pinned_6484"],
                           env={"VERI_ISSUE": "6484"}, cwd=repo)

    section = out.partition("SLOT-BEGIN\n")[2].partition("\nSLOT-END")[0]
    before, _, after = section.partition("Body at HEAD:")
    assert (code, [re.findall(r"def check_6484\(total\):\n    assert total == (\d+)", half)
                   for half in (before, after)]) == (0, [["6111"], ["6333"]])


@pytest.mark.process("git init and commit run for real in a scratch repository, then the diff prompt built at commits of it")
def test_a_lint_repair_diff_prompt_names_the_lint_command_of_the_veri_toml_the_branch_base_holds_6840(tmp_path, run_cli):
    def files(prefix):
        return {"veri.toml": "[commands]\nlint = '%s-toml'\n" % prefix,
                "CLAUDE.md": "veri: lint: `%s-claude`\n" % prefix}

    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")
    repo = new_repo(tmp_path / "repo")
    line_only = commit_all(repo, "a lint line", **{"CLAUDE.md": files("base")["CLAUDE.md"]})
    both = commit_all(repo, "both lint commands", **files("base"))
    commit_all(repo, "the branch's own lint commands", **files("branch"))
    for name, text in files("uncommitted").items():
        (repo / name).write_text(text)
    spec = tmp_path / "spec.md"
    spec.write_text("the spec\n")
    commands = ["%s-%s" % (prefix, source) for prefix in ("base", "branch", "uncommitted")
                for source in ("toml", "claude")]
    seen = {}
    for label, base in (("both", both), ("line only", line_only)):
        code, out, _ = run_cli(build_verify_prompt,
                               ["--step", "s ⟦diff-checked⟧ ⟦lint-repair⟧", "--fast-cmd", "make unit",
                                "--branch-base", base, "diff", str(spec), both],
                               cwd=repo)
        seen[label] = (code, [command for command in commands if command in out])

    assert seen == {"both": (0, ["base-toml"]), "line only": (0, ["base-claude"])}
