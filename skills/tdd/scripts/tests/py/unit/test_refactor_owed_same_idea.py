"""refactor_owed: taken refuses a candidate that is the same idea as one not applied."""
import importlib

import pytest


@pytest.fixture
def refactor_owed():
    return importlib.import_module("veri.refactor_owed")


SPLIT_A = "Large Module: Extract Class — `src/a.py` is over 400 lines; move `parse` and `read` out"


MOVE_A = "Large Module: Move Function — move `read` and `parse` out of `src/a.py`"


TEST_FILE = "tests/test_a.py"


@pytest.mark.parametrize("earlier, outcome, later", [
    pytest.param(SPLIT_A, "not-done | transform-rejected | ", MOVE_A.replace("Large Module", "Long Function"),
                 id="another smell"),
    pytest.param(SPLIT_A.replace("Large Module: ", ""), "not-done | transform-rejected | ",
                 MOVE_A.replace("Large Module: ", ""), id="no smell"),
    pytest.param(SPLIT_A, "not-done | transform-rejected | ", MOVE_A.replace("`src/a.py`", "`src/a.py` and `src/b.py`"),
                 id="another non-test file"),
    pytest.param(SPLIT_A.replace("src/a.py", TEST_FILE), "not-done | transform-rejected | ",
                 MOVE_A.replace("src/a.py", TEST_FILE), id="no non-test file"),
    pytest.param(f"{SPLIT_A} of `a.py`", "not-done | transform-rejected | ",
                 "Large Module: Move Function — move `write` and `dump` out of `a.py`, that is `src/a.py`",
                 id="only the file's name shared"),
    pytest.param(SPLIT_A, "applied | 1a2b3c4 | ", MOVE_A, id="applied"),
    pytest.param(SPLIT_A, "not-done | budget-spent | ", MOVE_A, id="budget-spent"),
    pytest.param(SPLIT_A, None, MOVE_A, id="no outcome"),
])
def test_taken_records_a_candidate_whose_earlier_taken_one_is_another_idea_or_not_settled_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, outcome, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0src/b.py\0tests/test_a.py\0", "")})
    owed = tmp_path / "owed.md"
    recorded = f"{outcome}{earlier}\n" if outcome else ""
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\n{recorded}"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


def test_taken_records_a_candidate_sharing_only_words_that_name_no_smell_with_a_rejected_one_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    earlier = "Cleanup: Rename — tidy `parse` in `src/a.py`"
    later = "Cleanup: Inline — fold `parse` in `src/a.py`"
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


UNNAMED_A = "Large Module: Extract Class — split the reading half out of `src/a.py`"


@pytest.mark.parametrize("earlier, reason, later", [
    pytest.param(SPLIT_A, "transform-rejected",
                 "Large Module: Extract Class — `parse` and `read` make `src/a.py` too long; give them a module",
                 id="reworded sentence"),
    pytest.param(SPLIT_A, "no-predicate", MOVE_A, id="different technique"),
    pytest.param(SPLIT_A, "uncovered", UNNAMED_A, id="later names no identifier"),
    pytest.param(UNNAMED_A, "transform-rejected", MOVE_A, id="earlier names no identifier"),
    pytest.param(SPLIT_A, "no-predicate", f"{MOVE_A}, updating `tests/test_a.py`", id="also names a test file"),
    pytest.param(SPLIT_A, "transform-rejected", MOVE_A.replace("`read`", "`write`"),
                 id="one identifier shared, each naming another"),
])
def test_taken_exits_1_on_the_same_idea_as_an_earlier_candidate_that_was_not_applied_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, reason, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0tests/test_a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | {reason} | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (1, before)


