"""In-process cases for veri/affected_suites.py, the module affected-suites.sh is a shim over."""
import importlib
import subprocess

import pytest
from affected_suites_support import SCRIPTS_REL, SUITES, _install, _touch, affected_by, cli_git, fake_git, plant

from conftest import SCRIPTS

USAGE = "usage: affected-suites.sh <base>..<head>\n"


@pytest.fixture
def affected():
    return importlib.import_module("veri.affected_suites")


def test_main_returns_2_with_the_usage_line_for_no_argument_and_names_an_unresolvable_base(
        fake_processes, capsys, affected):
    _install(fake_processes, lambda args, **kwargs: subprocess.CompletedProcess(args, 1, "", ""))
    missing = (affected.main([]),) + tuple(capsys.readouterr())
    unresolvable = (affected.main(["no-range"]),) + tuple(capsys.readouterr())
    assert (missing, unresolvable) == (
        (2, "", USAGE),
        (2, "", "affected-suites: cannot resolve revision 'no-range'\n" + USAGE),
    )


def test_main_treats_an_empty_argument_as_missing(capsys, affected):
    assert (affected.main([""]),) + tuple(capsys.readouterr()) == (2, "", USAGE)


@pytest.mark.parametrize("diff_code, returned", [(1, 1), (128, 2)])
def test_main_returns_a_failed_git_diff_status_mapped_into_0_to_3(
        tmp_path, monkeypatch, capsys, affected, diff_code, returned, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/foo.sh"], diff_code))
    monkeypatch.chdir(tmp_path)
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (returned, "", "")


def spelled_suites_missing(source, tests):
    import re
    source = re.sub(r'PY_TESTS \+ "/', '"py/', source)
    spelled = sorted(set(re.findall(r'["/]((?:unit/|py/)?[\w-]+\.test\.sh|(?:py/(?:unit/)?)?test_\w+\.py)"', source)))
    return spelled, [p for p in spelled if not (tests / p).is_file()]


@pytest.mark.tree_audit("the real test files a veri module and a prompt select")
def test_every_suite_path_affected_suites_names_exists(fake_processes, run_cli, affected, tmp_path, tests_py_index):
    py = "skills/tdd/scripts/tests/py/"
    real = [e.path.relative_to(SCRIPTS.parents[2]).as_posix() for e in tests_py_index if e.path.name.startswith("test_")]
    veri, prompt = SCRIPTS_REL + "veri/affected_suites.py", SCRIPTS_REL + "prompts/developer.md"
    test = py + "unit/test_affected_suites.py"
    code, out, _ = affected_by(fake_processes, run_cli, affected, tmp_path, [veri, prompt, test],
                               {veri: "", prompt: "", **{p: "" for p in real}})
    assert (code, set(out.splitlines()) >= {
        py + "test_ruff_tree_audit_process.py", py + "unit/test_index_names_match_use.py",
        py + "unit/test_local_stub_scripts.py",
        py + "test_build_develop_prompt_process.py", py + "test_build_verify_prompt_process.py",
        py + "unit/test_build_develop_prompt.py", py + "unit/test_build_verify_prompt.py"}) == (0, True)


@pytest.mark.parametrize("rename", [
    ('"py/unit/test_build_develop_prompt.py"', '"py/unit/test_build_gone_prompt.py"'),
])
def test_the_suite_path_check_names_a_renderer_or_tests_path_planted_into_a_copy_of_affected_suites_that_is_not_a_file(rename):
    """Its subject is source text: a copy of veri/affected_suites.py's source with one suite path renamed to a file that does not exist."""
    source = (SCRIPTS / "veri" / "affected_suites.py").read_text(encoding="utf-8")
    assert spelled_suites_missing(source, SCRIPTS / "tests")[1] == []
    assert source.count(rename[0]) == 1
    _, missing = spelled_suites_missing(source.replace(rename[0], rename[1]), SCRIPTS / "tests")
    assert missing == [rename[1].strip('"/').removeprefix("tests/")]


def selected_for(fake_processes, run_cli, affected, tmp_path, changed, files):
    code, out, _ = affected_by(fake_processes, run_cli, affected, tmp_path, [changed], {changed: "", **files})
    assert code == 0
    return sorted(set(out.splitlines()))


def test_malformed_range_exits_2_with_the_usage_line(fake_processes, run_cli, affected, tmp_path):
    results = []
    for range_ in ("abc..no-such-rev", "no-such-rev..abc"):
        _install(fake_processes, cli_git([], unresolvable="no-such-rev"))
        results.append(run_cli(affected, [range_], cwd=tmp_path))
    refusal = (2, "", "affected-suites: cannot resolve revision 'no-such-rev'\n" + USAGE)
    assert results == [refusal, refusal]


def test_empty_diff_exits_3_and_prints_nothing(fake_processes, run_cli, affected, tmp_path):
    assert affected_by(fake_processes, run_cli, affected, tmp_path, [], {}) == (3, "", "")


def test_a_placed_file_plus_a_file_no_rule_places_prints_only_the_placed_files_suites_and_names_the_other_4333(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "foo.sh", "docs/notes.md"],
        {SCRIPTS_REL + "foo.sh": "foo\n", SCRIPTS_REL + "bar.sh": "bar\n", SCRIPTS_REL + "baz.sh": "baz\n",
         "docs/notes.md": "# notes\n",
         SCRIPTS_REL + "tests/py/test_foo.py": "", SCRIPTS_REL + "tests/py/unit/test_baz.py": ""},
    ) == (0, SCRIPTS_REL + "tests/py/test_foo.py\n",
          "affected-suites: no rule places docs/notes.md; no test file covers them, so the full suite at the PR runs them\n")


