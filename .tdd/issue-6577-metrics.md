### 📊 Metrics — issue 6577

Wall time for the issue: 20286 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 3 s, excluded from it.
Steps done: 25 of 25 planned.
GitHub calls: 406; largest kinds: GET repos/{owner}/{repo}/issues/{n} 89, POST repos/{owner}/{repo}/issues/{n}/comments 55, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 45
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6581.
Lane: ready-for-agent
Bail: 1798552610 revise-exhausted
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $23.09 over 201 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22129 tokens, largest 219379 tokens

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.53 | 22129 |
| 2 | $0.19 | 27442 |
| 3 | $0.09 | 29112 |
| 4 | $0.49 | 44072 |
| 5 | $0.21 | 48737 |
| 6 | $0.37 | 58797 |
| 7 | $0.77 | 81454 |
| 8 | $0.38 | 89888 |
| 9 | $0.20 | 91939 |
| 10 | $0.26 | 96106 |
| 11 | $0.17 | 97103 |
| 12 | $0.20 | 98832 |
| 13 | $0.21 | 100851 |
| 14 | $0.18 | 101744 |
| 15 | $0.17 | 102446 |
| 16 | $0.59 | 116869 |
| 17 | $0.37 | 123220 |
| 18 | $0.25 | 125247 |
| 19 | $0.25 | 127239 |
| 20 | $0.35 | 132636 |
| 21 | $0.24 | 133970 |
| 22 | $0.25 | 135608 |
| 23 | $0.54 | 146797 |
| 24 | $0.90 | 169398 |
| 25 | $0.33 | 171994 |
| 26 | $0.66 | 185546 |
| 27 | $0.42 | 190129 |
| 28 | $0.32 | 191393 |
| 29 | $0.32 | 192329 |
| 30 | $0.33 | 193595 |
| 31 | $0.49 | 200167 |
| 32 | $0.35 | 201811 |
| 33 | $0.57 | 210771 |
| 34 | $0.34 | 211579 |
| 35 | $0.35 | 212625 |
| 36 | $0.42 | 215854 |
| 37 | $0.36 | 217097 |
| 38 | $0.35 | 217744 |
| 39 | $0.36 | 218716 |
| 40 | $0.35 | 219379 |

#### Conductor comments, by family

| family | turns | output tokens | dollars |
| --- | ---: | ---: | ---: |
| ✅ Step done | 0 | 0 | $0.00 |
| ✅ Done | 0 | 0 | $0.00 |
| 🔴 Red | 0 | 0 | $0.00 |
| 🟢 Green | 0 | 0 | $0.00 |
| 🛠️ Refactor | 0 | 0 | $0.00 |
| 🔎 verify-green | 0 | 0 | $0.00 |
| 🔎 verify-refactor | 0 | 0 | $0.00 |
| 🔎 verify-<phase> (revised) | 0 | 0 | $0.00 |
| 🗺️ Plan | 0 | 0 | $0.00 |
| 🗺️ verify-plan | 0 | 0 | $0.00 |
| ▶️ Resuming | 0 | 0 | $0.00 |
| ⛔ Bailed | 0 | 0 | $0.00 |
| ⏹️ Stopped | 0 | 0 | $0.00 |
| Total | 0 | 0 | $0.00 |

#### Conductor by phase (estimated: each turn placed by its timestamp)

