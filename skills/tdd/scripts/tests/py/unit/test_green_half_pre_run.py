"""In-process cases for veri/green_half.py: the fast and changed runs made before verify-green (#4860, #6204)."""
import importlib
import os

import pytest
from green_half_support import (
    BRANCH_BASE,
    PRE_RUN,
    STEP,
    Fake,
    _short,
    make_green,
)


@pytest.fixture
def green(monkeypatch, run_cli, tmp_path):
    return make_green(monkeypatch, run_cli, tmp_path)


class Writes(Fake):
    """A Fake that writes a call's answer to its `out` file under its cwd, as a real redirection would."""

    def __call__(self, name, *args, cwd=None, env=None, **kw):
        code, out, err = super().__call__(name, *args, cwd=cwd, env=env, **kw)
        if kw.get("out") and os.path.basename(name) in PRE_RUN:
            with open(os.path.join(cwd, kw["out"]), "w") as f:
                f.write(out)
            return code, "", err
        return code, out, err


def _pre_runs(fake):
    """The (args, cwd, out) of each timed-test-run.sh call made before verdict-green's launch."""
    at = fake.launched().index("verdict-green")
    launch = [c for c in fake.calls if c[0] == "detach-leaf.sh"][at]
    return [(c[1], c[2], c[4]["out"]) for c in fake.calls[:fake.calls.index(launch)] if c[0] == "timed-test-run.sh"]


def _lines(monkeypatch, lines):
    run_line = importlib.import_module("veri.run_line")

    def answer(root=".", branch_base=""):
        if isinstance(lines, Exception):
            raise lines
        return lines
    monkeypatch.setattr(run_line, "run_lines", answer)


VERDICT_LAUNCH = ("supervise.sh", "verdict-green", "run-verdict.sh", "--step", STEP, "--fast-cmd", "make unit",
                  "--branch-base", BRANCH_BASE, "green", ".tdd/issue-12-spec.md", "tests/test_a.py",
                  "tests/test_a.py::test_one")


def _verdict_launch(fake):
    return _short([c for c in fake.calls if c[0] == "detach-leaf.sh"][fake.launched().index("verdict-green")][1])


def test_4860_before_verify_green_it_runs_the_fast_tier_on_the_worktree_through_timed_test_run(green, monkeypatch):
    _lines(monkeypatch, run_line_own())
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (3, "")}))

    assert code == 0, out
    assert _pre_runs(fake)[0] == (("fast", "", "make", "unit"), str(green.wt), ".tdd/green-pre-run-fast.out")
    assert fake.call("timed-test-run.sh")[3]["VERI_ISSUE"] == "12"


def run_line_own():
    return importlib.import_module("veri.run_line").OWN


@pytest.mark.parametrize("lines, command", [
    (None, ["make", "test", "TESTS=tests/a.py tests/b c.py"]),
    ((b"pytest -q --x <those paths>", b"single"), ["pytest", "-q", "--x", "tests/a.py", "tests/b c.py"]),
    ((b"sh -c 'for f; do t \"$f\"; done' sh <those paths>", b"single"),
     ["sh", "-c", 'for f; do t "$f"; done', "sh", "tests/a.py", "tests/b c.py"])])
def test_4860_after_the_fast_run_it_runs_the_changed_tier_over_what_affected_suites_head_prints_with_the_leafs_command(
        green, monkeypatch, lines, command):
    _lines(monkeypatch, lines or run_line_own())
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\ntests/b c.py\n")}))

    assert code == 0, out
    assert fake.call("affected-suites.sh")[1:3] == (("HEAD",), str(green.wt))
    assert _pre_runs(fake)[1] == (("changed", "tests/a.py tests/b c.py", *command), str(green.wt),
                                  ".tdd/green-pre-run-changed.out")
    names = [c[0] for c in fake.calls]
    assert names.index("timed-test-run.sh") < names.index("affected-suites.sh")
    assert _verdict_launch(fake) == VERDICT_LAUNCH


@pytest.mark.parametrize("affected", [(3, ""), (2, "tests/a.py\n"), (1, "tests/a.py\n"), (127, ""),
                                      (-9, "tests/a.py\n"), OSError("cannot start")])
def test_4860_an_affected_suites_exit_other_than_0_makes_no_changed_run_and_verify_green_launches_unchanged(
        green, monkeypatch, affected):
    _lines(monkeypatch, run_line_own())
    fake = (Unstartable() if isinstance(affected, Exception)
            else Writes({("affected-suites.sh", None): affected}))
    code, out, err, fake = green(fake=fake)

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast"]
    assert _verdict_launch(fake) == VERDICT_LAUNCH


