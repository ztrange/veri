"""A refactor-kind run's replacement group, walked to its end on a real repository, every leaf and verifier faked."""
import contextlib
import importlib
import io
import os
import subprocess

import pytest

from conftest import SCRIPTS
from repo_builder import commit_all, git, new_repo

SEAM = "surround `region.py:1-2` through `app.shout` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
REPLACEMENT = "the component strips a line ⟦replacement⟧ ⟦criterion 1⟧"
MIGRATE = "move the caller and delete the region ⟦phases: migrate, contract-b⟧ ⟦criterion 1⟧"
RETIRE = "delete the pins ⟦retire-pins⟧ ⟦diff-checked⟧ ⟦criterion 1⟧"
PREDICATE = "! grep -qs old_strip region.py app.py && grep -q 'from component import strip' app.py"
ONE_TEST = ("python3 -B -c 'import runpy, sys; sys.path.insert(0, \".\"); path, case = sys.argv[1].split(\"::\"); "
            "runpy.run_path(path)[case]()' \"$1\"")
APP = "from %s import %s\n\n\ndef shout(line):\n    return %s(line).upper()\n"
OLD_CASE = "from app import shout\n\n\ndef test_old():\n    assert shout(' a ') == 'A'\n"
FAST = ("python3 -B -c 'import glob, runpy, sys; sys.path.insert(0, \".\"); "
        "[case() for path in glob.glob(\"tests/test_*.py\") "
        "for name, case in runpy.run_path(path).items() if name.startswith(\"test_\")]'")
PINS = "from app import shout\n\n\ndef test_shout_is_pinned():\n    assert shout(' a ') == 'A'\n"
COMPONENT_CASE = ("def test_component_strips_a_line():\n    from component import strip\n"
                  "    assert strip(' a ') == 'a'\n")
TEST_PATH = "tests/test_component.py"
CASE = "test_component_strips_a_line"
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.com"}
STAGES = ("red-half", "green-half", "refactor-half", "step-close", "step-tick")
# The calls that reach GitHub, a remote, a leaf's journal or a test suite, and what each answers.
CANNED = {"stop-requested.sh": (3, ""), "wait-leaf.sh": (0, ""), "comment.sh": (0, ""), "push-branch.sh": (0, ""),
          "pr-body.sh": (0, ""), "refresh-spec.sh": (0, ""), "step-cost.sh": (3, ""), "red-divergence.sh": (3, ""),
          "red-setup.sh": (0, ""), "timed-test-run.sh": (0, ""), "affected-suites.sh": (0, ""),
          "graded-changed.sh": (0, ""), "baseline-full-tier.sh": (0, ""), "refactor-budget.sh": (0, "refactor 0/5\n"),
          "near-duplicates.sh": (3, ""), "run-affordable.sh": (0, ""), "tick-issue-criterion.sh": (0, "")}


def report(wt, leaf, text):
    (wt / ".tdd" / ("%s.out" % leaf)).write_text(text)


def develop_red(wt):
    (wt / TEST_PATH).write_text(COMPONENT_CASE)
    report(wt, "develop-red", "TEST_PATH: %s\nTARGET_TEST: %s\nAGAINST_UNMODIFIED: FAILS\n" % (TEST_PATH, CASE))


def develop_green(wt):
    (wt / "component.py").write_text("def strip(line):\n    return line.strip()\n")
    report(wt, "develop-green", "SUITE: make unit 2 passed\n")


def develop_refactor(wt):
    report(wt, "develop-refactor", "RESULT: nothing left to tidy\nSUITE: make unit 2 passed\n")


def develop_diff(wt):
    git(wt, "rm", "-q", "tests/test_pins.py")
    git(wt, "commit", "-q", "-m", "test: delete the pins")
    report(wt, "develop-diff", "CALLER_BREAK: app.py | strip(line) | line\nSUITE: make unit 2 passed\n")


LEAVES = {"develop-red": develop_red, "develop-green": develop_green, "develop-refactor": develop_refactor,
          "develop-diff": develop_diff}


@pytest.mark.process("a real git repository walked through run-step.sh, replacement-proof.sh and diff-step.sh, every"
                     " leaf and verifier faked")
