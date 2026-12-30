"""In-process cases for veri/skill_edit_trace.py, the trace-answer reading of a skill-edit step."""
import importlib

import pytest


def test_an_id_first_traced_line_with_no_file_and_line_is_no_answer_naming_that_claim_unanswered_5086():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    misses = skill_edit_trace.trace_misses([("ON6", "x")], ["a"], "ON6 TRACED\nS1 NOT-CODE")[:2]

    assert misses == ([], ["ON6"])


def test_a_traced_line_whose_third_word_is_not_file_and_line_is_no_answer_naming_that_claim_unanswered_5086():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    misses = skill_edit_trace.trace_misses([("ON6", "x")], ["a"], "ON6 TRACED somewhere\nS1 NOT-CODE")[:2]

    assert misses == ([], ["ON6"])


@pytest.mark.parametrize("text, fence", [
    ("Run this:\n\n```\nx={}\n```\n\nThe CLI ignores it.", "``` x=4 ```"),
    ("Run this:\n```\nx={}\n```\nThe CLI ignores it.", "``` x=4 ```"),
    ("Run this:\n\n```\necho Done.\n\nx={}\n```\n\nThe CLI ignores it.", "``` echo Done. x=4 ```"),
    ("- Run this:\n\n  ```\n  x={}\n  ```\n\nThe CLI ignores it.", "``` x=4 ```"),
], ids=["blank-lines-around", "no-blank-lines", "blank-line-and-full-stop-inside", "indented-under-list-item"])
def test_a_change_only_inside_a_code_fence_returns_that_fence_alone_6616(text, fence):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == [fence]


def test_a_change_inside_a_list_indented_fence_holding_a_blank_line_and_a_full_stop_returns_that_fence_alone_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "- Run this:\n\n  ```\n  echo Done.\n\n  x={}\n  ```\n\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` echo Done. x=4 ```"]


def test_a_mid_line_mention_of_three_backticks_above_a_fence_leaves_a_change_inside_it_that_fence_alone_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Open a block with ``` on its own line.\n\n```\nx={}\n```\n\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_change_inside_a_four_backtick_fence_holding_a_three_backtick_fence_returns_the_outer_fence_whole_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n````\n```\nx={}\n```\n````\n\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["```` ``` x=4 ``` ````"]


def test_a_change_inside_a_fence_holding_three_backticks_within_a_line_returns_that_fence_alone_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = 'Run this:\n\n```\necho "```"\nx={}\n```\n\nThe CLI ignores it.'

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ['``` echo "```" x=4 ```']


def test_a_tilde_fence_holding_a_blank_line_with_no_blank_line_around_it_is_returned_alone_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n~~~\necho Done.\n\nx={}\n~~~\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["~~~ echo Done. x=4 ~~~"]


def test_a_change_inside_a_four_tilde_fence_holding_a_three_tilde_fence_returns_the_outer_fence_whole_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n~~~~\n~~~\nx={}\n~~~\n~~~~\n\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["~~~~ ~~~ x=4 ~~~ ~~~~"]


def test_changed_sentences_around_an_unchanged_fence_return_whole_and_in_order_without_the_unchanged_ones_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "The run reads the\n{} file. It stops.\n\n```\nx=2\n```\n\nThe CLI ignores it. The {}\nflag is dropped."

    changed = skill_edit_trace.changed_sentences(text.format("old", "old"), text.format("new", "new"))

    assert changed == ["The run reads the new file.", "The new flag is dropped."]


@pytest.mark.parametrize("block", [
    "## {} name",
    "Run it with the {} flag:",
    "- Pass the {} flag",
], ids=["heading", "lead-in-line", "list"])
def test_a_changed_block_with_no_full_stop_returns_without_the_unchanged_paragraph_after_it_6616(block):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = block + "\n\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format("Old"), text.format("New"))

    assert changed == [block.format("New")]


def test_re_wrapping_a_paragraphs_lines_with_no_blank_line_added_makes_no_sentence_changed_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    before = "The run reads the\nold file. It stops there. The CLI\nignores it."
    after = "The run\nreads the old file.\nIt stops\nthere. The CLI ignores\nit."

    changed = skill_edit_trace.changed_sentences(before, after)

    assert changed == []


def test_a_changed_fence_between_two_changed_paragraphs_returns_between_their_changed_sentences_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run the {} script:\n\n```\nx={}\n```\n\nThe {} flag is dropped."

    changed = skill_edit_trace.changed_sentences(text.format("old", 2, "old"), text.format("new", 4, "new"))

    assert changed == ["Run the new script:", "``` x=4 ```", "The new flag is dropped."]


@pytest.mark.parametrize("text", [
    "- ```\n  ls\n  ```\n\n```\nx={}\n```\nThe CLI ignores it.",
    "1. ```\n   ls\n   ```\n\n```\nx={}\n```\nThe CLI ignores it.",
], ids=["bullet-marker", "number-marker"])
def test_a_fence_opening_on_a_list_marker_line_leaves_a_change_inside_a_later_fence_that_fence_alone_6616(text):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


@pytest.mark.parametrize("text", [
    "* ```\n  ls\n  ```\n\n```\nx={}\n```\nThe CLI ignores it.",
    "+ ```\n  ls\n  ```\n\n```\nx={}\n```\nThe CLI ignores it.",
    "1) ```\n   ls\n   ```\n\n```\nx={}\n```\nThe CLI ignores it.",
    "- - ```\n    ls\n    ```\n\n```\nx={}\n```\nThe CLI ignores it.",
], ids=["star-marker", "plus-marker", "parenthesis-number-marker", "nested-bullet-markers"])
def test_a_fence_opening_on_any_other_list_marker_line_leaves_a_change_inside_a_later_fence_that_fence_alone_6616(text):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_blank_line_holding_only_spaces_or_tabs_splits_paragraphs_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "## {} name\n \t \nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format("Old"), text.format("New"))

    assert changed == ["## New name"]


def test_a_changed_sentence_ending_in_an_exclamation_or_question_mark_returns_without_the_one_after_it_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Never pass the {} flag! Is the {} file read? The CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format("old", "old"), text.format("new", "new"))

    assert changed == ["Never pass the new flag!", "Is the new file read?"]


def test_a_fence_added_at_the_start_of_a_unit_returns_that_fence_alone_with_no_empty_piece_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    changed = skill_edit_trace.changed_sentences("The CLI ignores it.", "```\nx=4\n```\n\nThe CLI ignores it.")

    assert changed == ["``` x=4 ```"]


def test_a_quoted_three_backtick_line_inside_an_unquoted_fence_does_not_close_it_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n```\n> ```\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` > ``` x=4 ```"]


