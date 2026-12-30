"""The report's pricing: what a turn's usage and a transcript's turns cost."""
import collections
import datetime

from prices import PRICES, cache_write_tokens, family

TURN_RATES = {"input_tokens": "input", "output_tokens": "output",
              "cache_read_input_tokens": "cache_read"}


def usage_dollars(usage, prices):
    return (sum((usage.get(key) or 0) * prices[rate] / 1e6 for key, rate in TURN_RATES.items())
            + sum(tokens * prices[rate] / 1e6 for rate, tokens in cache_write_tokens(usage).items()))


def priced_turns(rows, since=None, until=None):
    turns, cache_read, dollars = 0, 0, 0.0
    seen = set()
    any_rate = collections.defaultdict(lambda: 1.0)
    for row in rows:
        message = row.get("message")
        usage = message.get("usage") if isinstance(message, dict) else None
        if not usage:
            continue
        stamp = row.get("timestamp")
        if stamp:
            moment = datetime.datetime.fromisoformat(stamp).timestamp()
            if (since is not None and moment < since) or (until is not None and moment > until):
                continue
        if message.get("id") is not None:
            if message["id"] in seen:
                continue
            seen.add(message["id"])
        model_family = family(message["model"])
        turns += 1
        cache_read += usage["cache_read_input_tokens"]
        if not model_family:
            if usage_dollars(usage, any_rate):
                dollars = None
        elif dollars is not None:
            dollars += usage_dollars(usage, PRICES[model_family])
    return turns, cache_read, dollars
