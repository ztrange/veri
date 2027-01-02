"""In-process cases for veri/preflight.py: the preflight file it writes and the lines it prints last."""
import importlib
import os

from preflight_cases_support import default_branch_is_main  # noqa: F401

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


def test_3771_s_exit_0_writes_the_preflight_file_in_the_worktree_and_prints_the_same_lines_last(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    models = {"develop-red": "m-red", "revise-green": "m-rev", "verify-green": "m-ver"}

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n", "one test file": "make test TESTS=x\n"}[args[1]], ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "leaf-model.sh":
            return 0, models[args[0]] + "\n", ""
        if base == "leaf-timeout.sh":
            return 0, "1800\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"])

    expected = [
        "worktree=%s" % wt,
        "fast_cmd=make unit",
        "full_cmd=make test",
        "alone_cmd=make test TESTS=x",
        "baseline=8",
        "full=8",
        "full_tier_mode=run",
        "default_branch=main",
        "model_develop_red=m-red",
        "model_revise_green=m-rev",
        "model_verify_green=m-ver",
        "timeout=1800",
        "run=fresh",
    ]
    assert code == 0
    assert (wt / ".tdd" / "issue-12-preflight").read_text().splitlines() == expected
    assert out.splitlines()[-len(expected):] == expected


def test_3771_t_resumed_run_whose_baseline_full_tier_says_reuse_writes_the_real_commands_and_the_reuse_mode_and_figure(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    waits = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n", "one test file": "make test TESTS=x\n"}[args[1]], ""
        if base == "baseline-full-tier.sh":
            return 0, "reuse 55\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args)
            if len(waits) == 1:
                return 3, "still running\n", ""
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "leaf-model.sh":
            return 0, "m-" + args[0] + "\n", ""
        if base == "leaf-timeout.sh":
            return 0, "1800\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    first, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
    code, out, err = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))

    written = dict(line.split("=", 1) for line in (wt / ".tdd" / "issue-12-preflight").read_text().splitlines())
    assert first == 3
    assert code == 0
    assert written["fast_cmd"] == "make unit"
    assert written["full_cmd"] == "make test"
    assert written["alone_cmd"] == "make test TESTS=x"
    assert written["full_tier_mode"] == "reuse"
    assert written["full"] == "55"
    assert "full_tier_mode=reuse" in out.splitlines() and "full=55" in out.splitlines()


def test_3771_u_run_resumed_after_a_full_tier_wait_exit_3_writes_and_prints_the_original_fast_and_alone_commands(monkeypatch, run_cli, tmp_path):
    import types
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    now = [1000.0]
    monkeypatch.setattr(importlib.import_module("veri.preflight_baseline"), "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    waits = []
    commands = {"fast": "make unit\n", "all": "make test\n", "one test file": "make test TESTS=x\n"}

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, commands[args[1]], ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            waits.append(args)
            if len(waits) == 2:
                return 3, "still running\n", ""
            now[0] += 7.2
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "leaf-model.sh":
            return 0, "m-" + args[0] + "\n", ""
        if base == "leaf-timeout.sh":
            return 0, "1800\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    first, _, _ = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))
    commands.update({"fast": "make unit-redetected\n", "one test file": "make test TESTS=redetected\n"})
    code, out, err = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))

    written = dict(line.split("=", 1) for line in (wt / ".tdd" / "issue-12-preflight").read_text().splitlines())
    assert first == 3
    assert code == 0
    assert written["fast_cmd"] == "make unit"
    assert written["alone_cmd"] == "make test TESTS=x"
    assert "fast_cmd=make unit" in out.splitlines() and "alone_cmd=make test TESTS=x" in out.splitlines()


def test_3771_v_never_prints_a_detached_run_output_file_and_a_test_run_appears_as_what_wait_printed(monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    for name in ("preflight-fast-12", "preflight-full-12"):
        for ext in (".out", ".log", ".txt", ""):
            (wt / ".tdd" / (name + ext)).write_text("SENTINEL-OUTPUT-FILE-CONTENTS\n")

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "detect-test-command.sh":
            return 0, {"fast": "make unit\n", "all": "make test\n", "one test file": "make test TESTS=x\n"}[args[1]], ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        if base == "detach-command.sh" and args[0] == "wait":
            return 0, "WAIT-PRINTED-<%s>\n" % args[1], ""
        if base == "gh" and args[-1] == ".default_branch":
            return 0, "main\n", ""
        if base == "leaf-model.sh":
            return 0, "m-" + args[0] + "\n", ""
        if base == "leaf-timeout.sh":
            return 0, "1800\n", ""
        return 0, "", ""

    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    code, out, err = run_cli(preflight, ["12", "my-slug"], cwd=str(tmp_path))

    assert code == 0
    assert "SENTINEL-OUTPUT-FILE-CONTENTS" not in out
    assert "WAIT-PRINTED-<preflight-fast-12>" in out.splitlines()
    assert "WAIT-PRINTED-<preflight-full-12>" in out.splitlines()