class Unstartable(Writes):
    """affected-suites.sh cannot start: its run raises OSError, as subprocess.run does for a missing file."""

    def __call__(self, name, *args, **kw):
        if os.path.basename(name) == "affected-suites.sh":
            self.calls.append(("affected-suites.sh", args, kw.get("cwd"), kw.get("env"), kw))
            raise OSError("cannot start")
        return super().__call__(name, *args, **kw)


@pytest.mark.parametrize("lines", ["undeclared", "unresolved"])
def test_4860_a_project_with_no_test_command_or_an_unresolved_base_makes_no_changed_run(green, monkeypatch, lines):
    run_line = importlib.import_module("veri.run_line")
    _lines(monkeypatch, (run_line.UNDECLARED, run_line.UNDECLARED) if lines == "undeclared"
           else run_line.BaseUnresolved(BRANCH_BASE))
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast"]
    assert _verdict_launch(fake) == VERDICT_LAUNCH


@pytest.mark.parametrize("status", [1, 2, 127, -9])
def test_4860_a_non_zero_pre_run_does_not_stop_the_half_and_verify_green_launches_unchanged(green, monkeypatch,
                                                                                           status):
    _lines(monkeypatch, run_line_own())
    code, out, err, fake = green(fake=Writes({("timed-test-run.sh", None): (status, "red\n"),
                                              ("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast", "changed"]
    assert _verdict_launch(fake) == VERDICT_LAUNCH


def test_5083_pre_run_hands_a_chained_fast_line_to_timed_test_run_as_sh_c(green, monkeypatch):
    chained = "npm run lint && npm run typecheck && npm test"
    (green.wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=%s\n" % (green.wt, chained))
    _lines(monkeypatch, run_line_own())
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (3, "")}))

    assert code == 0, out
    assert _pre_runs(fake)[0] == (("fast", "", "sh", "-c", chained), str(green.wt), ".tdd/green-pre-run-fast.out")


def test_5083_changed_command_hands_a_chained_fast_fallback_line_to_timed_test_run_as_sh_c(green, monkeypatch):
    chained = b"npm run lint && npm run typecheck && npm test"
    _lines(monkeypatch, (chained, chained))
    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert _pre_runs(fake)[1] == (("changed", "tests/a.py", "sh", "-c", chained.decode()), str(green.wt),
                                  ".tdd/green-pre-run-changed.out")


def test_5083_run_line_argv_hands_a_line_chained_with_or_or_semicolon_to_sh_c():
    run_line = importlib.import_module("veri.run_line")

    assert [run_line.argv(line) for line in ("npm run lint || true", "make lint ; make unit")] == [
        ["sh", "-c", "npm run lint || true"], ["sh", "-c", "make lint ; make unit"]]


def test_5083_run_line_argv_hands_a_line_piped_backgrounded_or_ending_a_case_branch_to_sh_c():
    run_line = importlib.import_module("veri.run_line")
    lines = ("npm test | tee out", "make lint & make unit", 'case "$CI" in "") make unit ;; esac')

    assert [run_line.argv(line) for line in lines] == [["sh", "-c", line] for line in lines]


@pytest.mark.parametrize("fast, changed, affected", [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 3)],
                         ids=["both-green", "fast-red", "changed-red", "no-changed-run"])
def test_what_the_pre_runs_created_or_rewrote_is_uid_and_gid_1000_when_verify_green_launches_issue_6158(
        green, monkeypatch, fast, changed, affected):
    _lines(monkeypatch, run_line_own())
    rewritten = green.wt / "dist" / "rewritten"
    rewritten.parent.mkdir()
    rewritten.write_text("before\n")
    owners, at_launch, made = {}, {}, []

    class Builds(Writes):
        def __call__(self, name, *args, cwd=None, env=None, **kw):
            answer = super().__call__(name, *args, cwd=cwd, env=env, **kw)
            base = os.path.basename(name)
            if base == "timed-test-run.sh":
                top = green.wt / ("build-" + args[0])
                (top / "nested").mkdir(parents=True)
                (top / "nested" / "file").write_text("built\n")
                rewritten.write_text("by the %s run\n" % args[0])
                made.extend([top, top / "nested", top / "nested" / "file"])
                return {"fast": fast, "changed": changed}[args[0]], answer[1], answer[2]
            if base == "detach-leaf.sh" and args[1] == "verdict-green":
                at_launch.update(owners)
            return answer

    def record_owner(path, uid, gid, **kwargs):
        owners[os.path.abspath(path)] = (uid, gid)

    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    code, out, err, fake = green(fake=Builds({("affected-suites.sh", None): (affected, "tests/a.py\n")}))

    assert (code, len(made)) == (0, 3 if affected else 6), out
    expected = {str(p.relative_to(green.wt)): (1000, 1000) for p in [*made, rewritten]}
    assert {name: at_launch.get(str(green.wt / name)) for name in expected} == expected


