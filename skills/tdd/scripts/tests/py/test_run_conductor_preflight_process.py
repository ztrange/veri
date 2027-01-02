"""Cases for run-conductor.sh's preflight: the clean tree, the free space and the issue body's requirement rows."""
import importlib
import os
import shutil
import subprocess
import sys

import pytest

from conftest import SCRIPTS
from run_conductor_process_support import (
    after_update_veri,
    answering_the_claims_start_time,
    fake_claude_exiting,
    fake_claude_launch,
    issue_body_fetch_answers_empty,  # noqa: F401
    past_the_guards,
    runs_update_veri,
    scratch_tmpdir,
    state_label_clearing_answers_removed,  # noqa: F401
)


@pytest.mark.tree_audit("copies the veri and lib directories into a scratch clone")
@pytest.mark.process("a real run_conductor.main over a real skill clone and a clean caller repository, with a stub claude reporting git status")
def test_a_first_run_with_only_the_launch_redirects_log_present_leaves_the_tree_clean_for_the_conductor_issue_2798(
        tmp_path):
    clone = tmp_path / "clone"
    for part in ("veri", "lib"):
        shutil.copytree(SCRIPTS / part, clone / "skills" / "tdd" / "scripts" / part,
                        ignore=shutil.ignore_patterns("__pycache__"))
    (clone / "skills" / "tdd" / "SKILL.md").write_text("procedure\n")
    git_env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@t")

    def commit_all(directory):
        for argv in (["init", "-q"], ["add", "-A"], ["commit", "-q", "--allow-empty", "-m", "seed"]):
            subprocess.run(["git", "-C", str(directory)] + argv, check=True, env=git_env)

    commit_all(clone)
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "README").write_text("hello\n")
    commit_all(repo)
    (repo / ".tdd").mkdir()
    (repo / ".tdd" / "conductor-2798.log").write_text("launch line output\n")
    stub = tmp_path / "stub-claude"
    stub.write_text('#!/bin/sh\ngit -C "%s" status --porcelain > "%s/dirt"\n' % (repo, tmp_path))
    stub.chmod(0o755)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "gh").write_text("#!/bin/sh\nexit 0\n")
    (bin_dir / "gh").chmod(0o755)
    veri = clone / "skills" / "tdd" / "scripts" / "veri"

    subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, %r); import run_conductor; sys.exit(run_conductor.main(['2798']))" % str(veri)],
        cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=20,
        env={"VERI_HOME": os.environ["VERI_HOME"],
             "PATH": "%s:%s:/usr/bin:/bin" % (bin_dir, os.path.dirname(sys.executable)), "HOME": str(home), "VERI_BASH_MAJOR": "5",
             "VERI_MIN_FREE_GB": "0", "VERI_TOOL_WAIT": "0", "PYTHONDONTWRITEBYTECODE": "1",
             "CLAUDE_BIN": str(stub), "TMPDIR": str(scratch)})

    assert (tmp_path / "dirt").read_text() == ""


@pytest.fixture
def reaches_issue_body_boundary():
    """Named by a case that exercises the pre-launch issue-body fetch itself: it gets the real gh boundary."""


def without_update_veri(launches):
    return [launch for launch in launches if not runs_update_veri(launch.get("argv", []))]


def test_cli_a_launch_whose_inherited_tmpdir_filesystem_has_less_than_the_default_20_gb_free_exits_2_naming_the_path_the_free_gb_and_veri_min_free_gb_and_launches_no_conductor_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb",
                        lambda path: 3 if os.path.realpath(path) == os.path.realpath(scratch) else 500,
                        raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, launches, "'%s' has 3 GB free, below VERI_MIN_FREE_GB=" % scratch in err) == (2, [], True)


def test_cli_a_launch_whose_target_repository_filesystem_has_less_than_veri_min_free_gb_free_while_the_inherited_tmpdir_has_plenty_exits_2_naming_the_repository_path_the_free_gb_and_veri_min_free_gb_and_launches_no_conductor_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.setattr(run_conductor, "free_gb",
                        lambda path: 7 if os.path.realpath(path) == os.path.realpath(cwd) else 500,
                        raising=False)

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, launches, str(cwd) in err and "7" in err and "VERI_MIN_FREE_GB" in err) == (2, [], True)


def test_cli_a_launch_whose_pinned_slash_tmp_filesystem_has_less_than_veri_min_free_gb_free_while_the_inherited_tmpdir_has_plenty_exits_2_naming_slash_tmp_and_launches_no_conductor_under_tdd_issue_2422(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb",
                        lambda path: 4 if os.path.realpath(path) == os.path.realpath("/tmp") else 500,
                        raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, launches, "'/tmp' has 4 GB free" in err and "VERI_MIN_FREE_GB" in err) == (2, [], True)


