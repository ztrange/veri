# Plan for #5532 — verify-red passes a Red whose only failure is a missing new module without reading the rest of its body (run #5492)

- [x] `skills/tdd/scripts/prompts/verify-red.md` check 2 tells the verifier that when the only failure is an error on a name the step introduces, which stops the case before its body runs, it reads the rest of the case's body and REJECTs it when the body uses a name that does not exist and that the step does not introduce, such as a fixture's attribute, a helper or an import (row VR25) ⟦skill-edit⟧ ⟦criterion 1⟧
