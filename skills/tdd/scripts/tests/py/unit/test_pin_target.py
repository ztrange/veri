"""pin-target.sh: the verify-pin target is the step's own red report's TARGET_TEST."""
import importlib

import pytest


@pytest.fixture
def pin_target():
    return importlib.import_module("veri.pin_target")


def test_main_prints_the_step_red_reports_target_not_a_red_missing_reports_3324(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::test_a_refuses\nAGAINST_UNMODIFIED: PASSES\n")
    missing = tmp_path / "develop-red-missing.out"
    missing.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::test_b_accepts\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red), str(missing)], cwd=tmp_path)

    assert (code, out.strip()) == (0, "t.py::test_a_refuses"), err


def test_main_prints_only_the_first_target_of_a_red_report_with_several_3324(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TARGET_TEST: t.py::test_first\nTARGET_TEST: t.py::test_second\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out) == (0, "t.py::test_first\n"), err


def test_main_reads_the_target_from_a_stream_json_red_report_3324(
        tmp_path, run_cli, pin_target):
    import json
    report = ("TEST_PATH: t.py\nTARGET_TEST: t.py::test_a_refuses\n"
              "AGAINST_UNMODIFIED: PASSES\n")
    red = tmp_path / "develop-red.out"
    red.write_text("\n".join(json.dumps(r) for r in [
        {"type": "system", "subtype": "init"},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "TARGET_TEST: t.py::test_draft"}]}},
        {"type": "result", "subtype": "success", "is_error": False, "result": report},
    ]) + "\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out.strip()) == (0, "t.py::test_a_refuses"), err


def test_main_skips_non_object_lines_and_non_text_results_in_a_stream_json_report_3324(
        tmp_path, run_cli, pin_target):
    import json
    report = "TARGET_TEST: t.py::test_a_refuses\nAGAINST_UNMODIFIED: PASSES\n"
    red = tmp_path / "develop-red.out"
    red.write_text("\n".join([
        "42",
        json.dumps({"type": "result", "subtype": "success", "result": report}),
        json.dumps({"type": "result", "subtype": "error", "result": None}),
    ]) + "\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out.strip()) == (0, "t.py::test_a_refuses"), err


def test_main_exits_2_printing_nothing_for_an_unreadable_report_3324(
        tmp_path, run_cli, pin_target):
    missing = tmp_path / "no-such-develop-red.out"

    code, out, err = run_cli(pin_target, [str(missing)], cwd=tmp_path)

    assert (code, out) == (2, ""), err


def test_main_exits_2_printing_nothing_for_a_readable_report_with_no_target_3324(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out) == (2, ""), err


def test_main_prints_the_last_passing_red_missing_target_when_the_step_red_report_fails_5042(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::a\nAGAINST_UNMODIFIED: FAILS\n")
    first = tmp_path / "develop-red-missing-1.out"
    first.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::b\nAGAINST_UNMODIFIED: PASSES\n")
    second = tmp_path / "develop-red-missing-2.out"
    second.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::c\nAGAINST_UNMODIFIED: FAILS\n")
    third = tmp_path / "develop-red-missing-3.out"
    third.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::d\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red), str(first), str(second), str(third)], cwd=tmp_path)

    assert (code, out.strip()) == (0, "t.py::d"), err


def test_main_exits_2_printing_nothing_when_no_red_missing_report_passes_and_the_step_red_report_fails_5042(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: a\nAGAINST_UNMODIFIED: FAILS\n")
    missing = tmp_path / "develop-red-missing.out"
    missing.write_text("TEST_PATH: t.py\nTARGET_TEST: b\nAGAINST_UNMODIFIED: FAILS\n")

    code, out, err = run_cli(pin_target, [str(red), str(missing)], cwd=tmp_path)

    assert (code, out) == (2, ""), err


def test_main_reads_against_unmodified_with_trailing_whitespace_as_its_stripped_value_5042(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::a\nAGAINST_UNMODIFIED: FAILS \n")
    missing = tmp_path / "develop-red-missing.out"
    missing.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::b\nAGAINST_UNMODIFIED: PASSES\t\n")

    code, out, err = run_cli(pin_target, [str(red), str(missing)], cwd=tmp_path)

    assert (code, out) == (0, "t.py::b\n"), err


@pytest.mark.parametrize("missing_reports", [[], ["TARGET_TEST: b\nAGAINST_UNMODIFIED: FAILS\n"]])
def test_main_exits_2_naming_the_reason_when_a_failing_step_red_report_has_no_passing_red_missing_report_5042(
        tmp_path, run_cli, pin_target, missing_reports):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: a\nAGAINST_UNMODIFIED: FAILS\n")
    paths = []
    for i, text in enumerate(missing_reports):
        paths.append(tmp_path / f"develop-red-missing-{i}.out")
        paths[-1].write_text(text)

    code, out, err = run_cli(pin_target, [str(red), *map(str, paths)], cwd=tmp_path)

    assert (code, out, "no red-missing report says AGAINST_UNMODIFIED: PASSES" in err,
            "Traceback" in err) == (2, "", True, False), err


@pytest.mark.parametrize("verdict", ["AGAINST_UNMODIFIED: HOLDS\n", ""], ids=["holds", "no-line"])
def test_main_skips_a_red_missing_report_that_holds_or_names_no_verdict_5042(tmp_path, run_cli, pin_target, verdict):
    """Only a red-missing report saying PASSES is a target: one saying HOLDS, or with no AGAINST_UNMODIFIED: line,
    is skipped like one saying FAILS."""
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::a\nAGAINST_UNMODIFIED: FAILS\n")
    passing = tmp_path / "develop-red-missing-1.out"
    passing.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::b\nAGAINST_UNMODIFIED: PASSES\n")
    other = tmp_path / "develop-red-missing-2.out"
    other.write_text("TEST_PATH: t.py\nTARGET_TEST: t.py::c\n" + verdict)

    code, out, err = run_cli(pin_target, [str(red), str(passing), str(other)], cwd=tmp_path)

    assert (code, out) == (0, "t.py::b\n"), err


def test_main_joins_a_bare_target_with_the_test_path_of_the_report_it_comes_from_5055(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: tests/test_step.py\nTARGET_TEST: test_a\nAGAINST_UNMODIFIED: FAILS\n")
    missing = tmp_path / "develop-red-missing.out"
    missing.write_text("TEST_PATH: tests/test_x.py\nTARGET_TEST: test_y\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red), str(missing)], cwd=tmp_path)

    assert (code, out) == (0, "tests/test_x.py::test_y\n"), err


def test_main_exits_2_printing_nothing_for_a_bare_target_with_no_test_path_5055(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TARGET_TEST: test_y\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert "TypeError" not in err and "TEST_PATH:" in err, err
