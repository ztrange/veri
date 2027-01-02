"""In-process cases for veri/stack_land.py: the slice pull request's body, its Closes lines and its suite lines."""
import importlib

import pytest
from stack_land_support import World


@pytest.fixture
def stack_land():
    return importlib.import_module("veri.stack_land")


def test_the_slice_pull_requests_body_has_one_closes_line_per_issue_whose_pull_request_merged_into_the_stack_in_the_slices_range_carries_closes(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  subjects="feat: one (#11)\nrefactor: one tidied (#11)\nfeat: two (#12)\n",
                  merged=[(101, "Closes #11\n\nthe first"), (102, "Closes #12"), (103, "Closes #13, merged after the cut")])

    code, out, err = run_cli(stack_land, ["--now"])

    assert [[line for line in body.splitlines() if line.startswith("Closes")] for body in world.bodies] == [
        ["Closes #11", "Closes #12"]], err


def test_a_merged_pull_request_whose_body_reads_reverted_from_the_stack_by_gives_its_issue_no_closes_line_in_the_slice_body(
        monkeypatch, run_cli, stack_land):
    cut, revert = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b", "9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  subjects="feat: one (#11)\nfeat: two (#12)\nrevert: take issue 12's commits off the stack (#12)\n",
                  merged=[(101, "Closes #11\n\nthe first"), (102, "Reverted from stack by %s\n\nthe second" % revert)])

    code, out, err = run_cli(stack_land, ["--now"])

    assert [[line for line in body.splitlines() if line.startswith("Closes")] for body in world.bodies] == [
        ["Closes #11"]], err


def test_an_issue_named_only_by_commit_subjects_in_the_slices_range_gets_no_closes_line_and_is_named_on_stderr(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  subjects="feat: one (#11)\nfix: pushed straight to the stack (#14)\n",
                  merged=[(101, "Closes #11\n\nthe first")])

    code, out, err = run_cli(stack_land, ["--now"])

    assert ([[line for line in body.splitlines() if line.startswith("Closes")] for body in world.bodies],
            [line for line in err.splitlines() if "#14" in line] != [], "#11" in err) == ([["Closes #11"]], True, False), err


def _joined_trailers(monkeypatch, world, said):
    """git (git.out) answers <said> to a `git log` asking for the Veri-Joined trailer, kept in <world>'s log; every
    other call reaches <world>'s fake."""
    git = importlib.import_module("veri.git")
    faked = git.out

    def out(*args, cwd=None):
        if args[:1] == ("log",) and any("Veri-Joined" in arg for arg in args):
            world.log.append(("git",) + args)
            return said
        return faked(*args, cwd=cwd)

    monkeypatch.setattr(git, "out", out)


def test_an_issue_named_both_by_a_landed_veri_joined_issue_trailer_and_by_a_pull_request_merged_into_the_stack_gets_exactly_one_closes_line(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  subjects="feat: joined while GitHub was down\n", merged=[(102, "Closes #15")])
    _joined_trailers(monkeypatch, world, "issue#15 tdd/15-offline-work\n")

    code, out, err = run_cli(stack_land, ["--now"])

    assert [[line for line in body.splitlines() if line.startswith("Closes")] for body in world.bodies] == [
        ["Closes #15"]], err


def test_an_issue_named_by_a_landed_veri_joined_issue_trailer_gets_a_closes_line_though_no_pull_request_merged_into_the_stack_names_it(
        monkeypatch, run_cli, stack_land):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  subjects="feat: one (#11)\nfeat: joined while GitHub was down\n",
                  merged=[(101, "Closes #11\n\nthe first")])
    _joined_trailers(monkeypatch, world, "issue#15 tdd/15-offline-work\n")

    code, out, err = run_cli(stack_land, ["--now"])

    assert [[line for line in body.splitlines() if line.startswith("Closes")] for body in world.bodies] == [
        ["Closes #11", "Closes #15"]], err


@pytest.mark.parametrize("case", ["skipped", "red", "neither"])
def test_the_slice_body_gains_a_line_per_veri_suite_skipped_commit_in_its_range_and_one_naming_stack_local_red_when_it_exists(
        tmp_path, monkeypatch, run_cli, stack_land, case):
    cut = "3f2a9c1d0b7e4a5f6c8d9e0f1a2b3c4d5e6f7a8b"
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    if case == "red":
        (tmp_path / ".tdd" / "stack-local-red").write_text("abc1234 tests/test_a.py::test_one\nmore\n")
    suites = ("1a2b3c4\x1ffeat: one\x1fpassed\n5d6e7f8\x1ffeat: two\x1fskipped opus the hardware is busy\n"
              "9a8b7c6\x1ffix: three\x1f\n") if case == "skipped" else ""
    world = World(monkeypatch, "stack", {"stack-red.sh": (3, ""), "stack-green.sh": (0, cut + "\n")}, ahead=7,
                  suites=suites)

    code, out, err = run_cli(stack_land, ["--now"], cwd=tmp_path)

    expected = {"skipped": ["Suite skipped on 5d6e7f8 feat: two: skipped opus the hardware is busy"],
                "red": [".tdd/stack-local-red exists: a local full run was red: abc1234 tests/test_a.py::test_one"],
                "neither": []}[case]
    assert world.bodies == ["".join(line + "\n" for line in expected)], err