def test_two_unplaced_files_alone_exit_3_naming_both_on_stderr(fake_processes, run_cli, affected, tmp_path):
    code, out, err = affected_by(
        fake_processes, run_cli, affected, tmp_path, ["notes.md", "memo.md"],
        {"notes.md": "# notes\n", "memo.md": "# memo\n", SCRIPTS_REL + "foo.sh": "foo\n",
         SCRIPTS_REL + "tests/py/test_foo.py": ""})
    assert (code, out, "notes.md" in err, "memo.md" in err) == (3, "", True, True)


def test_run_state_alone_exits_3_and_prints_nothing(fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [".tdd/issue-416.md", ".tdd/issue-416-refactor-owed.md"],
        {".tdd/issue-416.md": "- [x] step one\n", ".tdd/issue-416-refactor-owed.md": "refactor owed [x]\n",
         SCRIPTS_REL + "foo.sh": "foo\n"},
    ) == (3, "", "")


def test_run_state_alongside_a_file_no_rule_places_exits_3_naming_that_file(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [".tdd/issue-416.md", "notes.md"],
        {".tdd/issue-416.md": "- [x] step one\n", "notes.md": "# notes\n",
         SCRIPTS_REL + "foo.sh": "foo\n", SCRIPTS_REL + "bar.sh": "bar\n",
         SCRIPTS_REL + "tests/py/test_foo.py": "", SCRIPTS_REL + "tests/py/unit/test_bar.py": ""},
    ) == (3, "", "affected-suites: no rule places notes.md; no test file covers them, so the full suite at the PR runs them\n")


SKILL = "skills/tdd/SKILL.md"


HEADER = '#!/usr/bin/env bash\nHERE="$(cd "$(dirname "$0")" && pwd)"\n'


def pytest_plants(*names):
    return {SCRIPTS_REL + "tests/py/test_%s.py" % n: "def test_x(): pass\n" for n in names}


def pytest_paths(*names):
    return "".join(SUITES + "py/test_%s.py\n" % n for n in names)


