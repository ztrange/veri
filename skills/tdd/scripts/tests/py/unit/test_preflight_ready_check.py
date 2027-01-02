"""In-process cases for veri/preflight.py: the ready-check call of step 2 (issue 4092)."""
import importlib
import os

import pytest
from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


def _front(monkeypatch, run_cli, tmp_path, answers=None):
    """Run preflight for #12 with every inner call answered 0 but those <answers> (basename → (code, out, err)) names;
    return (calls as (basename, args, cwd), exit code, stdout)."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True, exist_ok=True)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args, kwargs.get("cwd")))
        if answers and base in answers:
            return answers[base]
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    code, out, _ = run_cli(preflight, ["12", "my-slug"])
    return calls, code, out


def test_issue_4092_preflight_runs_ready_check_no_suites_after_step_2s_checks_and_before_step_3_creates_the_worktree(monkeypatch, run_cli, tmp_path):
    calls, _, out = _front(monkeypatch, run_cli, tmp_path)
    names = [n for n, _, _ in calls]

    assert names.index("leaf-launchable.sh") < names.index("ready-check.sh") < names.index("issue-worktree.sh"), names
    assert [args for n, args, _ in calls if n == "ready-check.sh"] == [("--no-suites",)], calls
    assert "ready-check.sh --no-suites exit 0" in out.splitlines(), out


@pytest.mark.parametrize("failing", ["leaf-launchable.sh", "gh"])
def test_issue_4092_a_failing_step_2_check_stops_preflight_before_ready_check_runs(monkeypatch, run_cli, tmp_path, failing):
    calls, code, out = _front(monkeypatch, run_cli, tmp_path, {failing: (1, "", "")})

    assert code == 1 and out.splitlines()[-1].startswith("stopped at 2 "), out
    assert "ready-check.sh" not in [n for n, _, _ in calls], calls


def _ready(*fails):
    """ready-check.sh's answer: every row ok but each of <fails> (a `fail  …` line)."""
    rows = ["ok    one test file", *fails, "ok    bash"]
    tail = f"not ready — {len(fails)} rows to fix" if fails else "ready"
    return (1 if fails else 0), "\n".join(rows + [tail]) + "\n", ""


REFUSING = ["fail  fast tier: add a `veri: fast tests:` line to CLAUDE.md",
            "fail  all tier: add a `veri: all tests:` line to CLAUDE.md",
            "fail  pull_request: add a workflow under .github/workflows/ that triggers on pull_request, add a `veri: ci on pr: 0|1` line to CLAUDE.md, or set VERI_CI_ON_PR",
            "fail  gh auth: run `gh auth login`",
            "fail  push access: ask for write access to the repository, or use an account that has it",
            "fail  label ready-for-agent:x: create the `ready-for-agent:x` label in the repository"]


@pytest.mark.parametrize("row", REFUSING)
def test_issue_4092_a_failing_refusing_row_stops_preflight_at_2_ready_check_with_exit_1_and_no_worktree(monkeypatch, run_cli, tmp_path, row):
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:x")
    calls, code, out = _front(monkeypatch, run_cli, tmp_path, {"ready-check.sh": _ready("fail  push: add a workflow", row)})
    lines = out.splitlines()

    assert code == 1, out
    assert row in lines, out
    assert lines[-1].startswith("stopped at 2 ready-check.sh"), out
    assert "issue-worktree.sh" not in [n for n, _, _ in calls], calls


WARNING = ["fail  push: add a workflow under .github/workflows/ that triggers on push to the default branch",
           "fail  label priority: gh label create priority", "fail  bypassPermissions: denied tools: `Bash`; look in …",
           "fail  one test file: add a `veri: one test file: <command>` line to CLAUDE.md"]


def test_issue_4092_any_other_failing_row_is_printed_and_preflight_goes_on_as_if_it_had_passed(monkeypatch, run_cli, tmp_path):
    calls, _, out = _front(monkeypatch, run_cli, tmp_path, {"ready-check.sh": _ready(*WARNING)})
    lines = out.splitlines()

    assert all(row in lines for row in WARNING), out
    assert not [line for line in lines if line.startswith("stopped at 2")], out
    assert "issue-worktree.sh" in [n for n, _, _ in calls], calls


def test_issue_4092_an_exit_2_from_ready_check_stops_preflight_at_2_ready_check_with_exit_2(monkeypatch, run_cli, tmp_path):
    calls, code, out = _front(monkeypatch, run_cli, tmp_path, {"ready-check.sh": (2, "", "ready-check.sh: not a git repository\n")})

    assert code == 2, out
    assert out.splitlines()[-1].startswith("stopped at 2 ready-check.sh"), out
    assert "issue-worktree.sh" not in [n for n, _, _ in calls], calls


@pytest.mark.parametrize("answer", [_ready(REFUSING[2]), (2, "", "ready-check.sh: not a git repository\n")])
def test_issue_4092_a_stop_at_2_ready_check_writes_no_event_and_posts_no_comment(monkeypatch, run_cli, tmp_path, answer):
    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.chdir(repo)
    calls, code, out = _front(monkeypatch, run_cli, tmp_path, {"ready-check.sh": answer})
    names = [n for n, _, _ in calls]

    assert out.splitlines()[-1].startswith("stopped at 2 ready-check.sh"), out
    assert not {"preflight-refused.sh", "event.sh", "comment.sh"} & set(names), names
    assert not [args for n, args, _ in calls if n == "gh" and any("comment" in a for a in args)], calls
    assert not (repo / ".tdd" / "wt" / "12").exists()
