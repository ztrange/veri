"""Cases for veri/red_half.py that need a real repository: which cases a step added is read from its commits."""
import importlib
import subprocess

import pytest

from repo_builder import new_repo

EARLIER = "the component reads a line ⟦replacement⟧"
ORDINARY = "the old reader is pinned"
STEP = "the component reads two lines ⟦replacement⟧"
SUITE = "tests/test_b.py"


@pytest.mark.process("git")
def test_6323_a_replacement_steps_holds_naming_cases_no_earlier_replacement_step_added_is_a_rejected_red(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    fused_step = importlib.import_module("veri.fused_step")
    red_half = importlib.import_module("veri.red_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / "tests").mkdir()

    def git(*args):
        subprocess.run(["git", "-C", str(wt), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       check=True, stdout=subprocess.DEVNULL)

    def commit(cases, ticked):
        (wt / SUITE).write_text("".join("def %s():\n    pass\n\n\n" % case for case in cases))
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n" + "".join(
            "- [%s] %s\n" % ("x" if step in ticked else " ", step) for step in (EARLIER, ORDINARY, STEP)))
        git("add", "-f", SUITE, ".tdd/issue-12.md")
        git("commit", "-q", "-m", "c")

    new_repo(wt)
    commit(["test_old"], [])
    commit(["test_old", "test_built"], [EARLIER])
    commit(["test_old", "test_built", "test_pin"], [EARLIER, ORDINARY])
    covering = ["%s::%s" % (SUITE, case) for case in ("test_old", "test_built", "test_pin")]
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\n" % " | ".join(covering)
    for name, text in {"issue-12-branch-base": "abc1234\n", "issue-12-spec.md": "# spec\n", "develop-red.out": "{}\n",
                       "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % wt}.items():
        (wt / ".tdd" / name).write_text(text)
    real, launched = fused.run_script, []

    def run_script(name, *args, **kw):
        if name == "git":
            return real(name, *args, **kw)
        if name.endswith("detach-leaf.sh"):
            launched.append(args[1])
        if name.endswith("extract-result.sh"):
            return 0, report, ""
        if name.endswith(("stop-requested.sh", "red-divergence.sh")):
            return 3, "", ""
        if name.endswith("step-cost.sh"):
            return 0, "1.00\n", ""
        if name.endswith("step-budget.sh"):
            return 0, "12\n120\n", ""
        return 0, "", ""

    monkeypatch.setattr(fused, "run_script", run_script)
    code, out, err = run_cli(red_half, ["12"], cwd=str(tmp_path))

    path = wt / ".tdd" / "verify-red.reason"
    reason = path.read_text() if path.exists() else ""
    record = fused_step.rejected(str(wt), "12", "red-half", STEP)
    assert ([case for case in covering if case in reason], code, len(reason.splitlines()), record is not None,
            "verdict-red" in launched) == ([covering[0], covering[2]], 1, 1, True, False), (out, err)


def _py_class(name):
    return "class %s:\n    def test_same(self):\n        pass\n\n\n" % name


@pytest.mark.process("git")
@pytest.mark.parametrize("suite, before, added, covering, unadded", [
    ("tests/b.test.ts", "describe('GET /old', () => {\n  it('is there', () => {});\n});\n",
     "describe('GET /x', () => {\n  it('answers a page', () => {});\n});\n",
     ["tests/b.test.ts::GET /x > answers a page", "tests/b.test.ts::GET /old > is there"],
     ["tests/b.test.ts::GET /old > is there"]),
    ("tests/b_test.go", "package b\n\nfunc TestOld(t *testing.T) {}\n",
     '\nfunc TestRead(t *testing.T) {\n\tt.Run("two", func(t *testing.T) {})\n}\n',
     ["tests/b_test.go::TestRead/two", "tests/b_test.go::TestOld"], ["tests/b_test.go::TestOld"]),
    (SUITE, _py_class("TestOld"), _py_class("TestNew"),
     [SUITE + "::TestNew::test_same", SUITE + "::TestOld::test_same"], [SUITE + "::TestOld::test_same"]),
], ids=["js", "go", "pytest-class"])
def test_6323_a_replacement_steps_holds_finds_the_case_behind_each_id_form(
        tmp_path, monkeypatch, run_cli, suite, before, added, covering, unadded):
    fused = importlib.import_module("veri.fused")
    fused_step = importlib.import_module("veri.fused_step")
    red_half = importlib.import_module("veri.red_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / "tests").mkdir()

    def git(*args):
        subprocess.run(["git", "-C", str(wt), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       check=True, stdout=subprocess.DEVNULL)

    def commit(source, mark):
        (wt / suite).write_text(source)
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n- [%s] %s\n- [ ] %s\n" % (mark, EARLIER, STEP))
        git("add", "-f", suite, ".tdd/issue-12.md")
        git("commit", "-q", "-m", "c")

    new_repo(wt)
    commit(before, " ")
    commit(before + added, "x")
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\n" % " | ".join(covering)
    for name, text in {"issue-12-branch-base": "abc1234\n", "issue-12-spec.md": "# spec\n", "develop-red.out": "{}\n",
                       "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % wt}.items():
        (wt / ".tdd" / name).write_text(text)
    real = fused.run_script
    answers = {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""), "red-divergence.sh": (3, ""),
               "step-cost.sh": (0, "1.00\n"), "step-budget.sh": (0, "12\n120\n")}

    def run_script(name, *args, **kw):
        if name == "git":
            return real(name, *args, **kw)
        return (*answers.get(name.rsplit("/", 1)[-1], (0, "")), "")

    monkeypatch.setattr(fused, "run_script", run_script)
    code, out, err = run_cli(red_half, ["12"], cwd=str(tmp_path))

    path = wt / ".tdd" / "verify-red.reason"
    reason = path.read_text() if path.exists() else ""
    record = fused_step.rejected(str(wt), "12", "red-half", STEP)
    assert ([test_id for test_id in covering if test_id in reason], code, record is not None) == (
        unadded, 1, bool(unadded)), (out, err)


@pytest.mark.process("git")
def test_6323_a_replacement_steps_holds_naming_only_cases_earlier_replacement_steps_added_stops_as_today(
        tmp_path, monkeypatch, run_cli):
    fused = importlib.import_module("veri.fused")
    fused_step = importlib.import_module("veri.fused_step")
    red_half = importlib.import_module("veri.red_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / "tests").mkdir()
    second = "the component skips a blank line ⟦replacement⟧"

    def git(*args):
        subprocess.run(["git", "-C", str(wt), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       check=True, stdout=subprocess.DEVNULL)

    def commit(cases, ticked):
        (wt / SUITE).write_text("".join("def %s():\n    pass\n\n\n" % case for case in cases))
        (wt / ".tdd" / "issue-12.md").write_text("# Plan for #12\n\n" + "".join(
            "- [%s] %s\n" % ("x" if step in ticked else " ", step) for step in (EARLIER, second, STEP)))
        git("add", "-f", SUITE, ".tdd/issue-12.md")
        git("commit", "-q", "-m", "c")

    new_repo(wt)
    commit(["test_old"], [])
    commit(["test_old", "test_built"], [EARLIER])
    commit(["test_old", "test_built", "test_skips"], [EARLIER, second])
    covering = " | ".join("%s::%s" % (SUITE, case) for case in ("test_built", "test_skips"))
    report = "AGAINST_UNMODIFIED: HOLDS\nCOVERING_TESTS: %s\n" % covering
    for name, text in {"issue-12-branch-base": "abc1234\n", "issue-12-spec.md": "# spec\n", "develop-red.out": "{}\n",
                       "issue-12-preflight": "worktree=%s\nfast_cmd=make unit\n" % wt}.items():
        (wt / ".tdd" / name).write_text(text)
    real, launched = fused.run_script, []
    answers = {"extract-result.sh": (0, report), "stop-requested.sh": (3, ""), "red-divergence.sh": (3, ""),
               "step-cost.sh": (0, "1.00\n"), "step-budget.sh": (0, "12\n120\n")}

    def run_script(name, *args, **kw):
        if name == "git":
            return real(name, *args, **kw)
        if name.endswith("detach-leaf.sh"):
            launched.append(args[1])
        return (*answers.get(name.rsplit("/", 1)[-1], (0, "")), "")

    monkeypatch.setattr(fused, "run_script", run_script)
    code, out, err = run_cli(red_half, ["12"], cwd=str(tmp_path))

    assert (code, out.splitlines()[-1], (wt / ".tdd" / "verify-red.reason").exists(),
            fused_step.rejected(str(wt), "12", "red-half", STEP), "verdict-red" in launched) == (
        1, "stopped at 2 COVERING_TESTS: " + covering, False, None, False), (out, err)