def test_rule_2_a_lib_prints_the_pytest_file_of_every_script_that_sources_it_and_no_others(
        fake_processes, run_cli, affected, tmp_path):
    sourcing = '#!/usr/bin/env bash\nsource "$HERE/lib/bar.sh"\n'
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "lib/bar.sh"],
        {SCRIPTS_REL + "lib/bar.sh": "bar_fn() { :; }\n",
         SCRIPTS_REL + "alpha.sh": sourcing, SCRIPTS_REL + "beta.sh": sourcing,
         SCRIPTS_REL + "gamma.sh": "echo gamma\n", SCRIPTS_REL + "bar.sh": "echo bar\n",
         **pytest_plants("alpha", "beta", "gamma", "bar")},
    ) == (0, pytest_paths("alpha", "beta"), "")


def test_487_a_lib_file_whose_callers_source_line_ends_in_a_continuation_maps_to_that_callers_pytest_file(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "lib/bar.sh"],
        {SCRIPTS_REL + "lib/bar.sh": "bar_fn() { echo 2; }\n",
         SCRIPTS_REL + "alpha.sh": HEADER + 'source "$HERE/lib/bar.sh" \\\n  || { echo "alpha: cannot read lib/bar.sh" >&2; exit 2; }\n',
         SCRIPTS_REL + "gamma.sh": "echo gamma\n", **pytest_plants("alpha", "gamma")},
    ) == (0, pytest_paths("alpha"), "")


def test_487_a_caller_whose_source_line_ends_at_the_lib_path_with_or_without_a_trailing_quote_and_spaces_still_maps_to_its_pytest_file(
        fake_processes, run_cli, affected, tmp_path):
    callers = {"alpha": 'source "$HERE/lib/bar.sh"\n', "beta": 'source "$HERE/lib/bar.sh"   \n',
               "delta": "source $HERE/lib/bar.sh\n", "epsilon": "source $HERE/lib/bar.sh  \n"}
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "lib/bar.sh"],
        {SCRIPTS_REL + "lib/bar.sh": "bar_fn() { echo 2; }\n", SCRIPTS_REL + "gamma.sh": "echo gamma\n",
         **{SCRIPTS_REL + n + ".sh": HEADER + line for n, line in callers.items()},
         **pytest_plants(*callers, "gamma")},
    ) == (0, pytest_paths("alpha", "beta", "delta", "epsilon"), "")


def test_487_a_comment_that_names_a_lib_file_is_still_not_a_dependency(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "lib/bar.sh"],
        {SCRIPTS_REL + "lib/bar.sh": "bar_fn() { echo 2; }\n",
         SCRIPTS_REL + "alpha.sh": HEADER + 'source "$HERE/lib/bar.sh"\n',
         SCRIPTS_REL + "beta.sh": HEADER + '# source "$HERE/lib/bar.sh" \\\n',
         SCRIPTS_REL + "gamma.sh": HEADER + '  # . "$HERE/lib/bar.sh"\n',
         **pytest_plants("alpha", "beta", "gamma")},
    ) == (0, pytest_paths("alpha"), "")


def module_shim(module):
    return '#!/bin/sh\nexec python3 -m veri.%s "$@"\n' % module


def test_a_touched_veri_module_prints_its_pytest_file_without_widening(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "veri/event_log.py"],
        {SCRIPTS_REL + "veri/event_log.py": "def main(): return 2\n",
         SCRIPTS_REL + "tests/py/test_event_log.py": "def test_main(): pass\n",
         SCRIPTS_REL + "event-log.sh": module_shim("event_log"), SCRIPTS_REL + "bar.sh": "bar\n"},
    ) == (0, SUITES + "py/test_event_log.py\n", "")


def test_a_touched_pytest_file_under_tests_py_prints_itself_without_widening(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SCRIPTS_REL + "tests/py/test_status.py"],
        {SCRIPTS_REL + "tests/py/test_status.py": "def test_main(): assert False\n",
         SCRIPTS_REL + "foo.sh": "foo\n", SCRIPTS_REL + "bar.sh": "bar\n"},
    ) == (0, SUITES + "py/test_status.py\n", "")


