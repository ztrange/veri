"""preflight_baseline's CI check."""
import importlib
import os

import pytest
from test_run_conductor_launch_env import fake_the_boundaries

from preflight_main_tree import main_tree_from_the_listing  # noqa: F401


@pytest.fixture
def preflight_baseline():
    return importlib.import_module("veri.preflight_baseline")


def preflight_world(monkeypatch, run_cli, tmp_path, files):
    """Preflight run with <files> as the worktree's workflows: (the gh run list calls, the detach starts)."""
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / "wt"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".github" / "workflows").mkdir(parents=True)
    for name, text in files.items():
        (wt / ".github" / "workflows" / name).write_text(text)
    calls = []

    def run_script(name, *args, **kwargs):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, "a" * 40 + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD^{tree}"):
            return 0, "b" * 40 + "\n", ""
        if base == "gh" and args[:2] == ("run", "list"):
            return 0, "[]", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "reuse 55\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    run_cli(preflight, ["12", "my-slug"])
    gh = [a for b, a in calls if b == "gh" and a[:2] == ("run", "list")]
    starts = [a for b, a in calls if b == "detach-command.sh" and a[0] == "start"]
    return gh, starts


def test_ci_green_lists_the_push_runs_of_the_workflow_triggered_on_push_not_one_named_ci_issue_5289(
        monkeypatch, run_cli, tmp_path):
    gh, _ = preflight_world(monkeypatch, run_cli, tmp_path, {
        "checks.yml": "name: Checks\non: [pull_request]\njobs: {}\n",
        "release.yml": "name: Release\non: [push]\njobs: {}\n"})

    assert [list(a[a.index("--workflow") + 1:][:3]) for a in gh] == [["Release", "--event", "push"]]


def test_ci_green_with_no_workflow_triggered_on_push_answers_false_and_lists_no_runs_issue_5289(
        monkeypatch, run_cli, tmp_path):
    gh, starts = preflight_world(monkeypatch, run_cli, tmp_path, {
        "checks.yml": "name: Checks\non: [pull_request]\njobs: {}\n"})

    assert (gh, [s[2:] for s in starts]) == ([], [("sh", "-c", "make unit")])


def listed_after_ci_green(monkeypatch, run_cli, tmp_path, files):
    gh, _ = preflight_world(monkeypatch, run_cli, tmp_path, files)
    return [a[a.index("--workflow") + 1] for a in gh]


def test_ci_green_with_two_workflows_triggered_on_push_lists_no_runs_so_the_baseline_runs_issue_5289(
        monkeypatch, run_cli, tmp_path):
    gh, starts = preflight_world(monkeypatch, run_cli, tmp_path, {
        "lint.yml": "name: Lint\non: [push]\njobs: {}\n", "test.yml": "name: Test\non: [push]\njobs: {}\n"})

    assert ([s[2:] for s in starts], gh) == ([("sh", "-c", "make unit")], [])


@pytest.mark.parametrize("declared, expected", [
    ('name: "My CI"\n', "My CI"), ("name: 'My CI'\n", "My CI"), ("", "release.yml")])
def test_ci_green_names_the_push_workflow_without_quotes_or_by_its_file_when_it_has_no_name_issue_5289(
        monkeypatch, run_cli, tmp_path, declared, expected):
    listed = listed_after_ci_green(monkeypatch, run_cli, tmp_path, {
        "release.yml": declared + "on: [push]\njobs: {}\n"})

    assert listed == [expected]


def test_ci_green_ignores_a_file_that_is_not_a_workflow_issue_5289(monkeypatch, run_cli, tmp_path):
    listed = listed_after_ci_green(monkeypatch, run_cli, tmp_path, {
        "a-notes.txt": "name: Notes\non: [push]\n", "release.yml": "name: Release\non: [push]\njobs: {}\n"})

    assert listed == ["Release"]


def test_ci_green_finds_a_push_workflow_whose_on_block_also_has_lines_without_push_issue_5289(
        monkeypatch, run_cli, tmp_path):
    listed = listed_after_ci_green(monkeypatch, run_cli, tmp_path, {
        "release.yml": "name: Release\non:\n  push:\n    branches: [main]\n  pull_request:\njobs: {}\n"})

    assert listed == ["Release"]


