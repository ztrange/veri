"""In-process cases for veri/preflight.py: a base commit CI already ran green, and the baseline record (issue 4337)."""
import importlib
import os

import pytest
from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401

SHA_4337 = "c" * 40


def _ci_answer_4337(**run):
    import json
    return json.dumps([dict({"headSha": SHA_4337, "status": "completed", "conclusion": "success", "event": "push"}, **run)]) + "\n"


TREE_4337 = "e" * 40


def _ci_run(monkeypatch, run_cli, tmp_path, ci=None, gh_code=0, fast_code=0, outage=None):
    """Preflight with `gh run list` answering <ci> (exit <gh_code>), HEAD at the answered commit and <outage> as
    the main working tree's .tdd/github-outage: (exit code, stdout, the detach-command.sh starts, every call)."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".github" / "workflows").mkdir(parents=True)
    (wt / ".github" / "workflows" / "ci.yml").write_text("name: CI\non:\n  push:\n")
    if outage is not None:
        (wt / ".tdd" / "github-outage").write_text(outage)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, SHA_4337 + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD^{tree}"):
            return 0, TREE_4337 + "\n", ""
        if base == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
            return fast_code, "", ""
        if base == "gh" and args[:2] == ("run", "list"):
            return gh_code, ci if ci is not None else _ci_answer_4337(), ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "reuse 55\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    code, out, err = run_cli(preflight, ["12", "my-slug"])
    starts = [a for b, a in calls if b == "detach-command.sh" and a[0] == "start"]
    return code, out, starts, calls


def test_4337_a_base_commit_whose_ci_run_concluded_success_starts_no_baseline_run_and_goes_on(
        monkeypatch, run_cli, tmp_path):
    code, out, starts, calls = _ci_run(monkeypatch, run_cli, tmp_path)

    gh = [a for b, a in calls if b == "gh" and a[:2] == ("run", "list")]
    assert gh and "--commit" in gh[0] and gh[0][gh[0].index("--commit") + 1] == SHA_4337
    assert gh[0][gh[0].index("--workflow") + 1] == "CI"
    assert starts == []
    assert calls[-1][0] == "leaf-timeout.sh" and calls[-1][1][1:] == ("--full", "55", "--reused")
    assert code == 0


def test_a_fresh_preflight_under_an_actions_outage_reads_no_ci_runs_and_runs_the_baseline(
        monkeypatch, run_cli, tmp_path):
    code, out, starts, calls = _ci_run(
        monkeypatch, run_cli, tmp_path, outage="Incident with Actions\tActions, Pull Requests\t2026-11-16 05:59\t42\n")

    assert [a[:2] for b, a in calls if b == "gh" and a[:2] == ("run", "list")] == []
    assert [s[2:] for s in starts] == [("sh", "-c", "make unit")]
    assert code == 0


def test_an_actions_outage_in_the_main_working_tree_stops_a_linked_worktrees_preflight_reading_ci_runs(
        monkeypatch, run_cli, tmp_path):
    gitdir = tmp_path / "main" / ".git" / "worktrees" / "wt"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n")
    (tmp_path / "main" / ".tdd").mkdir()
    (tmp_path / "main" / ".tdd" / "github-outage").write_text(
        "Incident with Actions\tActions, Pull Requests\t2026-11-16 05:59\t42\n")
    (tmp_path / "wt").mkdir()
    (tmp_path / "wt" / ".git").write_text("gitdir: %s\n" % gitdir)

    code, out, starts, calls = _ci_run(monkeypatch, run_cli, tmp_path)

    assert [a[:2] for b, a in calls if b == "gh" and a[:2] == ("run", "list")] == []
    assert [s[2:] for s in starts] == [("sh", "-c", "make unit")]
    assert code == 0


@pytest.mark.parametrize("ci, gh_code", [
    (_ci_answer_4337(conclusion="failure"), 0),
    (_ci_answer_4337(status="in_progress", conclusion=""), 0),
    (_ci_answer_4337(status="queued", conclusion="success"), 0),
    ("[]\n", 0),
    ("not json\n", 0),
    (_ci_answer_4337(), 1),
    (_ci_answer_4337(headSha="d" * 40), 0),
    (_ci_answer_4337(event="pull_request"), 0),
], ids=["red", "pending", "not-completed", "absent", "unparseable", "gh-failure", "another-sha", "pull-request"])
def test_4337_a_ci_answer_that_is_not_success_on_the_sha_under_test_runs_the_baseline(
        monkeypatch, run_cli, tmp_path, ci, gh_code):
    code, out, starts, calls = _ci_run(monkeypatch, run_cli, tmp_path, ci=ci, gh_code=gh_code)

    assert [s[2:] for s in starts] == [("sh", "-c", "make unit")]
    assert code == 0


@pytest.mark.parametrize("ci, fast_code, records", [("[]\n", 0, True), ("[]\n", 1, False), (None, 0, False)],
                         ids=["ran-green", "ran-red", "ci-skipped"])
def test_4337_a_baseline_that_ran_green_is_recorded_under_its_tree_and_commands_and_no_other_is(
        monkeypatch, run_cli, tmp_path, ci, fast_code, records):
    code, out, starts, calls = _ci_run(monkeypatch, run_cli, tmp_path, ci=ci, fast_code=fast_code)

    recorded = [a for b, a in calls if b == "baseline-full-tier.sh" and a[:1] == ("--record-green",)]
    assert recorded == ([("--record-green", "12", TREE_4337, "make unit", "make test")] if records else [])


def test_4337_a_baseline_skipped_on_cis_word_whose_full_tier_was_waited_on_writes_no_record(
        monkeypatch, run_cli, tmp_path):
    """A skipped fast tier, then a full tier still running when the first call returns: the second call, which finds
    it green, must not record a baseline that never ran its fast tier."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".github" / "workflows").mkdir(parents=True)
    (wt / ".github" / "workflows" / "checks.yml").write_text("name: Checks\non:\n  push:\n")
    calls = []
    full_waits = iter([3, 0])

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, SHA_4337 + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD^{tree}"):
            return 0, TREE_4337 + "\n", ""
        if base == "detach-command.sh" and args[:2] == ("wait", "preflight-full-12"):
            return next(full_waits), "", ""
        if base == "gh" and args[:2] == ("run", "list"):
            return 0, _ci_answer_4337(), ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    first = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)
    second = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)

    assert (first[0], first[1].splitlines()[-1], second[0]) == (3, "waiting on preflight-full-12", 0)
    assert [a for b, a in calls if b == "detach-command.sh" and a[:2] == ("start", "preflight-fast-12")] == []
    assert [a for b, a in calls if b == "baseline-full-tier.sh" and a[:1] == ("--record-green",)] == []
    assert {a[a.index("--workflow") + 1] for b, a in calls if b == "gh" and a[:2] == ("run", "list")} == {"Checks"}


