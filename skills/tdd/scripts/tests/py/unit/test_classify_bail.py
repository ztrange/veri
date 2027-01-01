"""In-process cases for veri/classify_bail.py, the module classify-bail.sh is a shim over."""
import importlib
import io
import os
import sys

import pytest

USAGE = "usage: classify-bail.sh <cause>\n"


@pytest.fixture
def classify_bail():
    return importlib.import_module("veri.classify_bail")


def test_main_prints_the_category_of_a_known_cause_and_refuses_an_unknown_or_missing_one_with_2(capsys, classify_bail):
    results = {}
    for name, argv in {"ci-timeout": ["ci-timeout"], "ci-red": ["ci-red"], "bogus": ["bogus"], "none": []}.items():
        code = classify_bail.main(argv)
        results[name] = (code, *capsys.readouterr())

    assert results == {
        "ci-timeout": (0, "system\n", ""),
        "ci-red": (0, "process\n", ""),
        "bogus": (2, "", "classify-bail: unknown cause: bogus\n" + USAGE),
        "none": (2, "", "classify-bail: unknown cause: \n" + USAGE),
    }


SYSTEM_CAUSES = ("killed-stuck", "no-verdict", "reconcile-failed", "ci-timeout", "ci-conflict")
PROCESS_CAUSES = ("revise-exhausted", "untestable-criterion", "rebase-unresolved",
                  "uncovered", "ci-red", "suite-red")


def test_main_classifies_every_known_cause_as_system_or_process_with_0(capsys, classify_bail):
    results = {}
    for cause in SYSTEM_CAUSES + PROCESS_CAUSES:
        code = classify_bail.main([cause])
        results[cause] = (code, capsys.readouterr().out.split("\n")[0])

    assert results == {
        **{cause: (0, "system") for cause in SYSTEM_CAUSES},
        **{cause: (0, "process") for cause in PROCESS_CAUSES},
    }


