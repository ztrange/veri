"""In-process cases for the pre-existing verb of veri/suite_red_resume.py."""
import importlib

import pytest


def _pre_existing_case(run_cli, tmp_path, fake_processes, runs, argv, add_code=0):
    """Answer git's worktree calls and the one-file command. `runs` maps each red file to its run on the rebased tip
    and on the pre-rebase sha, each `(exit, output)`; a file whose sha run is None is absent from that sha."""
    module = importlib.import_module("veri.suite_red_resume")
    (tmp_path / "CLAUDE.md").write_text('veri: one test file: `run-one "$1"`\n')
    fake = None

    def add(line, **kwargs):
        if add_code:
            return (add_code, "", "fatal: invalid reference\n")
        for name, (_, at_sha) in runs.items():
            if at_sha is not None:
                path = tmp_path / fake.argvs[-1][-2] / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("")
        return (0, "", "")

    def one_file(line, **kwargs):
        tip, at_sha = runs[fake.argvs[-1][-1]]
        return (*(at_sha if kwargs.get("cwd") else tip), "")

    fake = fake_processes.answers({"git worktree add": add, "sh -c": one_file, "git": (0, "", "")})
    code, out, err = run_cli(module, ["pre-existing", *argv], cwd=tmp_path)
    return code, out, err, [(argv_, kwargs.get("cwd")) for argv_, kwargs in fake.seen]


def _red(*cases):
    return (2, "".join(f"FAILED {case} - assert 1 == 2\n" for case in cases) + "== 1 failed in 0.1s ==\n")


def test_5127_pre_existing_exits_0_printing_each_case_red_on_the_tip_and_on_the_pre_rebase_sha_and_removes_its_worktree(run_cli, tmp_path, fake_processes):
    code, out, _, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x"), _red("tests/test_a.py::test_x", "tests/test_a.py::test_y")),
         "tests/test_b.py": (_red("tests/test_b.py::test_z"), _red("tests/test_b.py::test_z"))},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (0, "tests/test_a.py::test_x\ntests/test_b.py::test_z\n")
    assert ["git", "worktree", "add", "--detach", ".tdd/pre-rebase-abc1234", "abc1234"] in [args for args, _ in calls]
    assert [(args, cwd) for args, cwd in calls if args[:2] == ["sh", "-c"]] == [
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_a.py"], None),
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_a.py"], ".tdd/pre-rebase-abc1234"),
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_b.py"], None),
        (["sh", "-c", 'run-one "$1"', "sh", "tests/test_b.py"], ".tdd/pre-rebase-abc1234")]
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_5127_pre_existing_exits_1_naming_a_new_red_case_in_a_file_already_red_on_the_pre_rebase_sha(run_cli, tmp_path, fake_processes):
    code, _, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x", "tests/test_a.py::test_new"), _red("tests/test_a.py::test_x"))},
        ["abc1234", "tests/test_a.py"])

    assert code == 1
    assert "tests/test_a.py::test_new is not red on abc1234" in err and "test_x is not red" not in err
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_5127_pre_existing_exits_1_naming_a_red_case_of_a_file_green_on_the_pre_rebase_sha(run_cli, tmp_path, fake_processes):
    code, _, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x"), _red("tests/test_a.py::test_x")),
         "tests/test_b.py": (_red("tests/test_b.py::test_z"), (0, "== 3 passed in 0.1s ==\n"))},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert code == 1
    assert "tests/test_b.py::test_z is not red on abc1234" in err and "test_x is not red" not in err
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_pre_existing_exits_3_naming_each_file_as_passing_alone_when_every_named_file_passes_alone_on_the_rebased_tip_5167(run_cli, tmp_path, fake_processes):
    green = (0, "== 3 passed in 0.1s ==\n")
    code, out, err, _ = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (green, green), "tests/test_b.py": (green, green)},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (3, "")
    for name in ("tests/test_a.py", "tests/test_b.py"):
        assert any(name in line and "alone" in line and "pass" in line for line in err.splitlines()), err


