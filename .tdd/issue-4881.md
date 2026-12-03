# Plan for #4881 — PRD 033.5a.5: stack-recover pushes a Veri-Joined issue#<n> join

- [x] `stack-recover.sh` given a stack commit whose trailer is `Veri-Joined: issue#<n> <branch>`, that branch existing locally, pushes the join's commit to that branch and then the stack, reads no pull request for that join, and exits 0 printing the stack's tip (a small in-process case in `tests/py/unit/test_stack_recover.py`) ⟦criterion 1⟧
- [x] `stack-recover.sh` given a `Veri-Joined: issue#<n> <branch>` join whose branch does not exist locally pushes nothing to that branch, still pushes the stack, and exits 0 (a small in-process case in `tests/py/unit/test_stack_recover.py`) ⟦criterion 1⟧
- [x] `stack-recover.sh` given a `Veri-Joined:` trailer in neither the `<pr-url> <branch>` nor the `issue#<n> <branch>` form still exits 1 naming the commit, nothing pushed (already holding: an existing case may pin it) ⟦criterion 1⟧ ⟂ retired already holds
- [ ] The `skills/tdd/SCRIPTS.md` entry for `stack-recover.sh` states that a `Veri-Joined: issue#<n> <branch>` join is pushed with the stack, no PR is read for it, and its branch is pushed only when it exists locally (ON6) ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] Nothing the branch touches names a repository, issue, branch, label or person ⟦diff-checked⟧ ⟦criterion 2⟧