def test_cli_a_veri_min_free_gb_that_is_not_a_whole_number_at_least_0_exits_2_naming_veri_min_free_gb_and_launches_no_conductor_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb", lambda path: 500, raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    outcomes = {}
    for bad in ("", "abc", "-1", "1.5"):
        monkeypatch.setenv("VERI_MIN_FREE_GB", bad)
        try:
            code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)
        except ValueError:
            code, err = "crashed", ""
        outcomes[bad] = (code, "VERI_MIN_FREE_GB" in err)

    assert (outcomes, launches) == ({bad: (2, True) for bad in ("", "abc", "-1", "1.5")}, [])


def test_cli_veri_min_free_gb_takes_only_ascii_digits_so_a_signed_padded_or_non_ascii_digit_value_is_refused_and_leading_zeros_are_read_as_decimal(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb", lambda path: 500, raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    outcomes = {}
    for probe in ("+1", " 7", "7\n", "\u00b2", "\u0661", "007", "9" * 30):
        monkeypatch.setenv("VERI_MIN_FREE_GB", probe)
        code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)
        outcomes[probe] = (code, "must be a whole number >= 0" in err, "has 500 GB free, below VERI_MIN_FREE_GB=" in err)

    refused = (2, True, False)
    assert (outcomes, len(launches)) == ({"+1": refused, " 7": refused, "7\n": refused, "\u00b2": refused, "\u0661": refused,
                                    "007": (0, False, False), "9" * 30: (2, False, True)}, 1)


def test_cli_a_launch_whose_inherited_tmpdir_filesystem_has_3_gb_free_launches_the_conductor_when_veri_min_free_gb_is_0_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_MIN_FREE_GB", "0")
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb",
                        lambda path: 3 if os.path.realpath(path) == os.path.realpath(scratch) else 500,
                        raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, len(launches)) == (0, 1)


def test_cli_a_launch_whose_filesystems_have_19_gb_free_exits_2_and_launches_no_conductor_when_veri_min_free_gb_is_unset_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb", lambda path: 19, raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, err = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, launches, "VERI_MIN_FREE_GB=20" in err) == (2, [], True)


def test_cli_a_launch_whose_filesystems_have_20_gb_free_launches_the_conductor_when_veri_min_free_gb_is_unset_under_tdd_issue_2183(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb", lambda path: 20, raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, len(launches)) == (0, 1)


def test_cli_a_launch_whose_inherited_tmpdir_slash_tmp_and_working_directory_each_report_at_least_veri_min_free_gb_free_launches_the_conductor_under_tdd_issue_2422(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.delenv("VERI_MIN_FREE_GB", raising=False)
    scratch = scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    free = {os.path.realpath(scratch): 20, os.path.realpath("/tmp"): 21, os.path.realpath(cwd): 22}
    monkeypatch.setattr(run_conductor, "free_gb", lambda path: free.get(os.path.realpath(path), 0), raising=False)

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, len(launches)) == (0, 1)


def test_cli_a_launch_whose_slash_tmp_reports_0_gb_free_launches_the_conductor_when_veri_min_free_gb_is_0_under_tdd_issue_2422(
        tmp_path, monkeypatch, run_cli):
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    monkeypatch.setenv("VERI_MIN_FREE_GB", "0")
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 0, 0)
    monkeypatch.setattr(run_conductor, "free_gb",
                        lambda path: 0 if os.path.realpath(path) == os.path.realpath("/tmp") else 500,
                        raising=False)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    code, _, _ = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, len(launches)) == (0, 1)


def test_main_with_the_issue_body_fetch_unanswered_writes_one_skip_line_on_stderr_and_still_launches_the_conductor_issue_2373(
        tmp_path, monkeypatch, capfdbinary, reaches_issue_body_boundary):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_conductor_2373", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)

    def refused(number, field):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_view", refused)
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    stderr = capfdbinary.readouterr().err.decode(errors="replace")
    skips = [line for line in stderr.splitlines() if "issue body unavailable" in line]
    assert skips == ["run-conductor.sh: issue body unavailable, Requirements row IDs unchecked"]
    assert code == 0
    assert len(after_update_veri(launches)) == 1


def test_main_with_a_requirements_row_id_of_bare_next_refuses_in_preflight_naming_it_and_launches_no_conductor_issue_2373(
        tmp_path, monkeypatch, capfdbinary, reaches_issue_body_boundary):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_conductor_2373_bare_next", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    body = ("## Requirements\n\n### skills/tdd/SKILL.md\n\n| ID | Requirement | Why |\n| --- | --- | --- |\n"
            "| SK1 | a well-formed row | because |\n| <next> | a bare row | because |\n")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: body if field == "body" else "An issue title\n" if field == "title" else "")
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    stderr = capfdbinary.readouterr().err.decode(errors="replace")
    assert (code, len(without_update_veri(launches)), "<next>" in stderr) == (2, 0, True)