def test_pre_existing_exits_3_when_every_file_passes_alone_on_the_rebased_tip_whatever_its_run_on_the_pre_rebase_sha_5167(run_cli, tmp_path, fake_processes):
    green = (0, "== 3 passed in 0.1s ==\n")
    code, out, err, _ = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (green, (2, "make: *** [test] Error 2\n")), "tests/test_b.py": (green, _red("tests/test_b.py::test_z"))},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (3, ""), err
    assert "no failing case" not in err


def test_pre_existing_exits_1_naming_the_case_red_alone_beside_a_file_passing_alone_on_the_rebased_tip_5167(run_cli, tmp_path, fake_processes):
    green = (0, "== 3 passed in 0.1s ==\n")
    code, out, err, _ = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (green, green), "tests/test_b.py": (_red("tests/test_b.py::test_z"), green)},
        ["abc1234", "tests/test_a.py", "tests/test_b.py"])

    assert (code, out) == (1, "")
    assert "tests/test_b.py::test_z is not red on abc1234" in err


def test_5127_pre_existing_counts_a_red_file_the_pre_rebase_sha_does_not_hold_as_new_without_running_it_there(run_cli, tmp_path, fake_processes):
    code, _, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes,
        {"tests/test_a.py": (_red("tests/test_a.py::test_x"), _red("tests/test_a.py::test_x")),
         "tests/test_new.py": (_red("tests/test_new.py::test_n"), None)},
        ["abc1234", "tests/test_a.py", "tests/test_new.py"])

    assert code == 1
    assert "tests/test_new.py::test_n is not red on abc1234" in err
    assert ("tests/test_new.py", ".tdd/pre-rebase-abc1234") not in [
        (args[-1], cwd) for args, cwd in calls if args[:2] == ["sh", "-c"]]


@pytest.mark.parametrize("broken", [
    (5, "== no tests ran in 0.01s ==\n"),
    (2, "ERROR tests/test_a.py\n== 1 error in 0.1s ==\n"),
    (2, "make: *** [test] Error 2\n"),
], ids=["no-cases-collected", "collection-error", "refused-leg"])
@pytest.mark.parametrize("where", ["tip", "pre-rebase"])
def test_5127_pre_existing_exits_2_on_a_run_that_names_no_failing_case_never_counting_it_red(run_cli, tmp_path, fake_processes, broken, where):
    red = _red("tests/test_a.py::test_x")
    runs = {"tests/test_a.py": (broken, red) if where == "tip" else (red, broken)}
    code, out, err, calls = _pre_existing_case(run_cli, tmp_path, fake_processes, runs, ["abc1234", "tests/test_a.py"])

    assert (code, out) == (2, "")
    assert "tests/test_a.py" in err and "no failing case" in err
    assert calls[-1][0] == ["git", "worktree", "remove", "--force", ".tdd/pre-rebase-abc1234"]


def test_5127_pre_existing_exits_2_when_git_cannot_add_the_pre_rebase_worktree_running_no_test(run_cli, tmp_path, fake_processes):
    code, out, err, calls = _pre_existing_case(
        run_cli, tmp_path, fake_processes, {"tests/test_a.py": (_red("tests/test_a.py::test_x"), None)},
        ["abc1234", "tests/test_a.py"], add_code=128)

    assert (code, out) == (2, "")
    assert "git worktree add" in err and "invalid reference" in err
    assert [args for args, _ in calls if args[:2] == ["sh", "-c"]] == []


def test_5127_pre_existing_exits_2_on_a_non_hex_sha_no_test_file_or_no_one_file_command(run_cli, tmp_path, fake_processes):
    bad_sha = _pre_existing_case(run_cli, tmp_path, fake_processes, {}, ["HEAD~1", "tests/test_a.py"])
    no_file = _pre_existing_case(run_cli, tmp_path, fake_processes, {}, ["abc1234"])
    (tmp_path / "CLAUDE.md").unlink()
    module = importlib.import_module("veri.suite_red_resume")
    no_line = run_cli(module, ["pre-existing", "abc1234", "test_a.py"], cwd=tmp_path)

    assert (bad_sha[0], bad_sha[3]) == (2, [])
    assert (no_file[0], no_file[3]) == (2, [])
    assert no_line[0] == 2 and "veri: one test file:" in no_line[2]
