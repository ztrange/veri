"""In-process cases for the test-only verb of veri/suite_red_resume.py."""
import importlib


def test_usage_names_the_test_only_verb_beside_the_others_with_its_arguments_for_a_no_argument_call_3113(run_cli):
    module = importlib.import_module("veri.suite_red_resume")

    code, out, err = run_cli(module, [])

    assert (code, out) == (2, "")
    assert "suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>..." in err


def test_the_test_only_exit_0_branch_in_suite_repair_md_ticks_the_step_with_a_ledger_and_a_step_title_3113():
    import pathlib
    import re

    skill = (pathlib.Path(__file__).resolve().parents[4] / "SUITE-REPAIR.md").read_text()
    branch = skill.split("suite-red-resume.sh test-only", 1)[1].split("**Exit 1:**", 1)[0]

    tick = re.search(r"\$S/tick-ledger\.sh([^\n]*)", branch).group(1)

    assert '.tdd/issue-<n>.md "$($S/next-unchecked.sh < .tdd/issue-<n>.md)"' in tick, tick


def test_5989_test_only_without_full_exits_1_naming_a_red_suite_that_is_no_test_file_though_it_passes_alone(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, _, err = run_cli(module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)"], cwd=tmp_path)

    assert code == 1
    assert "make check (nilaway)" in err


def test_5989_test_only_with_full_exits_0_when_full_passes_on_a_test_only_diff_though_alone_would_fail(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if "make check test" in line else 1, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_full_exits_1_naming_a_red_test_file_still_red_alone_though_full_passes(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if "make check test" in line else 1, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 1
    assert "pkg/a_test.go is still red alone" in err


def test_5989_test_only_with_full_exits_1_naming_the_full_command_as_still_red_when_it_fails_though_alone_would_pass(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (1 if "make check test" in line else 0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 1
    assert any("make check test" in line and "still red" in line for line in err.splitlines()), err


def test_5989_test_only_with_full_exits_1_naming_the_production_file_the_diff_touches_though_full_passes(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a.go\npkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full", "make check test"],
        cwd=tmp_path)

    assert code == 1
    assert "pkg/a.go is a production file" in err
    assert "pkg/a_test.go" not in err


def test_5989_test_only_with_full_given_no_command_exits_2_printing_the_usage_that_names_full(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "make check (nilaway)", "--full"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert "suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>... [--full <full-cmd>]" in err


def test_5989_test_only_with_a_red_file_listing_a_test_file_judges_by_alone_and_never_runs_the_flag_or_its_value(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("pkg/a_test.go — --- FAIL: TestX\n")
    fake = fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if fake.argvs[-1][-1] == "pkg/a_test.go" else 1, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file", str(red)], cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_a_red_file_listing_no_test_file_and_no_full_exits_1_saying_no_failing_case_though_the_test_file_suite_passes_alone(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file", str(red)], cwd=tmp_path)

    assert code == 1, err
    assert "names no failing case" in err


def test_5989_test_only_with_a_red_file_that_cannot_be_read_exits_2_naming_it(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "absent-red-file"
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file", str(red)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert str(red) in err


def test_5989_test_only_with_full_and_a_red_file_listing_no_test_file_exits_1_naming_the_full_command_as_still_red_though_the_test_file_suite_passes_alone(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (1 if "make check test" in line else 0, "", ""),
    })

    code, _, err = run_cli(
        module,
        ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 1, err
    assert any("make check test" in line and "still red" in line for line in err.splitlines()), err


def test_5989_test_only_with_full_and_a_red_file_listing_no_test_file_and_no_suite_exits_1_naming_the_full_command_as_still_red(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (1 if "make check test" in line else 0, "", ""),
    })

    code, _, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 1, err
    assert any("make check test" in line and "still red" in line for line in err.splitlines()), err


def test_5989_test_only_with_full_and_a_red_file_listing_a_test_file_exits_0_judged_by_alone_though_full_would_fail(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("pkg/a_test.go — --- FAIL: TestX\n")
    fake = fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (
            0 if "make check test" not in line and fake.argvs[-1][-1] == "pkg/a_test.go" else 1, "", ""),
    })

    code, _, err = run_cli(
        module,
        ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_full_and_a_red_file_listing_no_test_file_exits_0_when_full_passes_though_alone_would_fail_on_the_test_file_suite(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    red = tmp_path / "red"
    red.write_text("make check (nilaway) — pkg/a_test.go:12: Potential nil panic detected\n")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": lambda line, **kwargs: (0 if "make check test" in line else 1, "", ""),
    })

    code, _, err = run_cli(
        module,
        ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--full", "make check test", "--red-file", str(red)],
        cwd=tmp_path)

    assert code == 0, err


def test_5989_test_only_with_red_file_given_no_file_exits_2_printing_the_usage_that_names_red_file(run_cli, tmp_path, fake_processes):
    module = importlib.import_module("veri.suite_red_resume")
    fake_processes.answers({
        "git diff --name-only": (0, "pkg/a_test.go\n", ""),
        "git diff": (0, '+\tif len(calls) == 0 { t.Fatal("no calls") }\n', ""),
        "git ls-files": (0, "", ""),
        "sh -c": (0, "", ""),
    })

    code, out, err = run_cli(
        module, ["test-only", "abc1234", 'go test "$1"', "pkg/a_test.go", "--red-file"], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert ("suite-red-resume.sh test-only <base-sha> <alone-cmd> <suite>... "
            "[--full <full-cmd>] [--red-file <red-file>]") in err