def test_main_classifies_step_add_refused_as_system_with_0_1379(capsys, classify_bail):
    code = classify_bail.main(["step-add-refused"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_needs_user_as_process_with_0_1866(capsys, classify_bail):
    code = classify_bail.main(["needs-user"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_refuses_stop_and_budget_words_with_2(capsys, classify_bail):
    results = {}
    for cause in ("stopped", "stop", "at-ledger", "at-leaf", "now", "step-over-budget", "over-budget", "wat"):
        code = classify_bail.main([cause])
        results[cause] = (code, capsys.readouterr().out)

    assert results == {cause: (2, "") for cause in results}


def test_main_refuses_the_retired_unpinnable_missing_cause_as_unknown_with_2(capsys, classify_bail):
    retired = "-".join(["unpinnable", "missing"])

    code = classify_bail.main([retired])

    assert (code, *capsys.readouterr()) == (2, "", "classify-bail: unknown cause: " + retired + "\n" + USAGE)


def test_main_keeps_the_bash_quirks_exact_case_first_argument_only_no_option_marker_and_empty_is_missing(capsys, classify_bail):
    results = {}
    for name, argv in {"upper": ["KILLED-STUCK"], "leading space": [" killed-stuck"],
                       "extra args": ["killed-stuck", "extra", "args"], "dashdash": ["--", "killed-stuck"],
                       "empty": [""], "none": []}.items():
        code = classify_bail.main(argv)
        results[name] = (code, *capsys.readouterr())

    assert results == {
        "upper": (2, "", "classify-bail: unknown cause: KILLED-STUCK\n" + USAGE),
        "leading space": (2, "", "classify-bail: unknown cause:  killed-stuck\n" + USAGE),
        "extra args": (0, "system\n", ""),
        "dashdash": (2, "", "classify-bail: unknown cause: --\n" + USAGE),
        "empty": results["none"],
        "none": (2, "", "classify-bail: unknown cause: \n" + USAGE),
    }


def test_main_echoes_an_unknown_cause_back_byte_for_byte_on_stderr_newline_and_non_utf8_byte_kept(monkeypatch, capsys, classify_bail):
    results = {}
    for name, cause in {"newline": b"line one\nline two", "0xff": b"bad\xffbyte"}.items():
        stderr = io.BytesIO()
        monkeypatch.setattr(sys, "stderr", io.TextIOWrapper(stderr, encoding="utf-8", errors="backslashreplace",
                                                            write_through=True))
        code = classify_bail.main([os.fsdecode(cause)])
        sys.stderr.flush()
        results[name] = (code, capsys.readouterr().out, stderr.getvalue())

    assert results == {
        "newline": (2, "", b"classify-bail: unknown cause: line one\nline two\n" + USAGE.encode()),
        "0xff": (2, "", b"classify-bail: unknown cause: bad\xffbyte\n" + USAGE.encode()),
    }


def test_main_raises_rather_than_returning_0_when_stdout_is_closed(monkeypatch, classify_bail):
    monkeypatch.setattr(sys, "stdout", None)

    with pytest.raises(AttributeError):
        classify_bail.main(["killed-stuck"])


def test_main_classifies_rebased_tip_red_as_a_process_failure_with_0(capsys, classify_bail):
    code = classify_bail.main(["rebased-tip-red"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_unreplaced_cases_as_a_process_failure_with_0_1521(capsys, classify_bail):
    code = classify_bail.main(["unreplaced-cases"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_report_missing_as_a_system_failure_with_0_1300(capsys, classify_bail):
    code = classify_bail.main(["report-missing"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_replaces_report_failed_as_a_system_failure_with_0_1625(capsys, classify_bail):
    code = classify_bail.main(["replaces-report-failed"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_step_added_off_route_as_a_process_failure_with_0_2130(capsys, classify_bail):
    code = classify_bail.main(["step-added-off-route"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_fixture_owed_as_a_process_failure_with_0_2172(capsys, classify_bail):
    code = classify_bail.main(["fixture-owed"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_criterion_unreadable_as_system_with_0_2222(capsys, classify_bail):
    code = classify_bail.main(["criterion-unreadable"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_refuses_red_baseline_with_2_and_prints_nothing_to_stdout_2205(capsys, classify_bail):
    code = classify_bail.main(["red-baseline"])

    assert (code, capsys.readouterr().out) == (2, "")


def test_main_classifies_setup_failed_as_a_system_failure_with_0_2231(capsys, classify_bail):
    code = classify_bail.main(["setup-failed"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_killed_external_as_a_system_failure_on_its_own_line_with_0_2427(capsys, classify_bail):
    code = classify_bail.main(["killed-external"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_preflight_refused_as_system_with_0_2481(capsys, classify_bail):
    code = classify_bail.main(["preflight-refused"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_missing_reroutes_exhausted_as_a_process_failure_with_0_2573(capsys, classify_bail):
    code = classify_bail.main(["missing-reroutes-exhausted"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_pr_ready_failed_as_a_system_failure_with_0_2581(capsys, classify_bail):
    code = classify_bail.main(["pr-ready-failed"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_revise_impossible_as_a_process_failure_with_0_2617(capsys, classify_bail):
    code = classify_bail.main(["revise-impossible"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_repair_reroutes_exhausted_as_a_process_failure_with_0_3292(capsys, classify_bail):
    code = classify_bail.main(["repair-reroutes-exhausted"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_refuses_repin_failed_as_an_unknown_cause_with_2_4741(capsys, classify_bail):
    code = classify_bail.main(["repin-failed"])

    assert (code, *capsys.readouterr()) == (2, "", "classify-bail: unknown cause: repin-failed\n" + USAGE)


def test_main_classifies_skill_edit_refused_as_a_process_failure_with_0_3584(capsys, classify_bail):
    code = classify_bail.main(["skill-edit-refused"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_rerecord_failed_as_system_with_0_4005(capsys, classify_bail):
    code = classify_bail.main(["rerecord-failed"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_a_legacy_run_s_no_seam_and_surround_owed_bails_as_process_with_0_4106(capsys, classify_bail):
    results = {}
    for cause in ("no-seam", "surround-owed"):
        code = classify_bail.main([cause])
        results[cause] = (code, *capsys.readouterr())

    assert results == {"no-seam": (0, "process\n", ""), "surround-owed": (0, "process\n", "")}


def test_main_classifies_unwired_as_a_process_failure_with_0_4121(capsys, classify_bail):
    code = classify_bail.main(["unwired"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_main_classifies_a_legacy_step_s_surround_short_bail_as_process_with_0_4108(capsys, classify_bail):
    code = classify_bail.main(["surround-short"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_4472_main_classifies_branch_rejected_as_a_process_failure_with_0(capsys, classify_bail):
    code = classify_bail.main(["branch-rejected"])

    assert (code, *capsys.readouterr()) == (0, "process\n", "")


def test_4719_main_classifies_go_red_probe_unresolvable_as_a_system_failure_with_0(capsys, classify_bail):
    code = classify_bail.main(["go-red-probe-unresolvable"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_4759_main_classifies_row_untraced_as_a_process_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["row-untraced"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "row-untraced")) == (
        (0, "process\n", ""), True)


def test_4953_main_classifies_step_add_declined_as_a_process_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["step-add-declined"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "step-add-declined")) == (
        (0, "process\n", ""), True)


def test_4929_main_classifies_route_unresolved_as_a_system_failure_with_0(capsys, classify_bail):
    code = classify_bail.main(["route-unresolved"])

    assert (code, *capsys.readouterr()) == (0, "system\n", "")


def test_main_classifies_verify_timeout_as_process_and_no_verdict_as_system_with_0_5149(capsys, classify_bail):
    results = {}
    for cause in ("verify-timeout", "no-verdict"):
        code = classify_bail.main([cause])
        results[cause] = (code, *capsys.readouterr())

    assert results == {
        "verify-timeout": (0, "process\n", ""),
        "no-verdict": (0, "system\n", ""),
    }


def test_5212_main_classifies_near_duplicates_failed_as_a_system_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["near-duplicates-failed"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "near-duplicates-failed")) == (
        (0, "system\n", ""), True)


def test_5439_main_classifies_grader_safeguard_stop_as_a_process_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["grader-safeguard-stop"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "grader-safeguard-stop")) == (
        (0, "process\n", ""), True)


def test_5382_main_classifies_criterion_already_met_as_a_process_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["criterion-already-met"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "criterion-already-met")) == (
        (0, "process\n", ""), True)


def test_6324_main_classifies_replacement_unproven_as_a_process_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["replacement-unproven"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "replacement-unproven")) == (
        (0, "process\n", ""), True)


def test_6766_main_classifies_file_too_long_as_a_process_failure_and_a_bail_event_accepts_it(capsys, classify_bail):
    from veri import event_table

    code = classify_bail.main(["file-too-long"])

    assert ((code, *capsys.readouterr()), event_table.valid("bail", "cause", "file-too-long")) == (
        (0, "process\n", ""), True)
