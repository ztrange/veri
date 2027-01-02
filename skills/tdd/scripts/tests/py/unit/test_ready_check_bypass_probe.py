"""In-process cases for veri/ready_check.py: the bypass permissions row and its probe."""
import importlib
import json
import os
import re

import pytest
from ready_check_support import (
    ACTIONS_RUNS,
    PROBE,
    holding,
    outside_this_repository,  # noqa: F401
    probe_answer,
    tree_state,
)


@pytest.fixture
def ready_check():
    return importlib.import_module("veri.ready_check")


def bypass_row(ready_check, run_cli, fake_processes, tmp_path, **overrides):
    """ready-check.sh run over <tmp_path> under holding(**overrides): (the fake, the `bypassPermissions` row line)."""
    fake = fake_processes.answers(holding(**overrides))
    home = tmp_path / "scratch-home"
    home.mkdir(exist_ok=True)
    (tmp_path / ".claude").mkdir(exist_ok=True)
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    return fake, next(line for line in out.splitlines() if "bypassPermissions" in line)


def test_issue_4091_the_bypass_permissions_row_is_ok_when_a_haiku_probe_in_a_scratch_directory_under_tdd_leaves_both_nonce_files_and_no_denial(ready_check, run_cli, fake_processes, tmp_path):
    seen = []
    fake, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(seen=seen)})

    assert line == "ok    bypassPermissions"
    assert {argv[0] for argv in fake.argvs if argv[0] == "claude"} == {"claude"}, fake.calls
    (probe,) = seen
    assert os.path.dirname(os.path.realpath(probe["cwd"])) == os.path.realpath(tmp_path / ".tdd"), probe


def test_issue_4532_the_probes_one_claude_prompt_asks_for_a_multi_line_bash_command_with_ansi_c_quoting_and_a_pattern_substitution_writing_the_nonce_to_shape_probe(ready_check, run_cli, fake_processes, tmp_path):
    prompts = []
    inner = probe_answer()

    def answer(line, cwd=None, env=None, **kwargs):
        prompts.append(line)
        return inner(line, cwd=cwd, env=env, **kwargs)

    fake, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: answer})

    assert line == "ok    bypassPermissions"
    assert [argv[0] for argv in fake.argvs if argv[0] == "claude"] == ["claude"], fake.calls
    (prompt,) = prompts
    nonce = re.search(r"nonce ([0-9a-f]+)", prompt).group(1)
    assert "shape-probe.txt" in prompt and nonce in prompt, prompt
    command = re.search(r"as written over two lines:\n(.*?)\nDo nothing else", prompt, re.S).group(1)
    assert len(command.split("\n")) > 1, command
    assert re.search(r"\$'[^']*'", command), command
    assert re.search(r"\$\{\w+/#/", command), command
    assert command.startswith(f"T=$'{nonce}'\n"), command
    assert command.endswith("> shape-probe.txt"), command


@pytest.mark.parametrize("files", [dict(bash=False), dict(write=False), dict(write="something else"), dict(bash=False, write=False)])
def test_issue_4091_an_exit_0_with_is_error_false_but_a_nonce_file_missing_or_wrong_fails_the_bypass_permissions_row(ready_check, run_cli, fake_processes, tmp_path, files):
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(**files)})

    assert line.startswith("fail  bypassPermissions: "), line


def test_issue_4091_a_listed_permission_denial_fails_the_bypass_permissions_row_though_both_nonce_files_hold_the_nonce(ready_check, run_cli, fake_processes, tmp_path):
    denied = '{"type": "result", "is_error": false, "permission_denials": [{"tool_name": "Bash", "tool_use_id": "t1", "tool_input": {}}]}'
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(result=denied)})

    assert line.startswith("fail  bypassPermissions: "), line


def test_issue_4532_the_bypass_permissions_row_fails_when_shape_probe_holds_something_other_than_the_nonce_though_the_other_nonce_files_hold_it_and_no_denial_is_listed(ready_check, run_cli, fake_processes, tmp_path):
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(shape="something else")})

    assert line.startswith("fail  bypassPermissions: "), line


def test_issue_4532_the_bypass_permissions_row_is_ok_when_all_three_files_hold_the_nonce_with_shape_probe_having_further_lines_and_no_denial_is_listed(ready_check, run_cli, fake_processes, tmp_path):
    inner = probe_answer()

    def answer(line, cwd=None, env=None, **kwargs):
        done = inner(line, cwd=cwd, env=env, **kwargs)
        with open(os.path.join(cwd, "shape-probe.txt"), "a") as probe:
            probe.write("\nfurther line after the nonce\n")
        return done

    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: answer})

    assert line == "ok    bypassPermissions"


