# Plan for #5355 — supervise.sh: a killed-stuck retry relaunches the same prompt without naming the call that hung

- [ ] After a `killed-stuck` kill of a `run-leaf.sh` leaf whose stream log holds an in-flight tool call, the relaunched attempt's prompt input names that call (the `<tool>: <command head>` #4627 records) and tells the leaf not to repeat it unbounded (run one file, time-limited), driven through `supervise.sh` over a `CLAUDE_BIN` stub leaf with `VERI_TOOL_IDLE` and `VERI_STUCK_RETRIES=1` shrunk (a medium case, real process) ⟦criterion 1⟧
- [ ] A `killed-stuck` retry of a command that is not `run-leaf.sh <prompt-file>` (a `verdict-<phase>` supervision of `run-verdict.sh`) whose stream log holds an in-flight tool call is relaunched with its arguments unchanged
- [ ] A retry after a `killed-stuck` kill whose stream log holds no in-flight tool call is relaunched with exactly the first attempt's prompt input, unchanged ⟦criterion 2⟧
- [ ] A first attempt of a `run-leaf.sh` leaf is launched with its prompt file's input unchanged, with no hung-call note ⟦criterion 2⟧
