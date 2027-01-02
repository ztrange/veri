"""refactor_owed: the step verb's one line for a candidate."""
import importlib

import pytest


@pytest.fixture
def refactor_owed():
    return importlib.import_module("veri.refactor_owed")


def test_step_with_no_candidate_exits_2_and_names_the_step_verb_on_its_own_line_right_after_list_6159(
        capsys, refactor_owed):
    code = refactor_owed.main(["step"])

    captured = capsys.readouterr()
    lines = [line.strip() for line in captured.err.splitlines()]
    after = lines.index("refactor-owed.sh list <file>") + 1
    assert (code, captured.out, lines[after:after + 1]) == (2, "", ["refactor-owed.sh step '<candidate>'"])


def test_step_prints_the_candidates_head_and_its_backtick_quoted_paths_and_none_of_its_other_prose_6159(
        capsys, refactor_owed):
    text = ("Deep Nesting: Extract Function — the loop in `skills/tdd/scripts/veri/walk.py` repeats what "
            "`skills/tdd/scripts/lib/shim-python.sh` already does, so I would fold them")

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (
        0, "Deep Nesting: Extract Function — in skills/tdd/scripts/veri/walk.py, "
           "skills/tdd/scripts/lib/shim-python.sh\n")


def test_step_prints_the_head_alone_for_a_candidate_with_a_dash_and_no_backtick_quoted_path_6159(
        capsys, refactor_owed):
    text = "Long Method: Extract Function — the launch loop does three things, so I would split it"

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (0, "Long Method: Extract Function\n")


def test_step_prints_a_candidate_with_no_dash_whole_even_when_it_holds_a_backtick_quoted_path_6159(
        capsys, refactor_owed):
    text = "Long Method: Extract Function in `skills/tdd/scripts/veri/walk.py`"

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (0, f"{text}\n")


@pytest.mark.parametrize("prefix", ["out-of-scope | ", "test-only | "])
def test_step_prints_for_a_prefixed_candidate_the_line_it_prints_without_the_prefix_6159(
        capsys, refactor_owed, prefix):
    text = "Long Method: Extract Function — the loop in `skills/tdd/scripts/veri/walk.py` does three things"

    code = refactor_owed.main(["step", prefix + text])

    assert (code, capsys.readouterr().out) == (
        0, "Long Method: Extract Function — in skills/tdd/scripts/veri/walk.py\n")


def test_step_prints_a_slashless_span_as_a_path_only_when_it_is_the_file_name_of_a_tracked_file_6159(
        capsys, fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "skills/tdd/scripts/veri/run_leaf.py\0", "")})
    text = "Long Method: Extract Function — `run_leaf.main` in `run_leaf.py` repeats `launch_and_relay`"

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (0, "Long Method: Extract Function — in run_leaf.py\n")


def test_step_leaves_out_a_backtick_quoted_span_holding_a_slash_and_whitespace_and_keeps_the_path_6159(
        capsys, refactor_owed):
    text = ("Long Method: Extract Function — I would not `rm a/b because slow` while "
            "`skills/tdd/scripts/veri/walk.py` does three things")

    code = refactor_owed.main(["step", text])

    assert (code, capsys.readouterr().out) == (
        0, "Long Method: Extract Function — in skills/tdd/scripts/veri/walk.py\n")
