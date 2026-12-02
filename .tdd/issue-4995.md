# Plan for #4995 — vgroom's input check passes a sweep criterion whose grep matches one spelling of the smell (clarion2 #238)

- [x] `skills/vgroom/SKILL.md`: the input check runs a sweep criterion's search pattern against the default branch and compares its matches with an independent, broader search for the smell the issue names, returning needs-rewrite that names a spelling the pattern misses; the refactor-owed "Sites" rule (search for the smell, not copy) applies to the criterion's search pattern as well as to the site list ⟦skill-edit⟧ ⟦criterion 1⟧