def test_push_workflow_name_is_none_for_a_lone_pull_request_workflow_with_a_trailing_push_comment_issue_5362(
        monkeypatch, run_cli, tmp_path):
    gh, starts = preflight_world(monkeypatch, run_cli, tmp_path, {
        "checks.yml": "name: Checks\non:\n  pull_request: # also push later\njobs:\n  a: {}\n"})
    baselines = [s[2:] for s in starts]

    assert (baselines, gh) == ([("sh", "-c", "make unit")], [])


def test_push_workflow_name_still_names_a_lone_workflow_whose_on_is_push_with_a_trailing_comment_issue_5362(
        tmp_path, preflight_baseline):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "checks.yml").write_text("name: Checks\non:\n  push: # main only\njobs:\n  a: {}\n")

    assert preflight_baseline.push_workflow_name(str(tmp_path)) == "Checks"


def test_push_workflow_name_ignores_a_trailing_comment_on_the_on_line_itself_issue_5362(tmp_path, preflight_baseline):
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text("name: CI\non: [push] # pull_request later\njobs:\n  a: {}\n")
    (workflows / "checks.yml").write_text("name: Checks\non: pull_request # push later\njobs:\n  a: {}\n")

    assert preflight_baseline.push_workflow_name(str(tmp_path)) == "CI"


def test_the_baseline_tiers_are_started_and_waited_on_with_only_a_leafs_variables_issue_6122(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    wait_codes = {"preflight-fast-12": [3, 0], "preflight-full-12": [3, 0]}
    detached = []

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh":
            given = os.environ if env is None else env
            unlisted = [v for v in ("GH_TOKEN", "NODE_OPTIONS", "UNLISTED_SETTING") if v in given]
            detached.append((args[0], args[1], unlisted, given.get("SUITE_SETTING"),
                             given.get("PATH", "").split(os.pathsep)[0], given.get("HOME")))
            return (wait_codes[args[1]].pop(0) if args[0] == "wait" else 0), "", ""
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    for name in ("GH_TOKEN", "NODE_OPTIONS", "UNLISTED_SETTING"):
        monkeypatch.setenv(name, "kept-from-leaves")
    monkeypatch.setenv("SUITE_SETTING", "on")
    monkeypatch.setenv("VERI_LEAF_ENV", "SUITE_SETTING")
    monkeypatch.setenv("PATH", "/leaf/bin" + os.pathsep + os.environ["PATH"])
    monkeypatch.setenv("HOME", "/leaf/home")

    for _ in range(3):
        run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)

    assert detached == [(mode, "preflight-%s-12" % tier, [], "on", "/leaf/bin", "/leaf/home") for mode, tier in (
        ("start", "fast"), ("wait", "fast"), ("wait", "fast"),
        ("start", "full"), ("wait", "full"), ("wait", "full"))]


def test_the_baseline_tiers_keep_the_launch_environments_safe_directory_entries_and_no_other_git_setting(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    detached = []

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh":
            given = os.environ if env is None else env
            detached.append((args[0], args[1], [
                (given["GIT_CONFIG_KEY_%d" % n], given["GIT_CONFIG_VALUE_%d" % n])
                for n in range(int(given.get("GIT_CONFIG_COUNT") or 0))]))
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    settings = [("safe.directory", "/the/clone"), ("credential.interactive", "false"), ("safe.directory", str(wt))]
    monkeypatch.setenv("GIT_CONFIG_COUNT", str(len(settings)))
    for n, (key, value) in enumerate(settings):
        monkeypatch.setenv("GIT_CONFIG_KEY_%d" % n, key)
        monkeypatch.setenv("GIT_CONFIG_VALUE_%d" % n, value)

    run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)

    trusted = [("safe.directory", "/the/clone"), ("safe.directory", str(wt))]
    assert detached == [(mode, "preflight-%s-12" % tier, trusted) for tier in ("fast", "full")
                        for mode in ("start", "wait")]


