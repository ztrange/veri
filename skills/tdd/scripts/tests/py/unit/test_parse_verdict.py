"""In-process cases for veri/parse_verdict.py, the module parse-verdict.sh is a shim over."""
import importlib
import io
import sys

import pytest

NO_VERDICT_TEXT = "I could not make up my mind about this test."


@pytest.fixture
def parse_verdict():
    return importlib.import_module("veri.parse_verdict")


def test_main_returns_0_for_pass_and_1_for_reject_printing_the_reason(monkeypatch, capsys, parse_verdict):
    results = []
    for verdict in ("PASS", "REJECT"):
        monkeypatch.setattr(sys, "stdin", io.StringIO(f"VERDICT: {verdict}\nREASON: the step is pinned"))
        code = parse_verdict.main([])
        results.append((code, *capsys.readouterr()))

    assert results == [(0, "the step is pinned\n", ""), (1, "the step is pinned\n", "")]


def test_main_reads_the_last_indented_verdict_line_in_any_case_past_new_step_lines(monkeypatch, capsys, parse_verdict):
    inputs = {
        "last verdict wins": "My first instinct was VERDICT: PASS but on reflection:\nVERDICT: REJECT\nREASON: The failure is an ImportError from a typo, not the missing behavior.",
        "case insensitive": "verdict: pass\nreason: Genuine pass — target test and full suite are green.",
        "indented verdict line": "   VERDICT: PASS\n   REASON: All good.",
        "new_step plain": "I read the diff against the base sha.\nVERDICT: PASS\nREASON: The transform is behaviour-preserving and the suite is green.",
        "new_step proposing": "I read the diff against the base sha.\nNEW_STEP: slugify returns an empty string for input that is all separators\nVERDICT: PASS\nREASON: The transform is behaviour-preserving and the suite is green.",
    }
    results = {}
    for name, text in inputs.items():
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))
        code = parse_verdict.main([])
        results[name] = (code, capsys.readouterr().out)

    assert results == {
        "last verdict wins": (1, "The failure is an ImportError from a typo, not the missing behavior.\n"),
        "case insensitive": (0, "Genuine pass — target test and full suite are green.\n"),
        "indented verdict line": (0, "All good.\n"),
        "new_step plain": (0, "The transform is behaviour-preserving and the suite is green.\n"),
        "new_step proposing": (0, "The transform is behaviour-preserving and the suite is green.\n"),
    }


def test_main_reads_a_multiline_or_inline_reason_and_drops_a_closing_fence(monkeypatch, capsys, parse_verdict):
    inputs = {
        "multiline reason": "VERDICT: REJECT\nREASON: Two problems:\n- the test is over-coupled to the implementation\n- it is also far too complex for one criterion",
        "reason inline after verdict": "VERDICT: REJECT — the test never actually runs the code under test",
        "fenced verdict block": "I ran the test myself.\n```\nVERDICT: REJECT\nREASON: The test asserts a constant and never calls slugify().\n```",
        "multiline reason then fence": "VERDICT: REJECT\nREASON: Two problems:\n- vacuous assertion\n- no call to the function\n```",
    }
    results = {}
    for name, text in inputs.items():
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))
        code = parse_verdict.main([])
        results[name] = (code, capsys.readouterr().out)

    assert results == {
        "multiline reason": (1, "Two problems:\n- the test is over-coupled to the implementation\n- it is also far too complex for one criterion\n"),
        "reason inline after verdict": (1, "the test never actually runs the code under test\n"),
        "fenced verdict block": (1, "The test asserts a constant and never calls slugify().\n"),
        "multiline reason then fence": (1, "Two problems:\n- vacuous assertion\n- no call to the function\n"),
    }


def test_main_reads_only_a_line_starting_with_a_whitespace_delimited_verdict(monkeypatch, capsys, parse_verdict):
    inputs = {
        "empty stdin": ([], ""),
        "last line without newline": ([], "VERDICT: REJECT\nREASON: no newline at the end"),
        "pass alone": ([], "VERDICT: PASS"),
        "verdict mid-line": ([], "the answer is VERDICT: PASS"),
        "word with a full stop": ([], "VERDICT: PASS."),
        "word joined to a dash": ([], "VERDICT: PASS—reason"),
        "bare verdict": ([], "VERDICT:"),
    }
    results = {}
    for name, (argv, text) in inputs.items():
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))
        code = parse_verdict.main(argv)
        results[name] = (code, *capsys.readouterr())

    no_verdict = "parse-verdict: no VERDICT: line found\n"
    assert results == {
        "empty stdin": (2, "", no_verdict),
        "last line without newline": (1, "no newline at the end\n", ""),
        "pass alone": (0, "\n", ""),
        "verdict mid-line": (2, "", no_verdict),
        "word with a full stop": (2, "", "parse-verdict: unrecognised verdict word 'PASS.'\n"),
        "word joined to a dash": (2, "", "parse-verdict: unrecognised verdict word 'PASS—REASON'\n"),
        "bare verdict": (2, "", "parse-verdict: unrecognised verdict word ''\n"),
    }


