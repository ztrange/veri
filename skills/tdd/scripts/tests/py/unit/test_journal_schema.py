"""In-process cases for veri/journal_schema.py: what JOURNAL.md's table documents, and what writers pass."""
from pathlib import Path

from veri import journal_schema

TABLE = (
    "# Journal\n\nThe `prose-only` event is mentioned here but has no row.\n\n"
    "| Event | Keys | Meaning |\n|---|---|---|\n"
    "| `alpha` | `one`, `two` | Two keys. |\n"
    "| `beta` | — | No keys. |\n"
    "| `gamma` | `need`, `maybe`, `gone` | `maybe` is optional: present only sometimes. The `gone` key is absent otherwise. |\n"
)


def test_kinds_are_the_first_column_of_the_table_rows_only():
    assert journal_schema.kinds(TABLE) == {"alpha", "beta", "gamma"}


def test_fields_are_the_backticked_names_of_the_keys_column_in_order():
    assert journal_schema.fields(TABLE, "alpha") == ("one", "two")


def test_a_row_with_a_dash_documents_no_fields():
    assert journal_schema.fields(TABLE, "beta") == ()


def test_a_kind_without_a_row_has_no_documented_fields():
    assert journal_schema.fields(TABLE, "prose-only") is None


def test_a_key_the_meaning_calls_optional_or_absent_is_optional():
    assert journal_schema.optional(TABLE, "gamma") == {"maybe", "gone"}
    assert journal_schema.optional(TABLE, "alpha") == set()


def test_the_real_journal_documents_bail_with_its_optional_suites():
    text = (Path(journal_schema.__file__).resolve().parents[2] / "JOURNAL.md").read_text(encoding="utf-8")

    assert journal_schema.fields(text, "bail") == ("cause", "classification", "suites", "failed")
    assert journal_schema.optional(text, "bail") == {"classification", "suites", "failed"}
    assert "usage" in journal_schema.kinds(text)


def test_4741_the_real_journal_names_no_retired_bail_cause_or_event():
    text = (Path(journal_schema.__file__).resolve().parents[2] / "JOURNAL.md").read_text(encoding="utf-8")

    assert [name for name in ("repin-failed", "not-checked", "mutation-record-restored", "pin-retired")
            if name in text] == []


def test_5255_the_call_shapes_hold_only_the_run_place_writers():
    calls = journal_schema.CALLS
    assert ("event", "mark") not in calls and ("event", "append") not in calls
    assert ("event", "mark_at") in calls and ("event", "append_at") in calls


def test_6634_a_bare_mark_call_is_walked_inside_launch_gates_and_in_no_unlisted_module():
    source = '\nmark(role, env, "alpha", "one=1", f"two={two}")\n'

    assert journal_schema.writer_calls(source, "launch_gates") == [(2, "alpha", ["one", "two"])]
    assert journal_schema.writer_calls(source, "unlisted_module") == []