PLACES = ("/Library/Application Support/ClaudeCode/managed-settings.json", "/etc/claude-code/managed-settings.json",
          "permissions.deny")


def test_issue_4091_a_failing_bypass_permissions_row_quotes_the_denied_tools_and_names_where_to_look(ready_check, run_cli, fake_processes, tmp_path):
    denied = ('{"type": "result", "is_error": false, "permission_denials": [{"tool_name": "Bash", "tool_use_id": "t1"}, '
              '{"tool_name": "Write", "tool_use_id": "t2"}]}')
    _, verdict = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(bash=False, write=False, result=denied)})

    assert verdict.startswith("fail  bypassPermissions: ")
    assert "`Bash`" in verdict and "`Write`" in verdict, verdict
    assert all(place in verdict for place in PLACES) and "user" in verdict and "project" in verdict, verdict


def test_issue_4532_a_row_failing_on_shape_probe_names_it_says_claude_code_could_not_statically_analyze_the_command_and_names_every_place_to_look(ready_check, run_cli, fake_processes, tmp_path):
    _, verdict = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(shape=False)})

    assert verdict.startswith("fail  bypassPermissions: "), verdict
    assert "shape-probe.txt" in verdict, verdict
    assert "refused or asked" in verdict and "statically analyze" in verdict, verdict
    for place in PLACES + ("permissions.ask", "permissions.blockReadsOutsideWorkingDirectories"):
        assert place in verdict, (place, verdict)
    assert "user" in verdict and "project" in verdict, verdict


def test_issue_4532_a_row_failing_with_shape_probe_holding_the_nonce_does_not_name_permissions_ask_or_block_reads_and_still_names_the_managed_settings_files_and_permissions_deny(ready_check, run_cli, fake_processes, tmp_path):
    _, verdict = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(write=False)})

    assert verdict.startswith("fail  bypassPermissions: "), verdict
    assert "permissions.ask" not in verdict and "permissions.blockReadsOutsideWorkingDirectories" not in verdict, verdict
    assert all(place in verdict for place in PLACES), verdict


def test_issue_4091_the_probes_claude_starts_without_a_session_variable_strip_session_env_strips(ready_check, run_cli, fake_processes, tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sess-123")
    monkeypatch.setenv("CLAUDECODE", "1")
    monkeypatch.setenv("SOME_HANDLE", "/tmp/sess-123/socket")
    monkeypatch.setenv("VERI_LEAF_ENV", "CLAUDECODE CLAUDE_CODE_ENTRYPOINT")
    monkeypatch.setenv("CLAUDE_CODE_ENTRYPOINT", "cli")
    monkeypatch.setenv("VERI_KEPT_VARIABLE", "kept")
    monkeypatch.setenv("KEPT_VARIABLE", "dropped")
    seen = []
    fake, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(seen=seen)})

    assert line == "ok    bypassPermissions"
    (probe,) = seen
    env = probe["env"]
    assert env is not None and env.get("VERI_KEPT_VARIABLE") == "kept", env
    assert not {"CLAUDE_CODE_SESSION_ID", "CLAUDECODE", "SOME_HANDLE", "KEPT_VARIABLE", "CLAUDE_CODE_ENTRYPOINT"} & set(env), sorted(env)
    assert {argv[0] for argv in fake.argvs if argv[0] == "claude"} == {"claude"}, fake.calls


def test_issue_4091_a_probe_that_never_answers_fails_the_bypass_permissions_row_saying_no_answer_was_obtained(ready_check, run_cli, fake_processes, tmp_path):
    from process_fakes import HANGS
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: HANGS})

    assert line.startswith("fail  bypassPermissions: no answer was obtained"), line
    assert not [name for name in os.listdir(tmp_path / ".tdd") if name.startswith("bypass-probe-")] if (tmp_path / ".tdd").exists() else True


@pytest.mark.parametrize("answer, exit_code", [(probe_answer(), 1), (probe_answer(bash=False), 1), (OSError(13, "no claude"), 2)])
def test_issue_4091_the_probes_scratch_directory_is_gone_on_exit_1_or_2_and_nothing_else_is_written(ready_check, run_cli, fake_processes, tmp_path, answer, exit_code):
    repo = tmp_path / "repo"
    (repo / "kept").mkdir(parents=True)
    (repo / "kept" / "file").write_text("as it was\n")
    before = tree_state(tmp_path)
    fake_processes.answers(holding(**{PROBE: answer, "detect-test-command.sh --tier": (3, "", "")}))

    code, _, _ = run_cli(ready_check, [str(repo)], env={"VERI_BASH_MAJOR": "5"})

    assert code == exit_code
    assert sorted(os.listdir(repo)) == ["kept"], os.listdir(repo)
    assert tree_state(tmp_path) == before