def test_node_options_named_in_veri_leaf_env_reaches_both_baseline_tiers_and_a_leaf_issue_6122(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    run_leaf = importlib.import_module("veri.run_leaf")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    started = {}

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "start":
            started[args[1]] = (os.environ if env is None else env).get("NODE_OPTIONS")
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    monkeypatch.setenv("NODE_OPTIONS", "--max-old-space-size=4096")
    monkeypatch.setenv("VERI_LEAF_ENV", "NODE_OPTIONS")
    _, leaf_env = run_leaf.launch_spec(dict(os.environ), run_leaf.LeafCommand("claude"),
                                       run_leaf.LeafHost("/tmp/gitcfg", "/bin/bash", "900"))

    run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)

    assert (started, leaf_env.get("NODE_OPTIONS")) == (
        {"preflight-fast-12": "--max-old-space-size=4096", "preflight-full-12": "--max-old-space-size=4096"},
        "--max-old-space-size=4096")


def test_a_red_baseline_says_that_leaves_are_not_given_node_options_and_names_veri_leaf_env_issue_6122(
        monkeypatch, run_cli, tmp_path):
    preflight = importlib.import_module("veri.preflight")
    support = importlib.import_module("veri.preflight_support")
    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setenv("NODE_OPTIONS", "--max-old-space-size=4096")
    monkeypatch.delenv("VERI_LEAF_ENV", raising=False)

    def refusal_with_red(tier):
        wt = tmp_path / tier / ".tdd" / "wt" / "12"
        (wt / ".tdd").mkdir(parents=True)

        def run_script(name, *args, cwd=None, env=None):
            base = os.path.basename(name)
            if base == "detach-command.sh" and args[0] == "wait":
                return int(args[1] == "preflight-%s-12" % tier), "", ""
            if base == "issue-worktree.sh":
                return 0, str(wt) + "\n", ""
            if base == "git" and args[0] == "rev-parse":
                return 0, "a" * 40 + "\n", ""
            if base == "detect-test-command.sh":
                return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
            if base == "baseline-full-tier.sh":
                return 0, "run\n", ""
            return 0, "", ""

        monkeypatch.setattr(support, "run_script", run_script)
        code, out, err = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)
        causes = [line for line in err.splitlines() if "NODE_OPTIONS" in line and "VERI_LEAF_ENV" in line]
        return code, out.splitlines()[-1], len(causes), "max-old-space-size" in out + err

    refused = (1, "stopped at 3 detach-command.sh wait", 1, False)
    assert [refusal_with_red("fast"), refusal_with_red("full")] == [refused, refused]


@pytest.mark.parametrize("node_options, leaf_names, wait_code, expected", [
    (None, None, 1, (1, "stopped at 3 detach-command.sh wait")),
    ("--max-old-space-size=4096", "NODE_OPTIONS", 1, (1, "stopped at 3 detach-command.sh wait")),
    ("--max-old-space-size=4096", None, 0, (0, None)),
    ("--max-old-space-size=4096", None, 2, (2, "stopped at 3 detach-command.sh wait"))],
    ids=["red-unset", "red-given-to-leaves", "green-withheld", "no-answer-withheld"])
def test_preflight_has_no_withheld_node_options_line_where_the_red_baseline_line_does_not_apply_issue_6122(
        monkeypatch, run_cli, tmp_path, node_options, leaf_names, wait_code, expected):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "wait":
            return wait_code, "", ""
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    for name, value in (("NODE_OPTIONS", node_options), ("VERI_LEAF_ENV", leaf_names)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)

    code, out, err = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)

    stop = next((line for line in out.splitlines() if line.startswith("stopped at ")), None)
    assert ((code, stop), [line for line in err.splitlines() if "NODE_OPTIONS" in line]) == (expected, [])