def test_an_unexpected_argument_is_refused_naming_it_with_the_usage_exit_2_and_stdin_unread(monkeypatch, capsys, parse_verdict):
    monkeypatch.setattr(sys, "stdin", io.StringIO("VERDICT: PASS\nREASON: ok\n"))

    code = parse_verdict.main(["extra", "args"])

    assert (code, *capsys.readouterr()) == (
        2, "", f"parse-verdict.sh: unexpected argument 'extra'\n{parse_verdict.USAGE}\n")


def test_main_strips_reason_labels_inline_separators_and_one_closing_fence_with_ascii_whitespace_only(monkeypatch, capsys, parse_verdict):
    inputs = {
        "reason label stripped from the first line only": "VERDICT: REJECT\nREASON: first\nREASON: second",
        "lowercase indented reason label": "VERDICT: PASS\n  reason: ok",
        "following lines beat the inline text": "VERDICT: REJECT — inline\nfollowing",
        "inline used when following lines are blank": "VERDICT: REJECT — inline\n   \n\t",
        "inline used after an empty reason label": "VERDICT: REJECT : inline\nREASON:   ",
        "each separator stripped once in order": "VERDICT: REJECT —–-: x",
        "colon before dash strips only the colon": "VERDICT: REJECT :- x",
        "em dash stripped at most once": "VERDICT: REJECT ——x",
        "hyphen stripped at most once": "VERDICT: REJECT - -x",
        "only the last fence dropped": "VERDICT: REJECT\nREASON: a\n```\nb\n~~~",
        "two closing fences drop one": "VERDICT: REJECT\nREASON: a\n```\n  ```  ",
        "fence with text kept": "VERDICT: PASS\nREASON: a\n``` x",
        "no-break space not trimmed": "VERDICT: PASS\nREASON:  kept ",
        "file separator not trimmed": "VERDICT: PASS\nREASON: \x1ckept\x1c",
        "long s not upper-cased": "VERDICT: paſs",
    }
    results = {}
    for name, text in inputs.items():
        monkeypatch.setattr(sys, "stdin", io.StringIO(text))
        code = parse_verdict.main([])
        results[name] = (code, *capsys.readouterr())

    assert results == {
        "reason label stripped from the first line only": (1, "first\nREASON: second\n", ""),
        "lowercase indented reason label": (0, "ok\n", ""),
        "following lines beat the inline text": (1, "following\n", ""),
        "inline used when following lines are blank": (1, "inline\n", ""),
        "inline used after an empty reason label": (1, "inline\n", ""),
        "each separator stripped once in order": (1, "x\n", ""),
        "colon before dash strips only the colon": (1, "- x\n", ""),
        "em dash stripped at most once": (1, "—x\n", ""),
        "hyphen stripped at most once": (1, "-x\n", ""),
        "only the last fence dropped": (1, "a\n```\nb\n", ""),
        "two closing fences drop one": (1, "a\n```\n", ""),
        "fence with text kept": (0, "a\n``` x\n", ""),
        "no-break space not trimmed": (0, " kept \n", ""),
        "file separator not trimmed": (0, "\x1ckept\x1c\n", ""),
        "long s not upper-cased": (2, "", "parse-verdict: unrecognised verdict word 'PAſS'\n"),
    }


def test_a_pass_verdict_after_free_form_reasoning_exits_0_printing_its_reason_line(run_cli, parse_verdict):
    text = ("I ran the test and it failed as expected.\n"
            "VERDICT: PASS\n"
            "REASON: The test fails because slugify is undefined, which is the missing behavior.")

    assert run_cli(parse_verdict, [], stdin=text) == (
        0, "The test fails because slugify is undefined, which is the missing behavior.\n", "")


def test_a_reject_verdict_exits_1_printing_its_reason_line(run_cli, parse_verdict):
    text = ("VERDICT: REJECT\n"
            "REASON: The test asserts on an internal helper, not observable behavior.")

    assert run_cli(parse_verdict, [], stdin=text) == (
        1, "The test asserts on an internal helper, not observable behavior.\n", "")


