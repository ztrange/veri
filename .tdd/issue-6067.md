# Plan for #6067 — restart-conductor.sh dies on a log record whose message is text, so a stopped run is never relaunched

- [x] `growth.growth` over records with a text-`message` record placed before, between and after records that carry usage returns the same figure as without it, and `None` when it is the only record ⟦criterion 1⟧
- [x] `metrics_pricing.priced_turns` over rows with a text-`message` record returns the same turns, cache reads and dollars as without it ⟦criterion 2⟧
- [ ] fix the implementation-coupled case skills/tdd/scripts/tests/py/unit/test_metrics_pricing.py::test_a_text_message_record_leaves_the_turns_cache_reads_and_dollars_unchanged_6067: the expected value is `price(one_turn())`, computed by the code under test instead of written out as literal turns, cache reads and dollars; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧
