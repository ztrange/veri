# Plan for #5236 — run-done.sh exits 2 after a vish fallback handback: no done event, so no ✅ Done comment

- [x] With neither a `done` event nor a `vish-handback outcome=pr-ready` one — a `vish-handback outcome=parked` event alone in the journal — `comment.sh <n> done` still exits 2 and posts nothing; a small unit case in `skills/tdd/scripts/tests/py/unit/test_comment.py` ⟦criterion 2⟧
- [x] With only a `vish-handback outcome=pr-ready pr=<url>` event in `.tdd/events.jsonl` and no `done` event, `comment.sh <n> done` exits 0 and posts `### ✅ Done — <url>`, taking the url from the handback's `pr` key (so `run-done.sh <n>`, which exits as `comment.sh <n> done` does, exits 0); a small unit case in `skills/tdd/scripts/tests/py/unit/test_comment.py` ⟦criterion 1⟧ ⟂ refactor pending
