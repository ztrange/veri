# Plan for #6067 — restart-conductor.sh dies on a log record whose message is text, so a stopped run is never relaunched

- [x] `growth.growth` over records with a text-`message` record placed before, between and after records that carry usage returns the same figure as without it, and `None` when it is the only record ⟦criterion 1⟧ ⟂ refactor pending
- [ ] `metrics_pricing.priced_turns` over rows with a text-`message` record returns the same turns, cache reads and dollars as without it ⟦criterion 2⟧