@pytest.mark.parametrize("euid, remote", [(1000, "true"), (0, None)], ids=["not-root-remote", "root-not-remote"])
def test_outside_a_cloud_root_run_green_half_changes_no_ownership_issue_6158(green, monkeypatch, euid, remote):
    _lines(monkeypatch, run_line_own())
    chowned = []
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda path, uid, gid, **kwargs: chowned.append((path, uid, gid)))
    if remote is None:
        monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)

    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert [args[0] for args, _, _ in _pre_runs(fake)] == ["fast", "changed"]
    assert chowned == []


def _run_ahead(monkeypatch, tmp_path, fake, branch_base=BRANCH_BASE):
    """run_ahead called directly, the worktree <tmp_path> and `make unit` the settled fast tier."""
    fused, fused_step, green_half = (importlib.import_module("veri." + name)
                                     for name in ("fused", "fused_step", "green_half"))
    (tmp_path / ".tdd").mkdir()
    monkeypatch.setattr(fused, "run_script", fake)
    ctx = fused_step.StepRun("12", str(tmp_path), STEP, {})
    green_half.run_ahead(ctx, {"fast_cmd": "make unit"}, branch_base)


def test_6204_run_ahead_makes_the_fast_then_the_changed_run_for_the_ctx_step_with_the_settled_fast_cmd(
        monkeypatch, tmp_path):
    run_line = importlib.import_module("veri.run_line")
    for name in ("VERI_ISSUE", "VERI_STEP", "VERI_TEST_CMD"):
        monkeypatch.delenv(name, raising=False)
    bases = []

    def lines(root=".", branch_base=""):
        bases.append((root, branch_base))
        return run_line.OWN
    monkeypatch.setattr(run_line, "run_lines", lines)
    fake = Writes({("affected-suites.sh", None): (0, "tests/a.py\ntests/b.py\n")})

    _run_ahead(monkeypatch, tmp_path, fake)

    assert [(c[0], c[1], c[2], c[4]["out"]) for c in fake.calls] == [
        ("timed-test-run.sh", ("fast", "", "make", "unit"), str(tmp_path), ".tdd/green-pre-run-fast.out"),
        ("affected-suites.sh", ("HEAD",), str(tmp_path), ".tdd/green-pre-run-affected.out"),
        ("timed-test-run.sh", ("changed", "tests/a.py tests/b.py", "make", "test", "TESTS=tests/a.py tests/b.py"),
         str(tmp_path), ".tdd/green-pre-run-changed.out")]
    assert [(c[3].get("VERI_ISSUE"), c[3].get("VERI_STEP"), c[3].get("VERI_TEST_CMD")) for c in fake.calls] == [
        ("12", STEP, "make unit")] * 3
    assert bases == [(str(tmp_path), BRANCH_BASE)]


def test_6204_run_ahead_returns_after_red_runs_and_then_hands_the_ctx_worktree_to_the_leaf_user(
        monkeypatch, tmp_path):
    _lines(monkeypatch, run_line_own())
    fake = Writes({("timed-test-run.sh", None): (1, "red\n"), ("affected-suites.sh", None): (0, "tests/a.py\n")})
    handed = []
    monkeypatch.setattr(importlib.import_module("veri.pinned_scripts"), "hand_to_leaf_user",
                        lambda wt: handed.append((wt, [c[0] for c in fake.calls])))

    _run_ahead(monkeypatch, tmp_path, fake)

    assert handed == [(str(tmp_path), ["timed-test-run.sh", "affected-suites.sh", "timed-test-run.sh"])]


def test_6204_launch_verdict_makes_the_changed_run_with_the_command_declared_at_the_resolved_branch_base(
        green, monkeypatch):
    def lines(root=".", branch_base=""):
        return (b"at-base <those paths>" if branch_base == BRANCH_BASE else b"not-at-base <those paths>"), b"single"
    monkeypatch.setattr(importlib.import_module("veri.run_line"), "run_lines", lines)

    code, out, err, fake = green(fake=Writes({("affected-suites.sh", None): (0, "tests/a.py\n")}))

    assert code == 0, out
    assert _pre_runs(fake)[1][0] == ("changed", "tests/a.py", "at-base", "tests/a.py")
