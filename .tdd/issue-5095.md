# Plan for #5095 — verify-diff judges a per-step "in this step" clause against the whole branch diff, so revise bails revise-impossible

- [x] `skills/tdd/scripts/prompts/verify-diff.md` tells the verifier to judge a clause the step's text scopes to this step ("in this step") against `git diff {{STEP_BASE_SHA}}..HEAD` and any other criterion against `git diff {{BASE_SHA}}..HEAD`, regraded under the reworded row VD3 ⟦skill-edit⟧ ⟦criterion 1⟧
