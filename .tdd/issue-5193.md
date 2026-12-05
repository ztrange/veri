# Plan for #5193 — The contradiction grader answers with a tool call it cannot run and no CONTRADICTION: line, so requirements-preflight.sh refuses the launch

- [x] The contradiction grader's prompt (`contradiction_prompt` in `skills/tdd/scripts/veri/requirements_preflight.py`) states that the grader has no tools and judges from the held and new rows given in the prompt alone; a small unit case pins that the prompt carries this statement and goes red when it is removed ⟦criterion 1⟧ ⟂ refactor pending
- [ ] A grader reply holding a tool call written as text (such as `Bash({"command": "cat BAIL.md"})`) and no `CONTRADICTION:` line is counted as a miss on every launch, so requirements-preflight.sh exits 2 after the `VERI_NO_VERDICT_RETRIES` retries saying the grader gave no answer, never treated as `CONTRADICTION: none`; a small unit case pins it ⟦criterion 2⟧
- [ ] `make test` passes ⟦full-suite⟧ ⟦criterion 3⟧
