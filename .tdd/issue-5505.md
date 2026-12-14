# Plan for #5505 — supervise run_hanging_leaf cases flake: a retry that exits at once is killed-stuck when the 1 s VERI_TOOL_IDLE window crosses a whole-second tick (Claude Code cloud)

- [x] in run_hanging_leaf's cases, a retry that is still running when the awake clock would cross its idle window is never killed-stuck, while each hanging attempt still is ⟦criterion 1⟧
