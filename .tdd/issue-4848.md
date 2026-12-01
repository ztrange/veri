# Plan for #4848 — restart-conductor: conductor-restart event logs the last poll's growth, not the triggering one

- [x] A `conductor-restart` event's `growth=` records the growth read when restart-conductor requested the at-ledger stop (at least 0.85 × `VERI_RESET_GROWTH_CONDUCTOR`), not a later poll's lower or negative reading taken before the conductor exited ⟦criterion 1⟧
