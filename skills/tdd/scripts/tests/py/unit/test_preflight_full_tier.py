"""In-process cases for veri/preflight.py: step 3's baseline and full tier, waited on, resumed and reused."""
import importlib
import os

from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


def test_3771_h_after_the_claim_step_3_runs_setup_body_detect_fast_baseline_full_tier_and_records_the_time(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        env = kwargs.get("env") or {}
        entry = [base, args, str(kwargs.get("cwd")), env.get("VERI_ISSUE")]
        if base == "requirements-preflight.sh":
            entry.append(open(args[0]).read())
        calls.append(entry)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "gh" and args[:1] == ("api",) and "issues/12" in args[1]:
            return 0, "ISSUE BODY\n", ""
        if base == "git" and args == ("merge-base", "HEAD", "origin/HEAD"):
            return 0, "b45e\n", ""
        if base == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n", "one test file": "make test TESTS=x\n"}[args[1]], ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    names = [c[0] for c in calls]
    tail = calls[names.index("unlabel-issue.sh") + 1:]
    alone_calls = [c for c in tail if c[0] == "detect-test-command.sh" and c[1][:2] == ("--tier", "one test file")]
    tail = [c for c in tail if c not in alone_calls]
    # The green-record and CI reads (#4337) before the fast tier are pinned by their own cases.
    early = [c for c in tail if c[0] == "detect-test-command.sh" and c[1][:2] == ("--tier", "all")][:1]
    merge_base = [c for c in tail if c[1][:1] == ("merge-base",)]
    tail = [c for c in tail if c[1][:2] not in (("rev-parse", "HEAD"), ("run", "list"), ("rev-parse", "HEAD^{tree}"))
            and c not in merge_base
            and c[1][:1] != ("--green",) and not any(c is e for e in early)]
    body = tail[2][1][0] if len(tail) > 2 and tail[2][1] else None
    assert [(c[0], c[1][:1] if c[0] == "gh" else c[1][:2] if c[0] == "detect-test-command.sh" else c[1][:1]) for c in tail[:3]] == [
        ("worktree-setup.sh", ("12",)),
        ("gh", ("api",)),
        ("requirements-preflight.sh", (body,)),
    ]
    assert tail[1][1] == ("api", "repos/{owner}/{repo}/issues/12", "-q", ".body")
    assert body and not os.path.abspath(body).startswith(str(wt))
    assert tail[2][4] == "ISSUE BODY\n"
    assert [(c[0], c[1][:4]) for c in tail[3:4]] == [("detect-test-command.sh", ("--tier", "fast", "--issue", body))]
    # The fast command is read at the branch base, the merge base of HEAD and origin/HEAD (#4263).
    assert [c[:3] for c in merge_base] == [["git", ("merge-base", "HEAD", "origin/HEAD"), str(wt)]]
    assert calls.index(merge_base[0]) < calls.index(tail[3])
    assert tail[3][1][4:] == ("--at", "b45e", str(wt))
    fast_start, fast_wait = tail[4], tail[5]
    assert fast_start[0] == "detach-command.sh" and fast_start[1][0] == "start" and fast_start[1][2:] == ("sh", "-c", "make unit")
    assert fast_wait[0] == "detach-command.sh" and fast_wait[1][:2] == ("wait", fast_start[1][1])
    assert tail[6][:2] == ["detect-test-command.sh", ("--tier", "all", "--issue", body, str(wt))]
    assert tail[7][:2] == ["baseline-full-tier.sh", ("12", "make test")]
    full_start, full_wait = tail[8], tail[9]
    assert full_start[0] == "detach-command.sh" and full_start[1][0] == "start" and full_start[1][2:] == ("sh", "-c", "make test")
    assert full_wait[0] == "detach-command.sh" and full_wait[1][:2] == ("wait", full_start[1][1])
    assert tail[10][0] == "full-tier-time.sh" and tail[10][1][0] == "--record" and tail[10][1][1].isdigit()
    assert tail[10][1][2:] == ("make test",)
    assert [c[3] for c in (fast_start, fast_wait, full_start, full_wait)] == ["12"] * 4
    assert all(c[2] == str(wt) for c in tail[:11])
    assert len(tail) >= 11
    assert len(alone_calls) == 1
    assert alone_calls[0][1] == ("--tier", "one test file", "--issue", body, str(wt))
    assert alone_calls[0][2] == str(wt)


def test_3771_i_red_baseline_wait_exit_1_stops_at_3_with_no_later_call_no_flake_read_and_no_suite_flake_event(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, "make unit\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            return 1, "FAILED tests/test_x.py::test_y\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    assert code == 1
    assert out.splitlines()[-1] == "stopped at 3 detach-command.sh wait"
    assert calls[-1][0] == "detach-command.sh" and calls[-1][1][0] == "wait"
    assert [c for c in calls if c[0] == "detach-command.sh"].__len__() == 2
    assert "baseline-full-tier.sh" not in [n for n, a in calls if a[:1] != ("--green",)]
    assert "event.sh" not in [n for n, _ in calls]


def test_3771_j_baseline_wait_exit_3_makes_no_later_call_exits_3_and_ends_on_waiting_on_the_run_name(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, "make unit\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            return 3, "still running\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    start = next(a for b, a in calls if b == "detach-command.sh" and a[0] == "start")
    assert code == 3
    assert (calls[-1][0], calls[-1][1][:2]) == ("detach-command.sh", ("wait", start[1]))
    assert out.splitlines()[-1] == "waiting on " + start[1]


def test_3771_l_called_again_after_the_baseline_wait_exit_3_continues_from_that_wait_with_no_second_claim_or_start(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, "make unit\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            return 3, "still running\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    first, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
    run_name = next(a[1] for b, a in calls if b == "detach-command.sh" and a[0] == "start")
    calls.clear()
    second, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))

    assert first == 3
    assert (calls[0][0], calls[0][1][:2]) == ("detach-command.sh", ("wait", run_name))
    names = [b for b, _ in calls]
    assert "issue-worktree.sh" not in names and "unlabel-issue.sh" not in names
    assert not any(b == "detach-command.sh" and a[0] == "start" for b, a in calls)


def test_3771_m_resumed_baseline_wait_exit_0_refetches_the_issue_body_runs_the_full_tier_with_it_and_measures_the_baseline(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    waits = []
    seen_body = []
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "gh" and args[:2] == ("api", "repos/{owner}/{repo}/issues/12"):
            return 0, "the issue body\n", ""
        if base == "detect-test-command.sh":
            if args[1] == "all":
                seen_body.append(open(args[3]).read())
            return 0, {"fast": "make unit\n", "all": "make test\n", "one test file": "make test TESTS=x\n"}[args[1]], ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args)
            if len(waits) == 1:
                return 3, "still running\n", ""
            now[0] += 9.0 if len(waits) == 2 else 20.0
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    first, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
    calls.clear()
    seen_body.clear()
    second, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))

    names = [b for b, _ in calls]
    assert first == 3 and second == 0
    assert calls[0][0] == "detach-command.sh" and calls[0][1][0] == "wait"
    assert names.index("gh") < names.index("detect-test-command.sh")
    assert ("--tier", "all") in [a[:2] for b, a in calls if b == "detect-test-command.sh"]
    assert seen_body == ["the issue body\n"]
    assert ("leaf-timeout.sh", ("9", "--full", "20")) == next(c for c in calls if c[0] == "leaf-timeout.sh")