def working_tree_git(touched=(), untracked_=(), counted=(), counted_untracked=()):
    def lines(names):
        return "".join(n + "\n" for n in names)

    def run(args, **kwargs):
        if list(args[:2]) == ["git", "rev-parse"]:
            return subprocess.CompletedProcess(args, 0, "abc\n", "")
        if list(args[:3]) == ["git", "diff", "--name-only"]:
            return subprocess.CompletedProcess(args, 0, lines(counted if "--diff-filter=AD" in args else touched), "")
        if list(args[:3]) == ["git", "diff", "-U0"]:
            return subprocess.CompletedProcess(args, 1, "", "")
        if list(args[:3]) == ["git", "ls-files", "--others"]:
            return subprocess.CompletedProcess(args, 0, lines(counted_untracked if "--" in args else untracked_), "")
        raise AssertionError("unexpected command: %r" % (args,))
    return run


def test_working_tree_with_nothing_changed_since_base_exits_3_and_prints_nothing(
        fake_processes, run_cli, affected, tmp_path):
    _install(fake_processes, working_tree_git())
    assert run_cli(affected, ["base"], cwd=tmp_path) == (3, "", "")


def test_main_prints_the_pytest_file_of_a_touched_script_and_never_a_bash_suite(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/foo.sh"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "skills/tdd/scripts/tests/py").mkdir(parents=True)
    _touch(tmp_path / "skills/tdd/scripts/tests/py/test_foo.py")
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (
        0, "skills/tdd/scripts/tests/py/test_foo.py\n", "")


def test_main_skips_a_directory_named_like_a_script_when_reading_lib_callers(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/lib/x.sh"]))
    monkeypatch.chdir(tmp_path)
    scripts = tmp_path / "skills/tdd/scripts"
    (scripts / "dir.sh").mkdir(parents=True)
    (scripts / "user.sh").write_text('source "$here/lib/x.sh"\n')
    plant(tmp_path, pytest_plants("user"))
    assert affected.main(["base..head"]) == 0
    assert capsys.readouterr().out == pytest_paths("user")


def test_main_keeps_the_suffix_of_a_script_named_only_by_its_suffix(tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/.sh"]))
    monkeypatch.chdir(tmp_path)
    plant(tmp_path, {SUITES + "py/test_.sh.py": "", SUITES + "py/test_.py": ""})
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (0, SUITES + "py/test_.sh.py\n", "")


def test_main_skips_a_directory_named_like_a_pytest_file_when_mapping_a_module(
        tmp_path, monkeypatch, capsys, affected, fake_processes):
    _install(fake_processes, fake_git(["skills/tdd/scripts/veri/foo.py"]))
    monkeypatch.chdir(tmp_path)
    (tmp_path / SUITES / "py/test_foo.py").mkdir(parents=True)
    plant(tmp_path, {SUITES + "py/unit/test_foo.py": ""})
    assert (affected.main(["base..head"]),) + tuple(capsys.readouterr()) == (0, SUITES + "py/unit/test_foo.py\n", "")


def test_working_tree_a_new_untracked_suite_is_printed(fake_processes, run_cli, affected, tmp_path):
    baz = SUITES + "py/test_baz.py"
    _install(fake_processes, working_tree_git(untracked_=[baz], counted_untracked=[baz]))
    plant(tmp_path, {SCRIPTS_REL + "foo.sh": "foo\n", SUITES + "py/test_foo.py": "", baz: ""})
    assert run_cli(affected, ["base"], cwd=tmp_path) == (0, baz + "\n", "")


def test_run_state_a_tdd_ledger_alongside_a_script_change_prints_exactly_that_scripts_suite(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [".tdd/issue-416.md", SCRIPTS_REL + "foo.sh"],
        {".tdd/issue-416.md": "- [x] step one\n", SCRIPTS_REL + "foo.sh": "foo\n", SCRIPTS_REL + "bar.sh": "bar\n",
         **pytest_plants("foo", "bar")},
    ) == (0, pytest_paths("foo"), "")


def test_a_changed_makefile_or_claude_md_alone_places_without_widening_and_prints_no_suite(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, ["Makefile"],
        {"Makefile": "test:\n", **pytest_plants("foo")}) == (3, "", "")
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, ["CLAUDE.md"],
        {"CLAUDE.md": "# veri\n"}) == (3, "", "")


def test_a_changed_fixture_alone_places_without_widening_and_prints_no_suite(
        fake_processes, run_cli, affected, tmp_path):
    assert affected_by(
        fake_processes, run_cli, affected, tmp_path, [SUITES + "fixtures/plan.md"],
        {SUITES + "fixtures/plan.md": "# plan\n", **pytest_plants("foo")}) == (3, "", "")


@pytest.mark.parametrize("name", ["pytest_leg", "network_guard", "small_case_guard", "serial_seen", "private_tmp_path"])
def test_a_changed_leg_module_under_tests_leg_selects_what_it_selected_under_veri_4051(
        fake_processes, run_cli, affected, tmp_path, name):
    """The leg moved from veri/ to tests/leg/ (#4051); a changed leg module still selects its own test files."""
    tests = {"skills/tdd/scripts/tests/py/test_%s.py" % name: "def test_x():\n    pass\n",
             "skills/tdd/scripts/tests/py/unit/test_%s.py" % name: "def test_x():\n    pass\n"}
    expected = "".join(t + "\n" for t in tests)

    for changed in ("skills/tdd/scripts/tests/leg/%s.py" % name, "skills/tdd/scripts/veri/%s.py" % name):
        assert affected_by(fake_processes, run_cli, affected, tmp_path, [changed], {changed: "", **tests}) == (
            0, expected, "")


PY = "skills/tdd/scripts/tests/py/"


def test_a_changed_module_lists_its_process_test_file_beside_its_other_test_files_4425(
        fake_processes, run_cli, affected, tmp_path):
    files = {PY + "test_foo.py": "", PY + "unit/test_foo.py": "", PY + "test_foo_process.py": "",
             PY + "unit/test_foo_process.py": ""}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, "skills/tdd/scripts/veri/foo.py", files) == [
        PY + "test_foo.py", PY + "test_foo_process.py", PY + "unit/test_foo.py"]


def test_a_changed_shim_lists_the_process_test_file_of_its_name_with_underscores_4425(
        fake_processes, run_cli, affected, tmp_path):
    files = {PY + "unit/test_foo_bar.py": "", PY + "test_foo_bar_process.py": "", PY + "test_foo-bar_process.py": ""}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, "skills/tdd/scripts/foo-bar.sh", files) == [
        PY + "test_foo_bar_process.py", PY + "unit/test_foo_bar.py"]