def test_4337_a_fast_tier_that_ran_and_was_waited_on_to_green_is_recorded(monkeypatch, run_cli, tmp_path):
    """A fast tier still running when the first call returns, found green by the second call: it ran, so it records."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    fast_waits = iter([3, 0])

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD^{tree}"):
            return 0, TREE_4337 + "\n", ""
        if base == "detach-command.sh" and args[:2] == ("wait", "preflight-fast-12"):
            return next(fast_waits), "", ""
        if base == "gh" and args[:2] == ("run", "list"):
            return 0, "[]\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "reuse 55\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    first = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)
    second = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)

    assert (first[0], first[1].splitlines()[-1], second[0]) == (3, "waiting on preflight-fast-12", 0)
    assert [a for b, a in calls if b == "baseline-full-tier.sh" and a[:1] == ("--record-green",)] == [
        ("--record-green", "12", TREE_4337, "make unit", "make test")]


def test_4835_a_skipped_baseline_pins_0_seconds_and_hands_0_to_leaf_timeout_not_the_seconds_the_skip_took(
        monkeypatch, run_cli, tmp_path):
    import itertools
    import types
    ticks = itertools.count(1000.0, 0.4)
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: next(ticks)))

    code, out, starts, calls = _ci_run(monkeypatch, run_cli, tmp_path)

    written = (tmp_path / "wt" / ".tdd" / "issue-12-preflight").read_text().splitlines()
    pinned = [line for line in written if line.startswith("baseline=")]
    timeouts = [a for b, a in calls if b == "leaf-timeout.sh"]
    assert (code, starts, pinned, timeouts) == (0, [], ["baseline=0"], [("0", "--full", "55", "--reused")])
