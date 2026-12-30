"""Cases for veri/build_verify_prompt.py that start a real process: a symlinked entry point, a rewritten git history."""
import importlib
import re
import subprocess
from pathlib import Path

import pytest

from repo_builder import git, new_repo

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


@pytest.mark.process("a real git repository whose committed ledger and history say which pins each region's Surround added")
def test_diff_prompt_of_a_retire_pins_step_alone_carries_the_fragment_listing_its_own_regions_pins_at_head_from_git_6574(
        tmp_path, run_cli):
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")
    repo = tmp_path / "repo"
    (repo / "tests").mkdir(parents=True)
    (repo / ".tdd").mkdir()
    new_repo(repo, "tdd/12-retire")
    surrounds = [f"surround `src/{n}.py` `{n}` through `bin/{n}` ⟦phases: seam,surround⟧" for n in ("one", "two")]
    retires = [f"delete the pins of `{n}` ⟦retire-pins⟧ ⟦diff-checked⟧" for n in ("one", "two")]
    lines = [surrounds[0], retires[0], surrounds[1], retires[1]]

    def commit(ticked):
        (repo / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n" + "".join(
            f"- [x] {line} ⟂ seam done ⟂ surround done\n" if i < ticked and "surround" in line
            else f"- [{'x' if i < ticked else ' '}] {line}\n" for i, line in enumerate(lines)))
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "c")
        return git(repo, "rev-parse", "HEAD")

    def write(name, *cases):
        (repo / "tests" / name).write_text("\n\n".join(f"def {case}():\n    pass\n" for case in cases))

    (repo / ".gitignore").write_text(".tdd/*\n!.tdd/issue-*.md\n")
    write("test_old.py", "test_old")
    branch_base = commit(0)
    write("test_pins_one.py", "test_pin_kept_earlier", "test_pin_gone_earlier")
    commit(1)
    write("test_pins_one.py", "test_pin_kept_earlier")
    commit(2)
    write("test_pins_two.py", "test_pin_kept", "test_pin_gone")
    step_base = commit(3)
    write("test_pins_two.py", "test_pin_kept")
    commit(3)
    (repo / ".tdd" / "develop-diff.out").write_text("".join(
        f"KEPT_PIN: tests/{pin}\n" for pin in ("test_pins_one.py::test_pin_kept_earlier",
                                               "test_pins_two.py::test_pin_gone", "test_old.py::test_old")))
    spec = tmp_path / "spec.md"
    spec.write_text("## Problem\n\nx\n")
    fragment_file = SCRIPTS / "prompts" / "_verify-diff-retire-pins.md"
    fragment = fragment_file.read_text() if fragment_file.exists() else None

    def carried(step):
        code, out, err = run_cli(build_verify_prompt, ["--step", step, "--fast-cmd", "make unit", "--branch-base",
                                                       branch_base, "diff", str(spec), step_base],
                                 env={"VERI_ISSUE": "12"}, cwd=repo)
        assert code == 0, err
        there = fragment is not None and all(part.strip("\n") in out for part in fragment.split("{{KEPT_PINS}}"))
        return there, sorted(re.findall(r"tests/test_\w+\.py::\w+", out))

    assert [carried(step) for step in (retires[1], "drop the dead helper ⟦diff-checked⟧",
                                       "fix tests/test_old.py, weak-assertion ⟦test-quality⟧ ⟦diff-checked⟧")] == [
        (True, ["tests/test_pins_two.py::test_pin_kept"]), (False, []), (False, [])]