NAMING = {
    PY + "test_imports_it_process.py": 'step = importlib.import_module("veri.foo_bar")\n',
    PY + "test_runs_its_shim_process.py": 'subprocess.run([str(SCRIPTS / "foo-bar.sh")])\n',
    PY + "test_runs_its_module_process.py": 'subprocess.run(["python3", "skills/tdd/scripts/veri/foo_bar.py"])\n',
    PY + "test_names_neither_process.py": 'run("foo_bar")\nimportlib.import_module("veri.foo_bar_baz")\n'
                                          'subprocess.run([str(SCRIPTS / "foo-bar-baz.sh")])\n',
    PY + "unit/test_unit_imports_it.py": 'importlib.import_module("veri.foo_bar")\n',
    PY + "test_imports_it.py": 'importlib.import_module("veri.foo_bar")\n',
}


NAMED = [PY + "test_imports_it_process.py", PY + "test_runs_its_module_process.py", PY + "test_runs_its_shim_process.py"]


@pytest.mark.parametrize("changed", ["skills/tdd/scripts/veri/foo_bar.py", "skills/tdd/scripts/foo-bar.sh"])
def test_a_changed_module_or_shim_lists_every_process_test_file_importing_or_running_it_by_name_and_no_other_4425(
        fake_processes, run_cli, affected, tmp_path, changed):
    assert selected_for(fake_processes, run_cli, affected, tmp_path, changed, NAMING) == NAMED