def test_3771_n_called_again_after_the_full_tier_wait_exit_3_continues_from_that_wait_with_no_start_and_the_first_baseline_seconds(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    waits = []
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args)
            if len(waits) == 1:
                now[0] += 7.2
            elif len(waits) == 2:
                return 3, "still running\n", ""
            else:
                now[0] += 300.0
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    first, first_out, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
    calls.clear()
    now[0] += 5000.0
    second, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))

    assert first == 3
    assert first_out.splitlines()[-1] == "waiting on preflight-full-12"
    assert (calls[0][0], calls[0][1][:2]) == ("detach-command.sh", ("wait", "preflight-full-12"))
    assert not any(b == "detach-command.sh" and a[0] == "start" for b, a in calls)
    assert second == 0
    assert next(a for b, a in calls if b == "leaf-timeout.sh")[0] == "8"


def test_3771_o_baseline_full_tier_reuse_starts_no_full_tier_run_records_nothing_and_passes_that_figure_to_leaf_timeout(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "reuse 55\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    starts = [a for b, a in calls if b == "detach-command.sh" and a[0] == "start"]
    assert len(starts) == 1
    assert not [a for b, a in calls if b == "full-tier-time.sh"]
    assert calls[-1] == ("leaf-timeout.sh", ("8", "--full", "55", "--reused"))
    assert code == 0


def test_4835_a_reused_full_tier_time_of_0_seconds_is_still_handed_to_leaf_timeout_as_reused(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    calls = []
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "reuse 0\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, _, _ = run_cli(preflight, ["12", "my-slug"])

    assert (code, calls[-1]) == (0, ("leaf-timeout.sh", ("8", "--full", "0", "--reused")))