| phase | turns | $ |
| --- | ---: | ---: |
| between | 34 | 12.30 |
| develop-red | 1 | 0.18 |
| verify-branch | 4 | 1.62 |
| verify-pin | 1 | 0.42 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 35 | 19 | 5 | 10 | 2682 | 106269 | 34665 | 0.12 |
| plan | 8 | 2 | 6 | 0 | 664 | 581 | 115 | 122 | 86090 | 4367196 | 824155 | 3.36 |
| red | 43 | 15 | 1 | 0 | 4132 | 1514 | 437 | 626 | 233336 | 10143521 | 1809423 | 8.60 |
| pin | 10 | 10 | 0 | 0 | 298 | 155 | 55 | 82 | 22759 | 770477 | 270488 | 0.98 |
| green | 30 | 13 | 2 | 0 | 3024 | 838 | 239 | 362 | 122574 | 4597143 | 907791 | 3.96 |
| refactor | 14 | 0 | 0 | 0 | 535 | 353 | 92 | 152 | 52071 | 2206646 | 565098 | 2.15 |
| diff | 6 | 2 | 1 | 0 | 1083 | 205 | 58 | 86 | 28759 | 1203704 | 230757 | 1.21 |
| predicate | 3 | 0 | 0 | 0 | 28 | 19 | 9 | 18 | 2604 | 116508 | 38205 | 0.13 |
| cover | 2 | 0 | 0 | 0 | 83 | 32 | 13 | 24 | 4194 | 232137 | 40912 | 0.17 |
| structural | 2 | 0 | 0 | 0 | 136 | 25 | 12 | 24 | 3412 | 243874 | 39550 | 0.16 |
| transform | 2 | 2 | 0 | 0 | 262 | 26 | 12 | 22 | 3435 | 164499 | 26718 | 0.12 |
| test-quality | 1 | 0 | 0 | 0 | 40 | 38 | 11 | 10 | 5761 | 182795 | 105260 | 0.34 |
| branch | 2 | 1 | 1 | 0 | 2142 | 176 | 28 | 38 | 26624 | 603753 | 322547 | 1.13 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 6 | 6 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| diff | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 1 | 1 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 58 | 0 | 0 | 0 | 4814 | 1866 | 521 | 800 | 285066 | 12529933 | 2318492 | 9.90 |
| verifier | claude-sonnet-5-6 | 56 | 45 | 11 | 0 | 6720 | 1721 | 454 | 632 | 253524 | 10073857 | 2426353 | 9.61 |
| developer | claude-opus-5-6 | 10 | 0 | 0 | 0 | 928 | 394 | 111 | 144 | 55711 | 2334732 | 470724 | 2.91 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 490 | 0.94 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| green | 883 | 1.20 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| diff | 748 | 0.93 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| A carried rebase that needed no repair commit, passed by `verify-rebase` while a ticked step is `refactor pending`, leaves the branch at the very commit `develop-rebase` left, and `refactor-half.sh` run next hands `verdict-refactor` the same range as today, its base sha the step's green tick, a `refactor:` commit the leaf makes being all it holds (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, `resume_start` then `refactor_half` driven in-process over one real git repository, the leaves and the other `$S/` scripts faked; no production change) ⟦passes-at-base⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 94 | 23 | 34 | 15074 | 836701 | 102404 | 0.49 | 280 | unknown | unknown | unknown |  |  | pin |
| When the refactor leaf had landed nothing, a rebase repair in a commit of its own that `verify-rebase` passed under a pending refactor, changing only a file the step's green commit did not change, is not in the refactor's range: before it pushes, `resume-start.sh` moves the repair to right before the step's green commit, that commit keeping its message and its ledger tick and so staying the ledger's last commit, and HEAD holding every file as the verified tip held it; `refactor-half.sh` run next neither stops on the repair's subject nor counts it, launches no `verdict-refactor` and marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, `resume_start` then `refactor_half` driven in-process over one real git repository, the leaves faked) ⟦criterion 1⟧ | 9 | 3 | 1 | 0 | 0 | 0 | 293 | 85 | 114 | 42140 | 1735828 | 368045 | 1.66 | 1399 | 1/2 | 0/5 | nothing-left |  |  | full |
| When the repair that `verify-rebase` passed under a pending refactor changes a line the step's green commit wrote, another line of that same file and a file that commit did not change, the files the refactor may tidy are still those of the step's own green tick: only the repaired line the green commit wrote goes into that commit, the rest of the repair standing before it, so `git diff --name-only <tick>^ <tick>`, `<tick>` being the sha `refactor-half.sh` hands `refactor-touched.sh`, names the files the green commit changed before the rebase and not the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 4⟧ | 9 | 3 | 1 | 0 | 0 | 0 | 256 | 65 | 104 | 36163 | 1321670 | 312148 | 1.45 | 1396 | 1/2 | 0/5 | nothing-left |  |  | full |
| A repair that `verify-rebase` passed under a pending refactor and that changes only lines the step's green commit wrote goes whole into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 146 | 44 | 62 | 21997 | 863071 | 183146 | 0.76 | 639 | unknown | 0/5 | nothing-left |  |  | full |
| A repair that `verify-rebase` passed under a pending refactor and that changes a file the step's green commit created, such as a new test file, goes, for that file, into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 197 | 50 | 84 | 30407 | 1486661 | 199727 | 0.95 | 851 | unknown | 0/5 | nothing-left |  |  | full |
| A `refactor:` commit the refactor leaf makes after a repair that `verify-rebase` passed is counted and judged, the repair not: `refactor-half.sh` settles `count=1`, and the range it hands `verdict-refactor`, `<base-sha>..HEAD`, names that commit's file and not the repair's (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 13 | 20 | 7174 | 276517 | 68774 | 0.27 | 207 | unknown | unknown | unknown |  |  | pin |
| `refactor:` commits the refactor leaf had landed before the rebase, which the rebase replays below a repair that `verify-rebase` passed, are counted and judged, the repair not: `resume-start.sh` leaves them after the green commit and the repair before it, HEAD holding every file as the verified tip held it, so `git log --format=%s <base-sha>..HEAD`, `<base-sha>` being the one `refactor-half.sh` hands `verdict-refactor`, prints exactly their subjects in their order and `git diff --name-only <base-sha>..HEAD` exactly their files (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository with two such commits, the leaves faked) ⟦criterion 3⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 263 | 78 | 92 | 39904 | 1363674 | 298196 | 1.49 | 1101 | 1/2 | 0/5 | nothing-left |  |  | full |
| A carried rebase that needed no repair commit, passed by `verify-rebase` while a refactor is pending whose `refactor:` commit the rebase replayed after the green tick, leaves the branch at the very commit `develop-rebase` left, its sha unchanged: with nothing to move, `resume-start.sh` re-creates no commit, which also makes `test_6577_a_rebase_that_needs_no_repair_commit_leaves_the_pending_refactors_range_at_the_green_tick`, red today whenever a second passes between the two, pass every time (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked; the rebased commits get a fixed committer date in the past, so that a re-created commit always has another sha) ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 108 | 38 | 58 | 15864 | 707356 | 147662 | 0.60 | 617 | unknown | 0/5 | nothing-left |  |  | full |
| With `refactor:` commits replayed below it, a repair that `verify-rebase` passed and that changes a line the step's green commit wrote, which no `refactor:` commit changed, goes into the green commit and not into the last `refactor:` commit: `git diff <base-sha>..HEAD`, `<base-sha>` being the one `refactor-half.sh` hands `verdict-refactor`, does not hold the repaired line, the `refactor:` commits keep their own changes and subjects, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 157 | 34 | 58 | 23159 | 754975 | 162544 | 0.71 | 691 | unknown | 0/5 | nothing-left |  |  | full |
| When the repair that `verify-rebase` passed changes a line that a `refactor:` commit replayed below it also changed, the changes `verify-refactor` is asked to judge still do not hold the repair: that commit keeps its subject and is counted, `git diff <base-sha>..HEAD` holds its other change to the same file and neither the repaired line nor the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the file one the step's green commit changed and the two changes to it far enough apart to be two hunks, the leaves faked) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 172 | 44 | 68 | 26740 | 936989 | 187310 | 0.83 | 734 | unknown | 0/5 | nothing-left |  |  | full |
| A `refactor:` commit landed before the rebase whose only change is to a line that the repair `verify-rebase` passed also changed does not stop the resume: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, that commit standing after the green commit with its subject and no change of its own, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next counts it, `count=1` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 104 | 36 | 58 | 15020 | 756908 | 160389 | 0.63 | 667 | unknown | 0/5 | nothing-left |  |  | full |
| A repair of two commits that `verify-rebase` passed under a pending refactor, both changing a file the step's green commit created, goes, for that file, into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 170 | 54 | 76 | 24583 | 1064028 | 217858 | 1.09 | 751 | 1/2 | 0/5 | nothing-left |  |  | full |
| A commit the pre-rebase tip already held after the step's green tick and whose subject is not `refactor:` is not taken for the repair: after a rebase repair that `verify-rebase` passed on top of it, `refactor-half.sh` stops at its subject check naming that commit, `stopped at 2 subject <that commit's subject>` with exit 1, never the repair's subject (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 48 | 17 | 24 | 7821 | 380415 | 88604 | 0.34 | 240 | unknown | unknown | unknown |  |  | pin |
| A repair of two commits, `develop-rebase`'s own and the one `resume-start.sh` makes of what `revise-rebase` left after a `verify-rebase` REJECT, is as a whole outside the pending refactor's range once `verify-rebase` passes: `refactor-half.sh` run next stops on neither subject, counts neither and marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 46 | 15 | 20 | 7663 | 283778 | 82324 | 0.31 | 228 | unknown | unknown | unknown |  |  | pin |
| `skills/tdd/SCRIPTS.md` states, in its `resume-start.sh` entry, what a `verify-rebase` PASS over a repair does while a refactor is pending: before `push-branch.sh` the repair is moved to right before the step's green commit, which keeps its message and its ledger tick and takes only the repaired lines it wrote itself, the commits the pre-rebase tip held after the tick following it, a line both the repair and one of them changed going with the repair, and HEAD holding every file as the verified tip held it, so the green tick stays the ledger's last commit, the start of the refactor's range and the bounds of its files; a rebase that needed no repair commit moves nothing; docs only, no behaviour change ⟦diff-checked⟧ ⟦criterion 1⟧ | 4 | 1 | 1 | 0 | 0 | 0 | 152 | 39 | 56 | 21185 | 823048 | 165271 | 0.93 | 814 | 1/2 | unknown | unknown |  |  | full |
| A repair that `verify-rebase` passed under a pending refactor and that deletes a file the step's green commit modified is moved out of the refactor's range like any other: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, the green commit keeping its message and its ledger tick, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (today `git cherry-pick <tick>` stops on the modify/delete conflict) (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 117 | 41 | 70 | 17917 | 999951 | 167294 | 0.70 | 702 | unknown | 0/5 | nothing-left |  |  | full |
| A `refactor:` commit landed before the rebase that changed a file which the repair `verify-rebase` passed deletes does not stop the resume: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, that commit standing after the green commit with its subject, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next counts it, `count=1` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 122 | 48 | 66 | 18554 | 996864 | 185420 | 0.75 | 657 | unknown | 0/5 | nothing-left |  |  | full |
| A repair that `verify-rebase` passed under a pending refactor and that edits a file of a non-ASCII name the step's green commit created is moved out of the refactor's range like any other: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, the green commit keeping its message and its ledger tick, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (today `git diff --name-only` quotes the name, so `git rm` fails with the rebase in progress; the names are read with `-z`) (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 98 | 34 | 60 | 14883 | 752618 | 178781 | 0.67 | 673 | unknown | 0/5 | nothing-left |  |  | full |
| A `refactor:` commit landed before the rebase that moved lines of the step into a file it created, one of whose lines the repair `verify-rebase` passed then changed, loses nothing of the repair: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, that commit standing after the green commit with its subject and counted (`count=1`), and HEAD holds every file, the created one included, as the verified tip held it. The code does this already; no case fails when `_move_repair_before_green` loses its `git read-tree -m -u HEAD <verified tip>`, and this one does (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 3⟧ | 12 | 3 | 0 | 0 | 0 | 0 | 192 | 72 | 122 | 27671 | 1257431 | 320343 | 1.20 | 218 | unknown | unknown | unknown |  |  | pin |
| delete the redundant cases skills/tdd/scripts/tests/py/test_resume_start_process.py::test_6371_a_verified_rebase_repair_under_a_pending_refactor_leaves_the_ledgers_last_commit, covered by kept skills/tdd/scripts/tests/py/test_resume_start_process.py::test_6577_a_verified_rebase_repair_under_a_pending_refactor_that_landed_nothing_moves_before_the_green_commit: asserts the same stop, the green tick as the ledger's last commit, the ledger's content and the repair held in HEAD, with a clean tree enforced by refactor-half's tree check; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 53 | 19 | 30 | 7574 | 380656 | 65486 | 0.28 | 394 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: only commits the pre-rebase tip held after its own green tick are taken as replayed (a repair sharing a subject with an earlier commit is still moved) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 48 | 16 | 24 | 7240 | 312260 | 63735 | 0.26 | 220 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `_end_step_diff` commits nothing over the ledger while a refactor is pending ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 62 | 14 | 22 | 10137 | 306549 | 74570 | 0.32 | 242 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a line that both the repair and a non-last replayed `refactor:` commit changed goes with the repair in that commit ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 68 | 22 | 28 | 10239 | 412811 | 79266 | 0.34 | 221 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the conflicted `git rebase --continue` needs no editor when `GIT_EDITOR` is unset (`-c core.editor=true`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 83 | 25 | 36 | 13435 | 602014 | 80360 | 0.40 | 252 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the green commit's cherry-pick resolves a content conflict in favour of the moved repair (`-X ours`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 112 | 12 | 20 | 16361 | 248531 | 74545 | 0.37 | 283 | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| When the refactor leaf had landed nothing, a rebase repair in a commit of its own that `verify-rebase` passed under a pending refactor, changing only a file the step's green commit did not change, is not in the refactor's range: before it pushes, `resume-start.sh` moves the repair to right before the step's green commit, that commit keeping its message and its ledger tick and so staying the ledger's last commit, and HEAD holding every file as the verified tip held it; `refactor-half.sh` run next neither stops on the repair's subject nor counts it, launches no `verdict-refactor` and marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, `resume_start` then `refactor_half` driven in-process over one real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.11 |
| When the repair that `verify-rebase` passed under a pending refactor changes a line the step's green commit wrote, another line of that same file and a file that commit did not change, the files the refactor may tidy are still those of the step's own green tick: only the repaired line the green commit wrote goes into that commit, the rest of the repair standing before it, so `git diff --name-only <tick>^ <tick>`, `<tick>` being the sha `refactor-half.sh` hands `refactor-touched.sh`, names the files the green commit changed before the rebase and not the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.15 |
| A repair that `verify-rebase` passed under a pending refactor and that changes only lines the step's green commit wrote goes whole into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 30 | 0.16 |
| A repair that `verify-rebase` passed under a pending refactor and that changes a file the step's green commit created, such as a new test file, goes, for that file, into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 225 | 0.34 |
| `refactor:` commits the refactor leaf had landed before the rebase, which the rebase replays below a repair that `verify-rebase` passed, are counted and judged, the repair not: `resume-start.sh` leaves them after the green commit and the repair before it, HEAD holding every file as the verified tip held it, so `git log --format=%s <base-sha>..HEAD`, `<base-sha>` being the one `refactor-half.sh` hands `verdict-refactor`, prints exactly their subjects in their order and `git diff --name-only <base-sha>..HEAD` exactly their files (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository with two such commits, the leaves faked) ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.16 |
| A carried rebase that needed no repair commit, passed by `verify-rebase` while a refactor is pending whose `refactor:` commit the rebase replayed after the green tick, leaves the branch at the very commit `develop-rebase` left, its sha unchanged: with nothing to move, `resume-start.sh` re-creates no commit, which also makes `test_6577_a_rebase_that_needs_no_repair_commit_leaves_the_pending_refactors_range_at_the_green_tick`, red today whenever a second passes between the two, pass every time (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked; the rebased commits get a fixed committer date in the past, so that a re-created commit always has another sha) ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.12 |
| With `refactor:` commits replayed below it, a repair that `verify-rebase` passed and that changes a line the step's green commit wrote, which no `refactor:` commit changed, goes into the green commit and not into the last `refactor:` commit: `git diff <base-sha>..HEAD`, `<base-sha>` being the one `refactor-half.sh` hands `verdict-refactor`, does not hold the repaired line, the `refactor:` commits keep their own changes and subjects, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.12 |
| When the repair that `verify-rebase` passed changes a line that a `refactor:` commit replayed below it also changed, the changes `verify-refactor` is asked to judge still do not hold the repair: that commit keeps its subject and is counted, `git diff <base-sha>..HEAD` holds its other change to the same file and neither the repaired line nor the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the file one the step's green commit changed and the two changes to it far enough apart to be two hunks, the leaves faked) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 32 | 0.16 |
| A `refactor:` commit landed before the rebase whose only change is to a line that the repair `verify-rebase` passed also changed does not stop the resume: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, that commit standing after the green commit with its subject and no change of its own, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next counts it, `count=1` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| A repair of two commits that `verify-rebase` passed under a pending refactor, both changing a file the step's green commit created, goes, for that file, into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 36 | 0.17 |
| A repair that `verify-rebase` passed under a pending refactor and that deletes a file the step's green commit modified is moved out of the refactor's range like any other: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, the green commit keeping its message and its ledger tick, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (today `git cherry-pick <tick>` stops on the modify/delete conflict) (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.14 |
| A `refactor:` commit landed before the rebase that changed a file which the repair `verify-rebase` passed deletes does not stop the resume: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, that commit standing after the green commit with its subject, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next counts it, `count=1` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.18 |
| A repair that `verify-rebase` passed under a pending refactor and that edits a file of a non-ASCII name the step's green commit created is moved out of the refactor's range like any other: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, the green commit keeping its message and its ledger tick, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (today `git diff --name-only` quotes the name, so `git rm` fails with the rebase in progress; the names are read with `-z`) (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 36 | 0.22 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| When the refactor leaf had landed nothing, a rebase repair in a commit of its own that `verify-rebase` passed under a pending refactor, changing only a file the step's green commit did not change, is not in the refactor's range: before it pushes, `resume-start.sh` moves the repair to right before the step's green commit, that commit keeping its message and its ledger tick and so staying the ledger's last commit, and HEAD holding every file as the verified tip held it; `refactor-half.sh` run next neither stops on the repair's subject nor counts it, launches no `verdict-refactor` and marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, `resume_start` then `refactor_half` driven in-process over one real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the repair that `verify-rebase` passed under a pending refactor changes a line the step's green commit wrote, another line of that same file and a file that commit did not change, the files the refactor may tidy are still those of the step's own green tick: only the repaired line the green commit wrote goes into that commit, the rest of the repair standing before it, so `git diff --name-only <tick>^ <tick>`, `<tick>` being the sha `refactor-half.sh` hands `refactor-touched.sh`, names the files the green commit changed before the rebase and not the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| A repair that `verify-rebase` passed under a pending refactor and that changes only lines the step's green commit wrote goes whole into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A repair that `verify-rebase` passed under a pending refactor and that changes a file the step's green commit created, such as a new test file, goes, for that file, into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `refactor:` commits the refactor leaf had landed before the rebase, which the rebase replays below a repair that `verify-rebase` passed, are counted and judged, the repair not: `resume-start.sh` leaves them after the green commit and the repair before it, HEAD holding every file as the verified tip held it, so `git log --format=%s <base-sha>..HEAD`, `<base-sha>` being the one `refactor-half.sh` hands `verdict-refactor`, prints exactly their subjects in their order and `git diff --name-only <base-sha>..HEAD` exactly their files (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository with two such commits, the leaves faked) ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| A carried rebase that needed no repair commit, passed by `verify-rebase` while a refactor is pending whose `refactor:` commit the rebase replayed after the green tick, leaves the branch at the very commit `develop-rebase` left, its sha unchanged: with nothing to move, `resume-start.sh` re-creates no commit, which also makes `test_6577_a_rebase_that_needs_no_repair_commit_leaves_the_pending_refactors_range_at_the_green_tick`, red today whenever a second passes between the two, pass every time (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked; the rebased commits get a fixed committer date in the past, so that a re-created commit always has another sha) ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| With `refactor:` commits replayed below it, a repair that `verify-rebase` passed and that changes a line the step's green commit wrote, which no `refactor:` commit changed, goes into the green commit and not into the last `refactor:` commit: `git diff <base-sha>..HEAD`, `<base-sha>` being the one `refactor-half.sh` hands `verdict-refactor`, does not hold the repaired line, the `refactor:` commits keep their own changes and subjects, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the repair that `verify-rebase` passed changes a line that a `refactor:` commit replayed below it also changed, the changes `verify-refactor` is asked to judge still do not hold the repair: that commit keeps its subject and is counted, `git diff <base-sha>..HEAD` holds its other change to the same file and neither the repaired line nor the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the file one the step's green commit changed and the two changes to it far enough apart to be two hunks, the leaves faked) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `refactor:` commit landed before the rebase whose only change is to a line that the repair `verify-rebase` passed also changed does not stop the resume: `resume-start.sh` stops at 2 on the pending refactor as usual, no cherry-pick left in progress, that commit standing after the green commit with its subject and no change of its own, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next counts it, `count=1` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| A repair of two commits that `verify-rebase` passed under a pending refactor, both changing a file the step's green commit created, goes, for that file, into the green commit: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A repair that `verify-rebase` passed under a pending refactor and that deletes a file the step's green commit modified is moved out of the refactor's range like any other: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, the green commit keeping its message and its ledger tick, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (today `git cherry-pick <tick>` stops on the modify/delete conflict) (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A `refactor:` commit landed before the rebase that changed a file which the repair `verify-rebase` passed deletes does not stop the resume: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, that commit standing after the green commit with its subject, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next counts it, `count=1` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A repair that `verify-rebase` passed under a pending refactor and that edits a file of a non-ASCII name the step's green commit created is moved out of the refactor's range like any other: `resume-start.sh` stops at 2 on the pending refactor as usual, no rebase or cherry-pick left in progress, the green commit keeping its message and its ledger tick, HEAD holding every file as the verified tip held it, and `refactor-half.sh` run next marks `verify-refactor-skipped` with `reason=nothing-landed` (today `git diff --name-only` quotes the name, so `git rm` fails with the rebase in progress; the names are read with `-z`) (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 14 | ? | ? | nothing-left 13, nothing-structural 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 13 | 15 | 14 | 24 | 59 | 22 | 12 | 13 | 24 | 51 | 0 | 13 | 10 | 28 | 59 | 0 | 13 | 14 | 28 | 59 | 0 | 16 | 14 | 25 | 56 | 0 | 13 | 12 | 24 | 60 | 0 | 6 | 26 | 29 | 27 | 27 | 27 | 15 | 15 | 14 | 16 | 15 | 27 | 64 | 0 | 15 | 16 | 22 | 59 | 0 | 14 | 14 | 26 | 59 | 0 | 17 | 16 | 23 | 60 | 0 | 19 | 15 | 22 | 67 | 24 | 16 | 15 | 14 | 24 | 72 | 0 | 18 | 20 | 48 | 71 | 35 | 58 | 66 | 17 | 17 | 24 | 73 | 0 | 18 | 19 | 22 | 65 | 0 | 16 | 14 | 26 | 66 | 0 | 15 | 22 | 23 | 24 | 21 | 80 | 21 | 16 | 70 | 19 | 18 | 16 | 18 | 15 |
| target | 4 | 4 | 4 | 3 | 4 | 3 | 4 | 3 | 5 | 3 | 3 | 4 | 3 | 5 | 4 | 4 | 4 | 3 | 2 | 3 | 3 | 7 | 4 | 4 | 4 | 3 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| fast | 83 | 86 | 0 | 85 | 87 | 0 | 102 | 103 | 0 | 88 | 94 | 106 | 0 | 94 | 88 | 0 | 92 | 94 | 0 | 85 | 101 | 0 | 82 | 84 | 0 | 88 | 88 | 0 | 78 | 82 | 0 | 80 | 93 | 0 | 85 | 87 | 0 | 86 | 85 | 82 | 77 | 78 | 113 | 0 | 77 | 85 | 0 | 85 | 86 | 0 | 91 | 87 | 89 | 89 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 498 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 392 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 95 |
| push | 42 | 42 | 0 | 0 | 0 | 0 | 91 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 11 | 1 | 0 | 4 | 6 | 0 | 19 |
| refactor-loop | 14 | 13 | 0 | 0 | 0 | 1 | 988 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 578 |
| branch-checks | 4 | 4 | 0 | 0 | 0 | 0 | 565 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 1247 | 1760 | 682052 | 37606796 | 5750024 | 45.51 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| When the refactor leaf had landed nothing, a rebase repair in a commit of its own that `verify-rebase` passed under a pending refactor, changing only a file the step's green commit did not change, is not in the refactor's range: before it pushes, `resume-start.sh` moves the repair to right before the step's green commit, that commit keeping its message and its ledger tick and so staying the ledger's last commit, and HEAD holding every file as the verified tip held it; `refactor-half.sh` run next neither stops on the repair's subject nor counts it, launches no `verdict-refactor` and marks `verify-refactor-skipped` with `reason=nothing-landed` (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, `resume_start` then `refactor_half` driven in-process over one real git repository, the leaves faked) ⟦criterion 1⟧ | 1 | test-text |  | TEST_TEXT: skills/tdd/scripts/tests/py/test_resume_start_process.py:1105 |
| When the repair that `verify-rebase` passed under a pending refactor changes a line the step's green commit wrote, another line of that same file and a file that commit did not change, the files the refactor may tidy are still those of the step's own green tick: only the repaired line the green commit wrote goes into that commit, the rest of the repair standing before it, so `git diff --name-only <tick>^ <tick>`, `<tick>` being the sha `refactor-half.sh` hands `refactor-touched.sh`, names the files the green commit changed before the rebase and not the file only the repair changed, and HEAD holds every file as the verified tip held it (a medium case in `skills/tdd/scripts/tests/py/test_resume_start_process.py`, over a real git repository, the leaves faked) ⟦criterion 4⟧ | 1 | test-text |  | TEST_TEXT: skills/tdd/scripts/tests/py/test_resume_start_process.py:1200 |

Green rejects by route: test-text 2
Green rejects by check: unnamed 2

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 63 | 619562 | 421270 | 126 |
| verifier | claude-sonnet-5-6 | 56 | 694760 | 365212 | 112 |
| developer | claude-opus-5-6 | 5 | 79848 | 0 | 10 |
