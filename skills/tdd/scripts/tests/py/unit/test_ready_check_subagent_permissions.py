"""In-process cases for veri/ready_check.py: the subagent permissions row."""
import importlib
import json
import re
from pathlib import Path

import pytest
from ready_check_support import (
    TIERS,
    holding,
    outside_this_repository,  # noqa: F401
)


@pytest.fixture
def ready_check():
    return importlib.import_module("veri.ready_check")


def test_issue_4529_a_repo_whose_settings_neither_bypass_permissions_nor_allow_git_the_test_command_and_scripts_fails_a_subagent_permissions_row_naming_the_allow_rules(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    home.mkdir()
    code, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    rows = [line for line in out.splitlines() if line.startswith("fail  subagent permissions")]
    assert code == 1, out
    assert len(rows) == 1, out
    scripts = Path(__file__).resolve().parents[3]
    assert "Bash(git *)" in rows[0] and "Bash(make test)" in rows[0] and f"Bash({scripts}/*)" in rows[0], rows


def test_issue_4529_allow_rules_spread_over_the_user_and_project_and_local_settings_make_the_subagent_permissions_row_ok_with_no_rule_owed_for_an_unresolved_test_command(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**{"detect-test-command.sh --tier all": (3, "", "")}))
    home = tmp_path / "scratch-home"
    (home / ".claude").mkdir(parents=True)
    (tmp_path / ".claude").mkdir()
    scripts = Path(__file__).resolve().parents[3]
    (home / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash(git *)"]}}))
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash(ls)"]}}))
    (tmp_path / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"allow": [f"Bash({scripts}/*)"]}}))
    _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    lines = out.splitlines()
    assert "ok    subagent permissions" in lines, out
    assert not [line for line in lines if line.startswith("fail  subagent permissions")], out


def test_issue_4529_allow_rules_for_git_and_the_all_tests_command_and_scripts_split_over_the_user_and_project_settings_with_no_default_mode_make_the_subagent_permissions_row_ok(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    (home / ".claude").mkdir(parents=True)
    (tmp_path / ".claude").mkdir()
    scripts = Path(__file__).resolve().parents[3]
    (home / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash(git *)", "Bash(make test)"]}}))
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": [f"Bash({scripts}/*)"]}}))
    _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    lines = out.splitlines()
    assert "ok    subagent permissions" in lines, out
    assert not [line for line in lines if line.startswith("fail  subagent permissions")], out


def test_issue_4529_a_default_mode_of_bypass_permissions_set_only_in_the_local_settings_makes_the_subagent_permissions_row_ok_with_no_allow_rules(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    home.mkdir()
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"defaultMode": "bypassPermissions"}}))
    _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    lines = out.splitlines()
    assert "ok    subagent permissions" in lines, out
    assert not [line for line in lines if line.startswith("fail  subagent permissions")], out


@pytest.mark.parametrize("broken", ["{not json", "[1, 2]", '{"permissions": "allow everything"}', '{"permissions": ["Bash(git *)"]}'],
                         ids=["not-json", "not-an-object", "permissions-a-string", "permissions-a-list"])
def test_issue_4529_a_settings_file_that_is_not_json_or_not_an_object_or_whose_permissions_is_not_an_object_is_skipped_and_the_other_files_still_answer_the_subagent_permissions_row(broken, ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    (home / ".claude").mkdir(parents=True)
    (tmp_path / ".claude").mkdir()
    scripts = ready_check.paths.resolved_scripts_of(ready_check.__file__)
    (home / ".claude" / "settings.json").write_text(broken)
    (tmp_path / ".claude" / "settings.local.json").write_text(json.dumps({"permissions": {"allow": ["Bash(git *)", "Bash(make test)", f"Bash({scripts}/*)"]}}))
    _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    lines = out.splitlines()
    assert "ok    subagent permissions" in lines, out


def test_issue_4529_when_every_settings_file_is_unreadable_as_an_object_the_subagent_permissions_row_fails_naming_the_rules_and_nothing_crashes(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude" / "settings.json").write_text("{not json")
    _, out, _ = run_cli(ready_check, [str(tmp_path)], env={"VERI_BASH_MAJOR": "5", "HOME": str(home)})

    rows = [line for line in out.splitlines() if line.startswith("fail  subagent permissions")]
    assert len(rows) == 1 and "Bash(git *)" in rows[0], out


def test_4841_run_from_a_skill_snapshot_the_subagent_permissions_row_advises_the_installed_skills_scripts_rule_not_the_snapshots(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    home.mkdir()
    installed = tmp_path / "installed-skill"
    (installed / "scripts").mkdir(parents=True)
    code, out, _ = run_cli(ready_check, [str(tmp_path)],
                           env={"VERI_BASH_MAJOR": "5", "HOME": str(home), "VERI_SKILL_CLONE": str(installed)})

    rows = [line for line in out.splitlines() if line.startswith("fail  subagent permissions")]
    assert code == 1, out
    assert len(rows) == 1, out
    assert re.findall(r"Bash\([^)]*scripts[^)]*\)", rows[0]) == [f"Bash({installed}/scripts/*)"], rows


def test_4841_run_from_a_skill_snapshot_the_installed_skills_scripts_rule_alone_makes_the_subagent_permissions_row_ok(ready_check, run_cli, fake_processes, tmp_path):
    fake_processes.answers(holding(**TIERS))
    home = tmp_path / "scratch-home"
    (home / ".claude").mkdir(parents=True)
    installed = tmp_path / "installed-skill"
    (installed / "scripts").mkdir(parents=True)
    allow = ["Bash(git *)", "Bash(make test)", f"Bash({installed}/scripts/*)"]
    (home / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": allow}}))
    code, out, _ = run_cli(ready_check, [str(tmp_path)],
                           env={"VERI_BASH_MAJOR": "5", "HOME": str(home), "VERI_SKILL_CLONE": str(installed)})

    lines = out.splitlines()
    assert code == 0, out
    assert "ok    subagent permissions" in lines, out
    assert not [line for line in lines if line.startswith("fail  subagent permissions")], out