def test_a_change_inside_a_blockquoted_fence_with_no_space_after_the_marker_returns_that_fence_alone_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n>```\n>x={}\n>```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert [sentence.replace(">", "").split() for sentence in changed] == [["```", "x=4", "```"]]


@pytest.mark.parametrize("closing, fence", [
    ("````", "``` x=4 ````"),
    ("```  ", "``` x=4 ```"),
], ids=["longer-than-the-opening", "ending-in-spaces"])
def test_a_longer_or_space_ended_closing_line_leaves_a_change_inside_its_fence_that_fence_alone_6616(closing, fence):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n```\nx={}\n" + closing + "\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == [fence]


def test_a_backtick_line_with_trailing_text_inside_a_fence_does_not_close_it_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n```\n```sh\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` ```sh x=4 ```"]


def test_a_backtick_line_going_on_with_tildes_inside_a_fence_does_not_close_it_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n```\n```~~~\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` ```~~~ x=4 ```"]


def test_a_line_starting_with_a_three_backtick_inline_code_span_opens_no_fence_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "``` x ``` is a span.\n\n```\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_fence_opening_on_a_multi_digit_list_marker_line_is_read_as_a_fence_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "10. ```\n    ls\n    ```\n\n```\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_fence_whose_opening_line_is_indented_with_a_tab_is_read_as_a_fence_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "- Run this:\n\n\t```\n\tx={}\n\t```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_fence_after_a_list_marker_followed_by_more_than_one_space_is_read_as_a_fence_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "-   ```\n    ls\n    ```\n\n```\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_fence_after_a_list_marker_followed_by_a_tab_is_read_as_a_fence_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "-\t```\n\tls\n\t```\n\n```\nx={}\n```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["``` x=4 ```"]


def test_a_changed_sentence_holding_a_full_stop_no_whitespace_follows_returns_whole_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "The CLI ignores it. Tag v1.2 holds the {} flag."

    changed = skill_edit_trace.changed_sentences(text.format("old"), text.format("new"))

    assert changed == ["Tag v1.2 holds the new flag."]


@pytest.mark.parametrize("marker", [">\t", ">  ", "> > "], ids=["tab", "two-spaces", "nested-quote"])
def test_a_change_inside_a_fence_behind_any_quote_marker_spacing_returns_that_fence_alone_6616(marker):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n{0}```\n{0}x={1}\n{0}```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(marker, 2), text.format(marker, 4))

    assert [sentence.replace(">", "").split() for sentence in changed] == [["```", "x=4", "```"]]


@pytest.mark.parametrize("lookalike, marker", [
    ("``", "```"),
    ("~~", "~~~"),
    ("-```", "```"),
], ids=["two-backticks", "two-tildes", "three-backticks-straight-after-a-dash"])
def test_a_line_only_looking_like_a_fence_opening_leaves_a_change_inside_a_later_fence_that_fence_alone_6616(
        lookalike, marker):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = lookalike + "\n\n" + marker + "\nx={}\n" + marker + "\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == [marker + " x=4 " + marker]