def test_6327_a_refactor_runs_its_replacement_group_to_the_end_and_its_predicate_then_holds(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    plan_publish = importlib.import_module("veri.plan_publish")
    github_queue = importlib.import_module("veri.github_queue")
    run_step, replacement_proof, diff_step = (
        importlib.import_module("veri." + name) for name in ("run_step", "replacement_proof", "diff_step"))
    stages = {name + ".sh": importlib.import_module("veri." + name.replace("-", "_")) for name in STAGES}
    real = fused.run_script

    def scripts(name, *args, cwd=None, env=None, stdin=None, out=None, err=None, run=None):
        base = os.path.basename(name)
        if base in stages:
            said, complained = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(complained), contextlib.chdir(cwd or "."):
                code = stages[base].main(list(args))
            return code, said.getvalue(), complained.getvalue()
        if base == "detach-leaf.sh" and args[1] in LEAVES:
            LEAVES[args[1]](wt)
            return 0, "", ""
        if base == "detach-leaf.sh":
            return 0, "", ""
        if base in CANNED:
            code, said = CANNED[base]
            if out is not None:
                (wt / out).write_text(said)
                said = ""
            return code, said, ""
        return real(name, *args, cwd=cwd, env=env, stdin=stdin, out=out, err=err, run=run)

    def gh(where, *args, **kw):
        return "## Acceptance criteria\n\n- [ ] the predicate\n" if ".body" in args else "https://github.com/o/r/pull/7\n"

    monkeypatch.setattr(fused, "run_script", scripts)
    monkeypatch.setattr(plan_publish, "gh", gh)
    monkeypatch.setattr(github_queue, "down", lambda top: False)

    wt = new_repo(tmp_path / ".tdd" / "wt" / "12", branch="tdd/12-replace")
    (wt / ".tdd").mkdir()
    env = {**IDENTITY, "VERI_ISSUE": "12", "VERI_SURROUND_MUTANTS": "1", "HOME": str(tmp_path)}
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    ledger = wt / ".tdd" / "issue-12.md"
    ledger.write_text("# Plan for #12\n\n" + "".join("- [ ] %s\n" % s for s in (SEAM, REPLACEMENT, MIGRATE, RETIRE)))
    rule = importlib.import_module("veri.ensure_run_state_ignored").RULE
    branch_base = commit_all(
        wt, "plan", **{".gitignore": "".join(line + "\n" for line in rule) + "__pycache__/\n",
                       "CLAUDE.md": "veri: one test file: %s\n" % ONE_TEST,
                       "region.py": "def old_strip(line):\n    return line.strip()\n",
                       "app.py": APP % ("region", "old_strip", "old_strip"), "tests__test_old.py": OLD_CASE})
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (wt, FAST))
    (wt / ".tdd" / "issue-12-branch-base").write_text(branch_base + "\n")
    (wt / ".tdd" / "issue-12-spec.md").write_text(
        "# spec\n\n## Refactor\n\n## Acceptance criteria\n\n- [ ] `%s` exits 0\n" % PREDICATE)

    def predicate():
        return subprocess.run(["sh", "-c", PREDICATE], cwd=wt, timeout=60).returncode

    def script(name, *args, stdin=None):
        return subprocess.run([str(SCRIPTS / name), *args], cwd=wt, input=stdin, capture_output=True, text=True,
                              timeout=60)

    def phase(step, name):
        ticked = script("tick-ledger.sh", "--phase", name, ".tdd/issue-12.md", step)
        assert ticked.returncode == 0, ticked.stderr
        commit_all(wt, "plan: %s done" % name)

    def walk(module, *args):
        code, out, err = run_cli(module, list(args), cwd=wt)
        return code, out.splitlines(), out + err

    before = predicate()

    phase(SEAM, "seam")
    (wt / "tests" / "test_pins.py").write_text(PINS)
    commit_all(wt, "test: pin the region")
    phase(SEAM, "surround")

    code, lines, said = walk(run_step, "12")
    assert (code, lines[-1]) == (0, "next=cycle"), said
    assert [line for line in lines if line in {stage + ".sh 12 exit 0" for stage in STAGES}] == [
        "red-half.sh 12 exit 0", "green-half.sh 12 exit 0", "refactor-half.sh 12 exit 0",
        "step-close.sh 12 exit 0"], said

    code, lines, said = walk(run_step, "12")
    assert (code, lines[-1]) == (1, "seam=none code=1 reason=unproven next=LEGACY.md"), said

    report(wt, "develop-breaks", "MUTANT: component.py | return line.strip() | return line\n")
    code, lines, said = walk(replacement_proof, "12")
    assert (code, lines[-1]) == (0, "component.py | return line.strip() | return line red"), said

    code, lines, said = walk(run_step, "12")
    assert (code, lines[-1].split(" next=")[0], lines[-1].split(" next=")[1].split("#")[0]) == (
        1, "seam=none code=1 reason=kind", "SKILL.md"), said

    (wt / "app.py").write_text(APP % ("component", "strip", "strip"))
    commit_all(wt, "refactor: move the caller")
    phase(MIGRATE, "migrate")
    scanned = script("no-product-caller.sh", "old_strip")
    assert scanned.returncode == 0, scanned.stdout + scanned.stderr
    git(wt, "rm", "-q", "region.py")
    commit_all(wt, "refactor: delete the region")
    phase(MIGRATE, "contract-b")

    code, lines, said = walk(diff_step, "12")
    assert (code, lines[-1]) == (0, "next=draft-pr"), said

    assert script("next-unchecked.sh", stdin=ledger.read_text()).returncode == 3
    assert git(wt, "status", "--porcelain") == ""
    assert git(wt, "ls-files", "tests").split() == ["tests/test_component.py", "tests/test_old.py"]
    assert (wt / "tests" / "test_old.py").read_text() == OLD_CASE
    assert (wt / TEST_PATH).read_text() == COMPONENT_CASE
    assert (before, predicate()) == (1, 0)