HOP = {
    "skills/tdd/scripts/veri/helper.py": "def go():\n    pass\n",
    "skills/tdd/scripts/veri/user.py": "import os\nimport helper\n",
    "skills/tdd/scripts/veri/other_user.py": "from helper import go\n",
    "skills/tdd/scripts/veri/mentions.py": "# helper is not imported here\nimport os\n",
    PY + "test_halves_process.py": 'subprocess.run([str(SCRIPTS / "user.sh")])\n',
    PY + "test_other_halves_process.py": 'importlib.import_module("veri.other_user")\n',
    PY + "test_mentions_process.py": 'importlib.import_module("veri.mentions")\n',
    PY + "unit/test_user.py": 'importlib.import_module("veri.user")\n',
}


def test_a_changed_module_no_process_file_names_lists_the_process_files_naming_a_module_importing_it_4425(
        fake_processes, run_cli, affected, tmp_path):
    assert selected_for(fake_processes, run_cli, affected, tmp_path, "skills/tdd/scripts/veri/helper.py", HOP) == [
        PY + "test_halves_process.py", PY + "test_other_halves_process.py"]


def test_a_changed_module_a_process_file_names_lists_no_process_file_of_its_importers_4425(
        fake_processes, run_cli, affected, tmp_path):
    files = {**HOP, PY + "test_names_helper_process.py": 'importlib.import_module("veri.helper")\n'}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, "skills/tdd/scripts/veri/helper.py", files) == [
        PY + "test_names_helper_process.py"]


def test_a_changed_module_lists_the_process_files_running_a_shim_of_another_name_that_execs_it_4425(
        fake_processes, run_cli, affected, tmp_path):
    files = {
        "skills/tdd/scripts/veri/prd_tally.py": "def main():\n    pass\n",
        "skills/tdd/scripts/tally-up.sh": '#!/bin/sh\n# tally-up.sh: a shim\nexec "$py" "$(dirname "$0")/veri/prd_tally.py" "$@"\n',
        "skills/tdd/scripts/mentions-tally.sh": '#!/bin/sh\n# reads what veri/prd_tally.py writes\nexec "$py" "$(dirname "$0")/veri/other.py"\n',
        PY + "test_tally_process.py": 'subprocess.run([str(SCRIPTS / "tally-up.sh")])\n',
        PY + "test_mentions_tally_process.py": 'subprocess.run([str(SCRIPTS / "mentions-tally.sh")])\n',
    }

    assert selected_for(fake_processes, run_cli, affected, tmp_path, "skills/tdd/scripts/veri/prd_tally.py", files) == [
        PY + "test_tally_process.py"]


def test_a_changed_module_lists_the_files_split_from_its_test_file_6883(
        fake_processes, run_cli, affected, tmp_path):
    split = '"""In-process cases for veri/foo.py."""\nimportlib.import_module("veri.foo")\n'
    files = {PY + "test_foo.py": "", PY + "unit/test_foo.py": "", PY + "test_foo_groups.py": split,
             PY + "test_foo_own_cases.py": split, PY + "unit/test_foo_refusals.py": split,
             PY + "unit/test_foo_process.py": "", PY + "test_foobar.py": "", PY + "unit/test_foobar.py": ""}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, "skills/tdd/scripts/veri/foo.py", files) == [
        PY + "test_foo.py", PY + "test_foo_groups.py", PY + "test_foo_own_cases.py", PY + "unit/test_foo.py",
        PY + "unit/test_foo_refusals.py"]


def test_a_changed_module_lists_no_file_of_a_module_whose_name_it_prefixes_6883(
        fake_processes, run_cli, affected, tmp_path):
    def cases_of(module, *also_loads):
        return '"""In-process cases for veri/%s.py."""\n' % module + "".join(
            'importlib.import_module("veri.%s")\n' % m for m in (module, *also_loads))

    veri = SCRIPTS_REL + "veri/"
    own = {PY + "test_verify.py": cases_of("verify"), PY + "unit/test_verify.py": cases_of("verify"),
           PY + "test_verify_home_gitconfig.py": cases_of("verify"),
           PY + "unit/test_verify_gates.py": cases_of("verify", "verify_branch")}
    other = {PY + "test_verify_branch.py": cases_of("verify_branch"),
             PY + "unit/test_verify_branch.py": cases_of("verify_branch", "verify"),
             PY + "test_verify_branch_repair_steps.py": cases_of("verify_branch"),
             PY + "unit/test_verify_branch_held_gaps.py": cases_of("verify_branch", "verify")}
    files = {veri + "verify_branch.py": "", **own, **other}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, veri + "verify.py", files) == sorted(own)


