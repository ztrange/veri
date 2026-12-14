# Plan for #5489 — supervise real-kill teardown counts a killed leaf's zombie as alive, so 3 cases fail where PID 1 reaps orphans late (Claude Code cloud)

- [ ] the real-kill teardown counts a recorded pid that was killed but not yet reaped (state `Z`) as gone, and a running one as alive ⟦criterion 1⟧
- [ ] the real-kill teardown counts a process group whose only members are unreaped zombies as gone, and one with a running member as alive ⟦criterion 1⟧
