# Plan for #5476 — PRD 052.1: vdev's review asks no test for carried code

- [ ] vdev's review counts a surviving mutant as blocking only in code the PR wrote, and says one in code the PR moved or carried unchanged is not a finding ⟦criterion 1⟧
- [ ] vdev's review says a surviving mutant in code the PR wrote is fixed by removing that code or by a test-first repair step, never by a test written after the code it pins ⟦criterion 2⟧