def test_output_with_no_verdict_line_exits_2_with_nothing_on_stdout(run_cli, parse_verdict):
    code, out, _ = run_cli(parse_verdict, [], stdin=NO_VERDICT_TEXT)

    assert (code, out) == (2, "")


def test_output_with_no_verdict_line_names_the_missing_line_on_stderr(run_cli, parse_verdict):
    result = run_cli(parse_verdict, [], stdin=NO_VERDICT_TEXT)

    assert result == (2, "", "parse-verdict: no VERDICT: line found\n")


def test_issue_2797_a_reason_line_before_the_reject_verdict_with_nothing_after_it_is_printed(run_cli, parse_verdict):
    text = ("REASON: the test pins the wrong boundary.\n"
            "VERDICT: REJECT")

    assert run_cli(parse_verdict, [], stdin=text) == (1, "the test pins the wrong boundary.\n", "")


def test_issue_2797_a_reason_after_the_verdict_is_printed_with_the_missing_test_line_before_it(run_cli, parse_verdict):
    text = ("MISSING_TEST: slugify rejects an empty string\n"
            "VERDICT: REJECT\n"
            "nothing pins the empty input.\n")

    assert run_cli(parse_verdict, [], stdin=text) == (
        1, "MISSING_TEST: slugify rejects an empty string\nnothing pins the empty input.\n", "")


def test_issue_2797_a_missing_test_line_before_the_reject_verdict_with_no_reason_is_printed_intact(run_cli, parse_verdict):
    text = ("MISSING_TEST: slugify rejects an empty string\n"
            "VERDICT: REJECT")

    assert run_cli(parse_verdict, [], stdin=text) == (1, "MISSING_TEST: slugify rejects an empty string\n", "")


def test_issue_2846_a_multiline_reason_before_the_reject_verdict_is_printed_whole_without_the_text_before_it(run_cli, parse_verdict):
    text = ("I read the diff first and thought about it.\n"
            "REASON: the step adds code no test requires:\n"
            "- remove the cache helper\n"
            "- remove the retry flag\n"
            "VERDICT: REJECT")

    assert run_cli(parse_verdict, [], stdin=text) == (
        1,
        "the step adds code no test requires:\n- remove the cache helper\n- remove the retry flag\n",
        "",
    )


def test_issue_2846_a_missing_test_line_before_a_multiline_reason_and_reject_verdict_is_printed_intact_then_the_whole_block(run_cli, parse_verdict):
    text = ("MISSING_TEST: slugify rejects an empty string\n"
            "REASON: the step adds code no test requires:\n"
            "- remove the cache helper\n"
            "- remove the retry flag\n"
            "VERDICT: REJECT")

    assert run_cli(parse_verdict, [], stdin=text) == (
        1,
        "MISSING_TEST: slugify rejects an empty string\n"
        "the step adds code no test requires:\n- remove the cache helper\n- remove the retry flag\n",
        "",
    )


def test_issue_2846_a_flags_line_between_a_multiline_reason_and_the_reject_verdict_is_not_printed_but_the_other_block_lines_are(run_cli, parse_verdict):
    text = ("REASON: the step adds code no test requires:\n"
            "- remove the cache helper\n"
            "FLAGS: slow\n"
            "- remove the retry flag\n"
            "VERDICT: REJECT")

    assert run_cli(parse_verdict, [], stdin=text) == (
        1,
        "the step adds code no test requires:\n- remove the cache helper\n- remove the retry flag\n",
        "",
    )


def test_issue_2846_a_multiline_reason_before_the_reject_verdict_with_reason_text_after_it_prints_only_the_text_after(run_cli, parse_verdict):
    text = ("REASON: the step adds code no test requires:\n"
            "- remove the cache helper\n"
            "- remove the retry flag\n"
            "VERDICT: REJECT\n"
            "remove the cache helper only")

    assert run_cli(parse_verdict, [], stdin=text) == (1, "remove the cache helper only\n", "")


def test_verdict_answers_code_reason_and_empty_err_for_pass_and_reject_without_printing(capsys, parse_verdict):
    results = [parse_verdict.verdict(f"VERDICT: {word}\nREASON: the step is pinned") for word in ("PASS", "REJECT")]

    assert results == [(0, "the step is pinned", ""), (1, "the step is pinned", "")]
    assert capsys.readouterr() == ("", "")


def test_verdict_answers_code_2_with_the_stderr_line_as_text_when_no_verdict_line_or_word_is_unknown(capsys, parse_verdict):
    assert parse_verdict.verdict(NO_VERDICT_TEXT) == (2, "", "parse-verdict: no VERDICT: line found\n")
    assert parse_verdict.verdict("VERDICT: MAYBE\n") == (2, "", "parse-verdict: unrecognised verdict word 'MAYBE'\n")
    assert capsys.readouterr() == ("", "")