def test_taken_exits_1_when_only_a_middle_one_of_several_unapplied_candidates_is_the_same_idea_6193(
        fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0src/b.py\0", "")})
    first = SPLIT_A.replace("Large Module", "Long Function")
    last = SPLIT_A.replace("src/a.py", "src/b.py")
    owed = tmp_path / "owed.md"
    before = (f"### S1\n- {first}\n- {SPLIT_A}\n- {last}\n- {MOVE_A}\n"
              f"taken | {first}\nnot-done | transform-rejected | {first}\n"
              f"taken | {SPLIT_A}\nnot-done | no-predicate | {SPLIT_A}\n"
              f"taken | {last}\nnot-done | uncovered | {last}\n")
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), MOVE_A])

    assert (code, owed.read_text()) == (1, before)


QUEUE = "Long Parameter List: Introduce Parameter Object — `queue` in `src/a.py` takes too many parameters"


QUEUE_5 = QUEUE.replace("`queue`", "`queue(top, issue, kind, body, taken)`")


QUEUE_6 = QUEUE.replace("`queue`", "`queue(top, issue, kind, body, taken, head)`")


@pytest.mark.parametrize("earlier, later", [
    pytest.param(QUEUE_5, QUEUE, id="only the earlier quotes parameters"),
    pytest.param(QUEUE, QUEUE_5, id="only the later quotes parameters"),
    pytest.param(QUEUE_5, QUEUE_6, id="different parameters"),
])
def test_taken_exits_1_on_a_rejected_candidate_quoting_the_same_function_as_a_call_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (1, before)


def test_taken_records_a_candidate_quoting_another_function_with_the_same_parameters_as_a_rejected_one_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    later = QUEUE_5.replace("`queue(", "`render(")
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {QUEUE_5}\n- {later}\ntaken | {QUEUE_5}\nnot-done | transform-rejected | {QUEUE_5}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


FILELESS = ("Long Parameter List: Introduce Parameter Object — `queue(top, issue, kind, body, taken)` "
            "takes 5 parameters; pass a `Comment`")


@pytest.mark.parametrize("earlier, later", [
    pytest.param(FILELESS, QUEUE, id="the earlier names no file"),
    pytest.param(QUEUE, FILELESS, id="the later names no file"),
    pytest.param(FILELESS, "Long Parameter List: Introduce Parameter Object — `queue` takes too many parameters",
                 id="neither names a file"),
])
def test_taken_exits_1_on_a_fileless_candidate_whose_first_identifier_is_a_rejected_ones_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (1, before)


@pytest.mark.parametrize("earlier, later", [
    pytest.param(FILELESS, "Long Parameter List: Introduce Parameter Object — `render` in `src/a.py` takes "
                 "5 parameters; pass a `Comment`", id="only a later identifier shared"),
    pytest.param("Long Parameter List: Introduce Parameter Object — the writer takes too many parameters",
                 "Long Parameter List: Introduce Parameter Object — the reader takes too many parameters",
                 id="neither backticks any"),
])
def test_taken_records_a_fileless_candidate_whose_first_identifier_is_not_a_rejected_ones_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")


TEST_ONLY_QUEUE = QUEUE.replace("src/a.py", TEST_FILE)


@pytest.mark.parametrize("earlier, later", [
    pytest.param(FILELESS, TEST_ONLY_QUEUE, id="the later names only a test file"),
    pytest.param(TEST_ONLY_QUEUE, FILELESS, id="the earlier names only a test file"),
])
def test_taken_records_a_fileless_and_a_test_only_candidate_of_one_smell_and_identifier_as_two_ideas_6400(
        fake_processes, monkeypatch, tmp_path, refactor_owed, earlier, later):
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (0, "src/a.py\0tests/test_a.py\0", "")})
    owed = tmp_path / "owed.md"
    before = f"### S1\n- {earlier}\n- {later}\ntaken | {earlier}\nnot-done | transform-rejected | {earlier}\n"
    owed.write_text(before)

    code = refactor_owed.main(["taken", str(owed), later])

    assert (code, owed.read_text()) == (0, before + f"taken | {later}\n")