@pytest.mark.parametrize("waits", [[0], [3, 0]], ids=["one-call", "waits-run-out"])
def test_preflight_hands_what_both_baseline_tiers_created_to_uid_and_gid_1000_in_a_cloud_root_run_issue_6124(
        monkeypatch, run_cli, tmp_path, waits):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    wait_codes = {"preflight-fast-12": list(waits), "preflight-full-12": list(waits)}
    owners = {}

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "wait":
            code = wait_codes[args[1]].pop(0)
            if code == 0:
                made = wt / args[1] / "nested"
                made.mkdir(parents=True)
                (made / "file").touch()
            return code, "", ""
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    def record_owner(path, uid, gid, **kwargs):
        owners[os.path.abspath(path)] = (uid, gid)

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    monkeypatch.setattr(preflight.pinned_scripts, "leaf_user_blocked_at", lambda path, bits: None)
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")

    codes = [run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)[0] for _ in range(2 * len(waits) - 1)]

    created = [tier + suffix for tier in ("preflight-fast-12", "preflight-full-12")
               for suffix in ("", "/nested", "/nested/file")]
    assert (codes[-1], {name: owners.get(str(wt / name)) for name in created}) == (
        0, {name: (1000, 1000) for name in created})


@pytest.mark.parametrize("euid, remote", [(1000, "true"), (0, None)], ids=["not-root", "root-not-remote"])
def test_preflight_changes_no_ownership_outside_a_cloud_root_run_issue_6124(
        monkeypatch, run_cli, tmp_path, euid, remote):
    preflight = importlib.import_module("veri.preflight")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    passed, chowned = [], []

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "wait":
            (wt / args[1]).mkdir()
            passed.append(args[1])
            return 0, "", ""
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)
    monkeypatch.setattr(os, "geteuid", lambda: euid)
    monkeypatch.setattr(os, "chown", lambda path, *args, **kwargs: chowned.append(path))
    if remote is None:
        monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)

    code = run_cli(preflight, ["12", "my-slug"], cwd=tmp_path)[0]

    assert (code, passed, chowned) == (0, ["preflight-fast-12", "preflight-full-12"], [])


@pytest.mark.parametrize("uid, remote", [(1000, "true"), (1000, None), (0, None)],
                         ids=["non-root-cloud", "non-root", "root-outside-cloud"])
def test_the_baseline_tiers_keep_the_conductors_tmpdir_outside_a_cloud_root_run_issue_6128(
        monkeypatch, run_cli, tmp_path, fake_processes, uid, remote):
    conductor_launch = importlib.import_module("veri.conductor_launch")
    preflight = importlib.import_module("veri.preflight")
    fake_the_boundaries(conductor_launch, tmp_path, monkeypatch, fake_processes)
    if remote is None:
        monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_CODE_REMOTE", remote)
    monkeypatch.setattr(conductor_launch.os, "geteuid", lambda: uid)
    monkeypatch.setattr(conductor_launch.os, "chown", lambda path, *ids, **kwargs: None)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    wait_codes = {"preflight-fast-12": [3, 0], "preflight-full-12": [3, 0]}
    detached, handed = [], []

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh":
            detached.append((args[0], args[1], (os.environ if env is None else env).get("TMPDIR")))
            return (wait_codes[args[1]].pop(0) if args[0] == "wait" else 0), "", ""
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    def conduct(text, issue, env, claim=None, title=""):
        handed.append(env["TMPDIR"])
        for _ in range(3):
            run_cli(preflight, ["12", "my-slug"], env=env, cwd=tmp_path)
        return 0

    monkeypatch.setattr(conductor_launch, "conduct", conduct)

    conductor_launch.launch(str(tmp_path), "12", None)

    assert detached == [(mode, "preflight-%s-12" % tier, handed[0]) for mode, tier in (
        ("start", "fast"), ("wait", "fast"), ("wait", "fast"),
        ("start", "full"), ("wait", "full"), ("wait", "full"))]