@pytest.mark.parametrize("opening, closing, fence", [
    ("~~~", "~~~~", "~~~ x=4 ~~~~"),
    ("```", "```\t", "``` x=4 ```"),
], ids=["more-tildes-than-the-opening", "ending-in-a-tab"])
def test_a_longer_tilde_or_tab_ended_closing_line_leaves_a_change_inside_its_fence_that_fence_alone_6616(
        opening, closing, fence):
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n" + opening + "\nx={}\n" + closing + "\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == [fence]


def test_a_tilde_line_going_on_with_backticks_inside_a_fence_does_not_close_it_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n~~~\n~~~```\nx={}\n~~~\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert changed == ["~~~ ~~~``` x=4 ~~~"]


def test_an_unquoted_three_backtick_line_inside_a_blockquoted_fence_does_not_close_it_6616():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")
    text = "Run this:\n\n> ```\n```\n> x={}\n> ```\nThe CLI ignores it."

    changed = skill_edit_trace.changed_sentences(text.format(2), text.format(4))

    assert [sentence.replace(">", "").split() for sentence in changed] == [["```", "```", "x=4", "```"]]


@pytest.mark.parametrize("line", [
    "S1 traced a:1",
    "TRACED S1 a:1",
    "  S1  traced  x",
    "S1",
    "",
], ids=["lower-case-claim-word", "already-verb-first", "spaced-out", "one-word", "empty"])
def test_a_line_whose_second_word_is_no_claim_word_is_returned_exactly_as_given_6632(line):
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised(line, ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == line


@pytest.mark.parametrize("line, turned", [
    ("LY-189 TRACED a:1", "TRACED LY-189 a:1"),
    ("S1a NOT-CODE", "NOT-CODE S1a"),
    ("S1   UNTRACED   no  code", "UNTRACED S1 no code"),
    ("s12 TRACED", "TRACED s12"),
    ("S٣ TRACED a:1", "TRACED S٣ a:1"),
], ids=["hyphenated-id", "letter-after-the-digit", "whitespace-runs", "two-digits", "non-ascii-last-digit"])
def test_a_line_whose_second_word_is_a_claim_word_has_its_first_two_words_swapped_6632(line, turned):
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised(line, ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == turned


@pytest.mark.parametrize("line", [
    "All  TRACED claims cite HEAD.",
    "1S TRACED a:1",
    "-S1 TRACED a:1",
    "É1 TRACED a:1",
    "S1- TRACED a:1",
    "S1-a TRACED a:1",
    "S1é TRACED a:1",
    "S_1 TRACED x",
    "S٣1 TRACED a:1",
    "S² TRACED a:1",
], ids=["no-digit", "digit-first", "hyphen-first", "non-ascii-letter-first", "hyphen-after-the-digit",
        "hyphen-and-letter-after-the-digit", "non-ascii-letter-after-the-digit", "underscore-before-the-digit",
        "non-ascii-digit-before-the-last", "superscript-two"])
def test_a_line_whose_first_word_is_no_claim_id_is_returned_exactly_as_given_6632(line):
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised(line, ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == line


def test_the_claim_words_the_caller_passes_decide_which_line_is_turned_6632():
    claim_line = importlib.import_module("veri.claim_line")

    normalised = [claim_line.normalised(line, ("HELD",)) for line in ("S1 HELD a:1", "S1 TRACED a:1")]

    assert normalised == ["HELD S1 a:1", "S1 TRACED a:1"]


def test_a_claim_id_with_lowercase_letters_before_its_last_digit_is_turned_6632():
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised("Ab1 TRACED a:1", ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == "TRACED Ab1 a:1"


def test_a_claim_id_with_uppercase_letters_after_its_last_digit_is_turned_6632():
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised("S1A TRACED a:1", ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == "TRACED S1A a:1"


def test_a_claim_id_with_more_than_one_letter_after_its_last_digit_is_turned_6632():
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised("S1ab TRACED a:1", ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == "TRACED S1ab a:1"


def test_a_claim_id_starting_with_a_digit_is_not_turned_6632():
    claim_line = importlib.import_module("veri.claim_line")

    normalised = claim_line.normalised("1S1 TRACED a:1", ("TRACED", "UNTRACED", "NOT-CODE"))

    assert normalised == "1S1 TRACED a:1"


def test_an_id_first_line_of_a_trace_answer_is_returned_as_written_beside_its_verb_first_form_6632():
    skill_edit_trace = importlib.import_module("veri.skill_edit_trace")

    answer = skill_edit_trace.trace_answer("S1   TRACED   a:1")

    assert answer == [("S1   TRACED   a:1", "TRACED S1 a:1")]
