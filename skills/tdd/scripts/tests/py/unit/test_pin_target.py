"""pin-target.sh: the verify-pin target is the step's own red report's TARGET_TEST."""
import importlib

import pytest


@pytest.fixture
def pin_target():
    return importlib.import_module("veri.pin_target")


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


def test_main_exits_2_printing_nothing_for_a_bare_target_with_no_test_path_5055(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TARGET_TEST: test_y\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert "TypeError" not in err and "TEST_PATH:" in err, err


def test_main_exits_2_with_the_one_report_usage_given_a_second_report_5344(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TARGET_TEST: t.py::test_x\nAGAINST_UNMODIFIED: PASSES\n")
    second = tmp_path / "second.out"
    second.write_text("TARGET_TEST: t.py::test_y\nAGAINST_UNMODIFIED: PASSES\n")

    code, out, err = run_cli(pin_target, [str(red), str(second)], cwd=tmp_path)

    assert (code, out) == (2, ""), err
    assert "usage: pin-target.sh <step-red-report>\n" == err, err


def test_main_prints_a_fails_reports_bare_target_joined_to_its_test_path_5344(
        tmp_path, run_cli, pin_target):
    red = tmp_path / "develop-red.out"
    red.write_text("TEST_PATH: t.py\nTARGET_TEST: test_x\nAGAINST_UNMODIFIED: FAILS\n")

    code, out, err = run_cli(pin_target, [str(red)], cwd=tmp_path)

    assert (code, out) == (0, "t.py::test_x\n"), err