def test_a_leaf_is_still_given_the_runs_tmpdir_owned_by_uid_1000_after_a_cloud_root_baseline_issue_6128(
        monkeypatch, run_cli, tmp_path, fake_processes):
    conductor_launch = importlib.import_module("veri.conductor_launch")
    preflight = importlib.import_module("veri.preflight")
    run_leaf = importlib.import_module("veri.run_leaf")
    fake_the_boundaries(conductor_launch, tmp_path, monkeypatch, fake_processes)
    owners, passed, seen = {}, [], []

    def record_owner(path, uid, gid, **kwargs):
        owners[os.path.abspath(path)] = (uid, gid)

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)
    monkeypatch.setattr(preflight.pinned_scripts, "leaf_user_blocked_at", lambda path, bits: None)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh" and args[0] == "wait":
            passed.append(args[1])
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    def conduct(text, issue, env, claim=None, title=""):
        code = run_cli(preflight, ["12", "my-slug"], env=env, cwd=tmp_path)[0]
        _, leaf_env = run_leaf.launch_spec(dict(env), run_leaf.LeafCommand("claude"),
                                           run_leaf.LeafHost("/tmp/gitcfg", "/bin/bash", "900"))
        given = leaf_env.get("TMPDIR", "")
        seen.append((code, given == env["TMPDIR"], os.path.basename(given).startswith("veri-run-12-"),
                     os.path.isdir(given), owners.get(os.path.abspath(given))))
        return 0

    monkeypatch.setattr(conductor_launch, "conduct", conduct)

    conductor_launch.launch(str(tmp_path), "12", None)

    assert (passed, seen) == (["preflight-fast-12", "preflight-full-12"], [(0, True, True, True, (1000, 1000))])


def test_a_cloud_root_baseline_runs_with_a_tmpdir_owned_by_the_user_that_runs_it_issue_6128(
        monkeypatch, run_cli, tmp_path, fake_processes):
    conductor_launch = importlib.import_module("veri.conductor_launch")
    preflight = importlib.import_module("veri.preflight")
    fake_the_boundaries(conductor_launch, tmp_path, monkeypatch, fake_processes)
    owners, detached, scratch = {}, [], []

    def record_owner(path, uid, gid, **kwargs):
        owners[os.path.realpath(path)] = uid

    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.setattr(os, "chown", record_owner)
    monkeypatch.setattr(preflight.pinned_scripts, "leaf_user_blocked_at", lambda path, bits: None)
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    wait_codes = {"preflight-fast-12": [3, 0], "preflight-full-12": [3, 0]}

    def run_script(name, *args, cwd=None, env=None):
        base = os.path.basename(name)
        if base == "detach-command.sh":
            tmpdir = (os.environ if env is None else env).get("TMPDIR", "")
            given = os.path.realpath(tmpdir)
            run_tmp = os.path.realpath(scratch[0])
            owned = bool(tmpdir) and os.path.isdir(given) and os.stat(given).st_uid == os.getuid()
            detached.append((args[0], args[1], given, owned,
                             os.path.commonpath([given, run_tmp]) == run_tmp))
            return (wait_codes[args[1]].pop(0) if args[0] == "wait" else 0), "", ""
        if base == "issue-worktree.sh":
            return 0, str(wt) + "\n", ""
        if base == "git" and args[0] == "rev-parse":
            return 0, "a" * 40 + "\n", ""
        if base == "detect-test-command.sh":
            return 0, ("make unit\n" if args[1] == "fast" else "make test\n"), ""
        if base == "baseline-full-tier.sh":
            return 0, "run\n", ""
        return 0, "", ""

    monkeypatch.setattr(preflight.git, "default_branch", lambda cwd=None, remote=True: "main")
    monkeypatch.setattr(importlib.import_module("veri.preflight_support"), "run_script", run_script)

    def conduct(text, issue, env, claim=None, title=""):
        scratch.append(env["TMPDIR"])
        for _ in range(3):
            run_cli(preflight, ["12", "my-slug"], env=env, cwd=tmp_path)
        return 0

    monkeypatch.setattr(conductor_launch, "conduct", conduct)

    conductor_launch.launch(str(tmp_path), "12", None)

    seen = [(mode, job, owned, inside, owners.get(given) == 1000) for mode, job, given, owned, inside in detached]
    assert seen == [(mode, "preflight-%s-12" % tier, True, False, False) for mode, tier in (
        ("start", "fast"), ("wait", "fast"), ("wait", "fast"),
        ("start", "full"), ("wait", "full"), ("wait", "full"))]
