# Plan for #4880 — PRD 033.5a.4: queued-merge joins offline by issue#<n> for a run that opened no PR

- [x] While `.tdd/github-outage` exists, `queued-merge.sh issue#<n> <worktree> <branch> <message>`, `<n>` the branch's issue, joins offline onto the local `<stack>` as it does for a PR url, the joined tip's trailer reading `Veri-Joined: issue#<n> <branch>` (an in-process case beside the offline join's cases in `skills/tdd/scripts/tests/py/unit/test_queued_merge_offline.py`) ⟦criterion 1⟧
- [x] With no `.tdd/github-outage`, `queued-merge.sh issue#<n> <worktree> <branch> <message>`, `<n>` the branch's issue, is refused with exit 2 and the usage on stderr, before the merge lock is taken ⟦criterion 2⟧ ⟂ refactor pending
- [ ] While `.tdd/github-outage` exists, `queued-merge.sh issue#<n> …` whose `<n>` is not the branch's issue is refused with exit 2 and the usage on stderr, nothing joined ⟦criterion 2⟧
- [ ] While `.tdd/github-outage` exists, a first argument starting `issue#` in any form other than `issue#<digits>` (`issue#`, `issue#12a`, `issue#-3`, `Issue#12`) is refused with exit 2 and the usage on stderr, nothing joined ⟦criterion 2⟧
- [ ] A retried offline join by `issue#<n>` whose local `<stack>` tip already carries `Veri-Joined: issue#<n> <branch>` exits 3, joined before, with nothing amended and the local `<stack>` not moved (`queued_merge._rejoined`) ⟦criterion 3⟧
- [ ] `skills/tdd/SCRIPTS.md`: the `queued-merge.sh` entry states rows ON5 and the reworded SC51 ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] `skills/vmerge/SKILL.md`: vmerge's offline join states row ON10, joining a run whose `done` names `issue#<n>` with `$S/queued-merge.sh issue#<n> <worktree> <branch> -`, reported as `issue#<n>` and `joined offline, no tag` ⟦skill-edit⟧ ⟦criterion 1⟧
- [ ] Nothing the branch's diff touches names a repository, issue, branch, label or person ⟦diff-checked⟧ ⟦criterion 4⟧