def test_issue_4885_a_test_text_line_before_a_reason_after_the_verdict_is_printed_with_it(run_cli, parse_verdict):
    text = ("TEST_TEXT: tests/test_slug.py:12\n"
            "VERDICT: REJECT\n"
            "the comment explains the implementation.\n")

    code, out, err = run_cli(parse_verdict, [], stdin=text)

    assert (code, err) == (1, "")
    assert out.splitlines() == ["TEST_TEXT: tests/test_slug.py:12", "the comment explains the implementation."]


def test_issue_4885_a_test_text_line_before_the_reason_block_is_printed_with_it(run_cli, parse_verdict):
    text = ("TEST_TEXT: tests/test_slug.py:12\n"
            "REASON: the comment explains the implementation.\n"
            "VERDICT: REJECT")

    code, out, err = run_cli(parse_verdict, [], stdin=text)

    assert (code, err) == (1, "")
    assert out.splitlines() == ["TEST_TEXT: tests/test_slug.py:12", "the comment explains the implementation."]


def test_issue_5346_an_unpinned_line_before_the_reject_verdict_is_kept_with_the_reason_after_it(run_cli, parse_verdict):
    text = ("UNPINNED: slugify rejects an empty string\n"
            "VERDICT: REJECT\n"
            "nothing pins the empty input.\n")

    assert run_cli(parse_verdict, [], stdin=text) == (
        1, "UNPINNED: slugify rejects an empty string\nnothing pins the empty input.\n", "")


def test_issue_5346_an_unpinned_line_before_the_reject_verdict_is_the_reason_when_nothing_follows_and_no_reason_line_precedes(run_cli, parse_verdict):
    text = ("UNPINNED: slugify rejects an empty string\n"
            "VERDICT: REJECT\n")

    assert run_cli(parse_verdict, [], stdin=text) == (1, "UNPINNED: slugify rejects an empty string\n", "")


@pytest.mark.parametrize("finding", ["1. MOVED_GAP: a.py | mesh | an empty train raises",
                                     "2) UNPINNED: slugify rejects an empty string"])
def test_issue_6593_a_numbered_branch_finding_before_the_verdict_line_is_kept_in_the_reason(parse_verdict, finding):
    text = f"{finding}\nVERDICT: PASS\nthe branch is clean.\n"

    assert parse_verdict.branch_verdict(text) == (0, f"{finding}\nthe branch is clean.", "")


def test_issue_6593_a_branch_finding_with_a_multi_digit_list_number_is_kept_as_the_plain_line_is(parse_verdict):
    findings = "10. MOVED_GAP: a.py | mesh | an empty train raises\n10) UNPINNED: slugify rejects an empty string"
    text = f"{findings}\nVERDICT: PASS\nthe branch is clean.\n"

    assert parse_verdict.branch_verdict(text) == (0, f"{findings}\nthe branch is clean.", "")


@pytest.mark.parametrize("prefix", ["", "unchecked", "  ", "- ", "* ", "1. ", "2) ", "`"],
                         ids=["plain", "other-case", "leading-space", "dash", "star", "dot-number", "paren-number", "backtick"])
def test_issue_6655_an_unchecked_line_before_the_verdict_is_kept_with_the_plain_reason_after_it(parse_verdict, prefix):
    line = ("unchecked:" if prefix == "unchecked" else f"{prefix}UNCHECKED:") + " slugify rejects an empty string"
    kept = f"{line.lstrip()}\nthe branch is clean."

    answers = [parse_verdict.branch_verdict(f"{line}\nVERDICT: {word}\nthe branch is clean.\n")
               for word in ("PASS", "REJECT")]

    assert answers == [(0, kept, ""), (1, kept, "")]


@pytest.mark.parametrize("reviewed", ["REASON: criterion 2 is not met\nVERDICT: REJECT",
                                      "VERDICT: REJECT — criterion 2 is not met"],
                         ids=["reason-block-before", "reason-on-the-verdict-line"])
def test_issue_6655_a_reject_reason_is_kept_when_only_unchecked_lines_follow_the_verdict_line(parse_verdict, reviewed):
    unchecked = "UNCHECKED: slugify rejects an empty string\n- UNCHECKED: slugify trims dashes"

    answer = parse_verdict.branch_verdict(f"{reviewed}\n{unchecked}\n")

    assert answer == (1, f"criterion 2 is not met\n{unchecked}", "")