PERMISSION_ROWS = ("token scopes", "label priority", "label bug", "actions read", "run-state ignore", "push dry-run",
                   "bypassPermissions")


def test_issue_4093_ready_check_no_permissions_prints_no_permission_row_makes_none_of_their_probes_and_keeps_rd7s_rows(ready_check, run_cli, fake_processes, tmp_path):
    fake = fake_processes.answers(holding())
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    code, out, err = run_cli(ready_check, ["--no-suites", "--no-permissions", str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})
    lines = out.splitlines()

    assert (code, lines[-1]) == (0, "ready"), (out, err)
    assert not [line for line in lines if any(line.endswith("  " + row) or ("  " + row + ":") in line for row in PERMISSION_ROWS)], lines
    assert {"ok    gh auth", "ok    push access", "ok    label ready-for-agent"} <= set(lines), lines
    probes = ("gh api -i user", "gh api repos/{owner}/{repo}/labels/priority", "gh api repos/{owner}/{repo}/labels/bug", ACTIONS_RUNS, "git rev-parse --git-common-dir",
              "git push", "git remote get-url --push origin", "claude")
    assert not [c for c in fake.calls if c.startswith(probes)], fake.calls
    assert not (tmp_path / ".tdd").exists()


def test_issue_4532_a_permissions_checked_record_written_at_version_1_is_stale_while_one_at_the_current_version_holds(monkeypatch, tmp_path):
    readiness = importlib.import_module("veri.preflight_readiness")
    monkeypatch.setattr(readiness.preflight_support, "run_script", lambda *args, **kw: (0, "git@github.com:o/r.git\n", ""))
    facts = readiness.permission_facts('{"login": "octo"}')
    on = readiness.datetime.date(2026, 1, 2)
    record = str(tmp_path / "permissions-checked")

    readiness.write_record(record, {**facts, "version": "1"}, on)
    assert readiness.recorded_date(record, facts, on) is None

    readiness.write_record(record, {**facts, "version": "2"}, on)
    assert readiness.recorded_date(record, facts, on) == "2026-01-02"


def test_issue_5582_the_bypass_permissions_probe_hands_claude_the_oauth_token_a_leaf_gets_from_veri_oauth_token(ready_check, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "tok-5582")
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    seen = []
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(seen=seen)})

    assert line == "ok    bypassPermissions"

    (probe,) = seen
    assert probe["env"].get("CLAUDE_CODE_OAUTH_TOKEN") == "tok-5582", probe["env"].get("CLAUDE_CODE_OAUTH_TOKEN")


def test_issue_5582_the_bypass_permissions_probe_keeps_an_already_set_claude_code_oauth_token_over_veri_oauth_token(ready_check, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setenv("VERI_OAUTH_TOKEN", "tok-veri-5582")
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "tok-own-5582")
    seen = []
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(seen=seen)})

    assert line == "ok    bypassPermissions"

    (probe,) = seen
    assert probe["env"].get("CLAUDE_CODE_OAUTH_TOKEN") == "tok-own-5582", probe["env"].get("CLAUDE_CODE_OAUTH_TOKEN")


def test_issue_5582_the_bypass_permissions_probe_hands_claude_no_variable_a_leaf_allow_list_does_not_pass(ready_check, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.delenv("VERI_LEAF_ENV", raising=False)
    monkeypatch.setenv("GH_TOKEN", "gh-5582")
    monkeypatch.setenv("SECRET_5582", "hush")
    seen = []
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(seen=seen)})

    assert line == "ok    bypassPermissions"

    (probe,) = seen
    assert {"GH_TOKEN", "SECRET_5582"} & set(probe["env"]) == set(), sorted({"GH_TOKEN", "SECRET_5582"} & set(probe["env"]))


def test_issue_5582_the_bypass_permissions_probe_hands_claude_a_variable_veri_leaf_env_names(ready_check, run_cli, fake_processes, monkeypatch, tmp_path):
    monkeypatch.setenv("VERI_LEAF_ENV", "GH_TOKEN")
    monkeypatch.setenv("GH_TOKEN", "gh-5582")
    seen = []
    _, line = bypass_row(ready_check, run_cli, fake_processes, tmp_path, **{PROBE: probe_answer(seen=seen)})

    assert line == "ok    bypassPermissions"

    (probe,) = seen
    assert probe["env"].get("GH_TOKEN") == "gh-5582", probe["env"].get("GH_TOKEN")