def test_a_changed_module_lists_a_split_file_fitting_a_longer_module_whose_docstring_names_it_6883(
        fake_processes, run_cli, affected, tmp_path):
    def cases(docstring, loads="verify_gates"):
        return '"""%s"""\nimportlib.import_module("veri.%s")\n' % (docstring, loads)

    veri = SCRIPTS_REL + "veri/"
    own = {PY + "unit/test_verify.py": cases("In-process cases for veri/verify.py.", "verify"),
           PY + "unit/test_verify_gates.py": cases("In-process cases for veri/verify.py: the phase gates' own functions.")}
    other = {PY + "unit/test_verify_gates_refusals.py": cases("In-process cases for veri/verify_gates.py.")
             + "# called by veri/verify.py\n",
             PY + "test_verify_gates_compiled.py": cases("In-process cases over veri/verify.pyc files."),
             PY + "test_verify_gates_vendored.py": cases("In-process cases for oldveri/verify.py.")}
    files = {veri + "verify_gates.py": "", **own, **other}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, veri + "verify.py", files) == sorted(own)


def test_a_changed_module_lists_a_split_file_fitting_a_longer_module_that_loads_only_it_6883(
        fake_processes, run_cli, affected, tmp_path):
    def cases(*loads, docstring="The frozen re-record cases."):
        return '"""%s"""\n' % docstring + "".join('importlib.import_module("veri.%s")\n' % m for m in loads)

    veri = SCRIPTS_REL + "veri/"
    longer = ("tests_frozen_check", "tests_frozen_check_earlier", "tests_frozen_record", "tests_frozen_rerecord")
    own = {PY + "unit/test_tests_frozen_rerecord_refactored.py": cases("tests_frozen"),
           PY + "test_tests_frozen_rerecord_rebased.py": cases("tests_frozen"),
           PY + "unit/test_tests_frozen_check_earlier_legacy.py": cases("case_identity", "tests_frozen"),
           PY + "unit/test_tests_frozen_check_earlier_helpers.py": cases("tests_frozen", "tests_frozen_record")}
    other = {PY + "unit/test_tests_frozen_rerecord_exits.py": cases("tests_frozen_rerecord"),
             PY + "unit/test_tests_frozen_rerecord_approved.py": cases("tests_frozen", "tests_frozen_rerecord"),
             PY + "unit/test_tests_frozen_check_earlier_exempt.py": cases("tests_frozen", "tests_frozen_check"),
             PY + "unit/test_tests_frozen_rerecord_earlier.py": cases(
                 "tests_frozen", docstring="In-process cases for veri/tests_frozen_rerecord.py.")}
    files = {**{veri + m + ".py": "" for m in longer}, **own, **other}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, veri + "tests_frozen.py", files) == sorted(own)


def test_a_changed_module_lists_a_split_file_fitting_a_longer_module_that_does_not_parse_6883(
        fake_processes, run_cli, affected, tmp_path):
    veri = SCRIPTS_REL + "veri/"
    own = {PY + "unit/test_verify.py": "",
           PY + "unit/test_verify_gates_broken.py": 'importlib.import_module("veri.verify_gates")\ndef (:\n'}
    other = {PY + "unit/test_verify_gates.py": '"""In-process cases for veri/verify_gates.py."""\n'}
    files = {veri + "verify_gates.py": "", **own, **other}

    assert selected_for(fake_processes, run_cli, affected, tmp_path, veri + "verify.py", files) == sorted(own)
