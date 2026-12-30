"""veri/metrics_pricing.py: the window edges `priced_turns` keeps."""
import datetime
import importlib

STAMP = "2026-11-06T12:00:00+00:00"
AT = datetime.datetime.fromisoformat(STAMP).timestamp()


def one_turn():
    usage = {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100,
             "cache_creation_input_tokens": 0}
    return [{"timestamp": STAMP, "message": {"id": "m1", "model": "claude-opus-5-5", "usage": usage}}]


def priced(since=None, until=None):
    return importlib.import_module("veri.metrics_pricing").priced_turns(one_turn(), since, until)[0]


def test_a_turn_exactly_at_since_is_counted_and_one_before_it_is_not():
    assert priced(since=AT) == 1
    assert priced(since=AT + 1) == 0


def test_a_turn_exactly_at_until_is_counted_and_one_after_it_is_not():
    assert priced(until=AT) == 1
    assert priced(until=AT - 1) == 0


def test_a_text_message_record_leaves_the_turns_cache_reads_and_dollars_unchanged_6067():
    price = importlib.import_module("veri.metrics_pricing").priced_turns
    denied = {"type": "system", "subtype": "permission_denied", "tool_name": "Bash", "message": "text"}
    assert price([denied, *one_turn(), denied]) == (1, 100, 0.00016)


def test_a_turn_of_an_unnamed_model_is_counted_with_its_cache_reads_and_adds_no_dollars_6623():
    price = importlib.import_module("veri.metrics_pricing").priced_turns
    usage = {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 100,
             "cache_creation_input_tokens": 0}
    rows = [{"message": {"id": "m1", "model": "claude-mystery-9", "usage": usage}},
            {"message": {"id": "m2", "model": "claude-opus-5-6", "usage": usage}}]
    turns, cache_read, dollars = price(rows)
    assert (turns, cache_read, round(dollars, 9)) == (2, 200, 0.00016)