def test_main_with_well_formed_requirements_rows_beside_other_tables_launches_the_conductor_once_issue_2373(
        tmp_path, monkeypatch, capfdbinary, reaches_issue_body_boundary):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_conductor_2373_well_formed", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    body = ("## Observed\n\n| Step | Cost |\n| --- | --- |\n| one | cheap |\n\n"
            "## Requirements\n\n| ID | Requirement | Why |\n| --- | --- | --- |\n| <next> | above any heading | because |\n\n"
            "### skills/tdd/SKILL.md\n\n| ID | Requirement | Why |\n| --- | --- | --- |\n"
            "| SK1 | a numbered row | because |\n| SK<next> | a next row | because |\n")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: body if field == "body" else "An issue title\n" if field == "title" else "")
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    capfdbinary.readouterr()
    assert (code, len(after_update_veri(launches))) == (0, 1)


def test_main_with_an_empty_issue_body_from_gh_writes_only_the_skip_line_on_stderr_and_still_launches_the_conductor_issue_2373(
        tmp_path, monkeypatch, capfdbinary, reaches_issue_body_boundary):
    import types

    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_conductor_2373_empty", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: types.SimpleNamespace(returncode=0, stdout="", stderr=""))
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    stderr = capfdbinary.readouterr().err.decode(errors="replace")
    issue_body_lines = [line for line in stderr.splitlines() if "issue body" in line or "JSONDecodeError" in line]
    assert issue_body_lines == ["run-conductor.sh: issue body unavailable, Requirements row IDs unchecked"]
    assert (code, len(after_update_veri(launches))) == (0, 1)


def test_main_with_a_non_json_issue_body_from_gh_writes_only_the_skip_line_on_stderr_and_still_launches_the_conductor_issue_2373(
        tmp_path, monkeypatch, capfdbinary, reaches_issue_body_boundary):
    import types

    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_conductor_2373_non_json", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setattr(github, "gh_api", lambda path, stderr=None: types.SimpleNamespace(returncode=0, stdout="<html>502 Bad Gateway</html>\n", stderr=""))
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    stderr = capfdbinary.readouterr().err.decode(errors="replace")
    issue_body_lines = [line for line in stderr.splitlines() if "issue body" in line or "JSONDecodeError" in line]
    assert issue_body_lines == ["run-conductor.sh: issue body unavailable, Requirements row IDs unchecked"]
    assert (code, len(after_update_veri(launches))) == (0, 1)


def test_cli_with_the_issue_body_fetch_unanswered_exits_with_the_conductors_own_code_not_2_issue_2373(
        tmp_path, monkeypatch, run_cli, reaches_issue_body_boundary):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    scratch_tmpdir(tmp_path, monkeypatch)
    run_conductor = importlib.import_module("veri.run_conductor")
    launches = fake_claude_exiting(monkeypatch, 17, 0)
    cwd = tmp_path / "cwd"
    cwd.mkdir()

    def refused(number, field):
        raise github.NoAnswer("")

    monkeypatch.setattr(github, "gh_issue_view", refused)

    code, _, stderr = run_cli(run_conductor, ["4242"], cwd=cwd)

    assert (code, len(launches)) == (17, 1), stderr


def test_main_with_multi_digit_and_prefix_next_requirements_row_ids_passes_the_row_id_check_and_launches_the_conductor_issue_2373(
        tmp_path, monkeypatch, capfdbinary, reaches_issue_body_boundary):
    import github
    past_the_guards(monkeypatch)
    monkeypatch.delenv("VERI_NEW_SKILL", raising=False)
    skill = tmp_path / "skill"
    (skill / "scripts" / "veri").mkdir(parents=True)
    (skill / "scripts" / "veri" / "run_conductor.py").symlink_to(SCRIPTS / "veri" / "run_conductor.py")
    (skill / "SKILL.md").write_text("# the procedure, read from SKILL.md\n")
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_conductor_2373_ids", str(skill / "scripts" / "veri" / "run_conductor.py"))
    run_conductor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_conductor)
    cwd = tmp_path / "cwd"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    body = ("## Requirements\n\n### scripts/veri/run_conductor.py\n\n| ID | Requirement | Why |\n| --- | --- | --- |\n"
            "| RC12 | a multi-digit row | because |\n| RC<next> | a next row | because |\n")
    monkeypatch.setattr(github, "gh_issue_view", lambda number, field: body if field == "body" else "An issue title\n" if field == "title" else "")
    launches = fake_claude_launch(monkeypatch)
    answering_the_claims_start_time(monkeypatch)

    code = run_conductor.main(["4242"])

    stderr = capfdbinary.readouterr().err.decode(errors="replace")
    assert (code, len(after_update_veri(launches)), "neither" in stderr) == (0, 1, False)
