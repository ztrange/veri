### 📊 Metrics — issue 6809

Wall time for the issue: 19510 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 1 s, excluded from it.
Steps done: 29 of 29 planned.
GitHub calls: 439; largest kinds: GET repos/{owner}/{repo}/issues/{n} 78, POST repos/{owner}/{repo}/issues/{n}/comments 60, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 52
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6814.
Lane: ready-for-agent
Codebase health: commit=2a5548b2516a00c9d49c354b010299f67abb08c7 cores=4 unit_tests=15858 total_tests=19123 unit_seconds=129 functions=4220 functions_tested=4019 code_files=615 code_lines=61776 test_files=843 test_lines=301708 code_files_over=4 test_files_over=73 build_bytes=20314862 dependencies=10 dependencies_direct=5 full_seconds=566 full_source=ci
Bail: 1798802543 revise-impossible
Bail: 1798807082 revise-exhausted
Rework: rejected=2.20 repairs=6.27 lost=0.00 conductor=6.23 total=25.50
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $10.81 over 192 turns, in 4 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22144 tokens, largest 230802 tokens
Conductor context: first turn 22142 tokens, largest 169640 tokens
Conductor context: first turn 22145 tokens, largest 226549 tokens
Conductor context: first turn 22147 tokens, largest 161849 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.14 | 22144 |
| 2 | $0.07 | 29730 |
| 3 | $0.03 | 32424 |
| 4 | $0.10 | 44598 |
| 5 | $0.06 | 51358 |
| 6 | $0.12 | 64905 |
| 7 | $0.12 | 78212 |
| 8 | $0.09 | 86887 |
| 9 | $0.05 | 90726 |
| 10 | $0.03 | 92039 |
| 11 | $0.03 | 94084 |
| 12 | $0.03 | 95680 |
| 13 | $0.08 | 102742 |
| 14 | $0.10 | 112741 |
| 15 | $0.05 | 116092 |
| 16 | $0.07 | 121582 |
| 17 | $0.04 | 123619 |
| 18 | $0.03 | 124212 |
| 19 | $0.04 | 126324 |
| 20 | $0.06 | 130482 |
| 21 | $0.10 | 139142 |
| 22 | $0.05 | 141586 |
| 23 | $0.03 | 142300 |
| 24 | $0.04 | 143612 |
| 25 | $0.04 | 144570 |
| 26 | $0.05 | 147256 |
| 27 | $0.10 | 155880 |
| 28 | $0.04 | 157211 |
| 29 | $0.05 | 159048 |
| 30 | $0.04 | 159766 |
| 31 | $0.04 | 161107 |
| 32 | $0.05 | 163570 |
| 33 | $0.04 | 164680 |
| 34 | $0.04 | 166015 |
| 35 | $0.05 | 168068 |
| 36 | $0.12 | 179314 |
| 37 | $0.05 | 181284 |
| 38 | $0.18 | 199455 |
| 39 | $0.05 | 200766 |
| 40 | $0.06 | 203504 |
| 41 | $0.07 | 207673 |
| 42 | $0.05 | 209061 |
| 43 | $0.05 | 210145 |
| 44 | $0.07 | 214255 |
| 45 | $0.06 | 216118 |
| 46 | $0.05 | 217490 |
| 47 | $0.05 | 218567 |
| 48 | $0.10 | 226221 |
| 49 | $0.06 | 227896 |
| 50 | $0.05 | 228842 |
| 51 | $0.05 | 229907 |
| 52 | $0.05 | 230802 |
| 53 | $0.16 | 22142 |
| 54 | $0.07 | 29039 |
| 55 | $0.13 | 42600 |
| 56 | $0.08 | 48737 |
| 57 | $0.11 | 59277 |
| 58 | $0.13 | 72251 |
| 59 | $0.05 | 75087 |
| 60 | $0.06 | 78030 |
| 61 | $0.05 | 81091 |
| 62 | $0.09 | 87321 |
| 63 | $0.09 | 95252 |
| 64 | $0.07 | 98463 |
| 65 | $0.05 | 101010 |
| 66 | $0.07 | 104709 |
| 67 | $0.07 | 108617 |
| 68 | $0.08 | 114361 |
| 69 | $0.06 | 116622 |
| 70 | $0.05 | 117718 |
| 71 | $0.05 | 118852 |
| 72 | $0.05 | 120988 |
| 73 | $0.07 | 124026 |
| 74 | $0.07 | 127572 |
| 75 | $0.07 | 131729 |
| 76 | $0.13 | 142163 |
| 77 | $0.08 | 146923 |
| 78 | $0.10 | 152872 |
| 79 | $0.08 | 157719 |
| 80 | $0.12 | 166977 |
| 81 | $0.07 | 168603 |
| 82 | $0.05 | 169640 |
| 83 | $0.15 | 22145 |
| 84 | $0.04 | 23939 |
| 85 | $0.05 | 28098 |
| 86 | $0.12 | 40835 |
| 87 | $0.14 | 54827 |
| 88 | $0.04 | 56646 |
| 89 | $0.24 | 83765 |
| 90 | $0.06 | 87196 |
| 91 | $0.13 | 100215 |
| 92 | $0.15 | 113879 |
| 93 | $0.16 | 129901 |
| 94 | $0.19 | 149090 |
| 95 | $0.07 | 151244 |
| 96 | $0.06 | 153045 |
| 97 | $0.09 | 159401 |
| 98 | $0.14 | 170681 |
| 99 | $0.06 | 172571 |
| 100 | $0.07 | 174514 |
| 101 | $0.07 | 177595 |
| 102 | $0.06 | 179250 |
| 103 | $0.07 | 181564 |
| 104 | $0.06 | 183279 |
| 105 | $0.06 | 184194 |
| 106 | $0.06 | 185122 |
| 107 | $0.08 | 188003 |
| 108 | $0.07 | 190683 |
| 109 | $0.06 | 191801 |
| 110 | $0.08 | 195653 |
| 111 | $0.13 | 204091 |
| 112 | $0.12 | 212632 |
| 113 | $0.13 | 222131 |
| 114 | $0.08 | 224822 |
| 115 | $0.07 | 226549 |
| 116 | $0.14 | 22147 |
| 117 | $0.06 | 28735 |
| 118 | $0.02 | 30237 |
| 119 | $0.11 | 43225 |
| 120 | $0.04 | 47464 |
| 121 | $0.07 | 55334 |
| 122 | $0.04 | 59143 |
| 123 | $0.02 | 60521 |
| 124 | $0.02 | 61630 |
| 125 | $0.20 | 85695 |
| 126 | $0.16 | 103257 |
| 127 | $0.06 | 108721 |
| 128 | $0.06 | 113180 |
| 129 | $0.03 | 114540 |
| 130 | $0.03 | 115272 |
| 131 | $0.06 | 119588 |
| 132 | $0.03 | 120536 |
| 133 | $0.03 | 121762 |
| 134 | $0.03 | 122802 |
| 135 | $0.07 | 128288 |
| 136 | $0.13 | 141458 |
| 137 | $0.05 | 144609 |
| 138 | $0.08 | 151209 |
| 139 | $0.04 | 153044 |
| 140 | $0.05 | 155202 |
| 141 | $0.04 | 156333 |
| 142 | $0.04 | 157547 |
| 143 | $0.04 | 159143 |
| 144 | $0.04 | 160280 |
| 145 | $0.04 | 161314 |
| 146 | $0.04 | 161849 |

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
| between | 114 | 8.61 |
| preflight | 1 | 0.07 |
| plan | 4 | 0.39 |
| refactor-loop | 3 | 0.20 |
| structural | 8 | 0.53 |
| develop-test-quality | 1 | 0.11 |
| verify-branch | 13 | 0.81 |
| revise-diff | 2 | 0.11 |
| untimed | 46 | 0.00 |

#### Conductor by kind of turn (estimated)

| kind | turns | output tokens | $ |
| --- | ---: | ---: | ---: |
| other | 138 | 48267 | 10.35 |
| read | 7 | 996 | 0.43 |
| unseen | 46 | 0 | 0.00 |
| next | 1 | 713 | 0.03 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 14 | 9 | 4 | 8 | 1169 | 62874 | 27257 | 0.09 |
| plan | 8 | 5 | 3 | 0 | 389 | 334 | 66 | 100 | 49229 | 2515182 | 514162 | 2.03 |
| diff | 32 | 12 | 1 | 0 | 5240 | 642 | 206 | 360 | 90015 | 3474058 | 734726 | 3.62 |
| red | 32 | 13 | 0 | 0 | 1952 | 581 | 185 | 332 | 82532 | 3247237 | 683330 | 3.26 |
| pin | 2 | 2 | 0 | 0 | 41 | 29 | 11 | 18 | 4490 | 159518 | 38589 | 0.16 |
| green | 26 | 13 | 0 | 0 | 1933 | 330 | 130 | 250 | 47647 | 2277783 | 470927 | 1.88 |
| refactor | 14 | 1 | 0 | 0 | 293 | 182 | 41 | 78 | 25633 | 601393 | 271192 | 0.99 |
| prose | 4 | 0 | 0 | 0 | 25 | 18 | 4 | 8 | 3243 | 7530 | 8478 | 0.05 |
| skill-edit | 1 | 0 | 0 | 0 | 13 | 11 | 6 | 12 | 1225 | 80055 | 10160 | 0.05 |
| trace-rows | 1 | 0 | 0 | 0 | 16 | 15 | 8 | 14 | 1951 | 88687 | 11097 | 0.06 |
| predicate | 2 | 0 | 0 | 0 | 17 | 13 | 6 | 12 | 1535 | 77383 | 24299 | 0.08 |
| cover | 2 | 0 | 0 | 0 | 43 | 23 | 10 | 20 | 3256 | 176248 | 43443 | 0.16 |
| structural | 2 | 0 | 0 | 0 | 48 | 30 | 13 | 26 | 3894 | 258377 | 44509 | 0.18 |
| test-quality | 1 | 0 | 0 | 0 | 28 | 26 | 3 | 6 | 3771 | 42104 | 21789 | 0.10 |
| branch | 4 | 1 | 3 | 0 | 4127 | 246 | 45 | 72 | 36708 | 1028970 | 479353 | 1.67 |
| transform | 1 | 0 | 1 | 0 | 116 | 12 | 5 | 10 | 1465 | 77690 | 14777 | 0.06 |
| exhausted | 1 | 0 | 0 | 0 | 120 | 24 | 7 | 8 | 2507 | 93091 | 39054 | 0.26 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 3 | 2 | 0 | 1 | 0 | 0 | 0 |
| diff | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| branch | 3 | 2 | 0 | 1 | 0 | 0 | 0 |
| transform | 1 | 0 | 0 | 0 | 1 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 61 | 0 | 0 | 0 | 3722 | 987 | 324 | 620 | 140888 | 5951862 | 1275389 | 5.36 |
| verifier | claude-sonnet-5-6 | 56 | 47 | 8 | 0 | 9286 | 1168 | 328 | 552 | 171141 | 6746174 | 1788199 | 6.86 |
| developer | claude-opus-5-6 | 12 | 0 | 0 | 0 | 1369 | 341 | 88 | 142 | 43773 | 1482559 | 354916 | 2.37 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 509 | 0.52 | 0 | 0.00 |
| red | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| green | 0 | 0.00 | 0 | 0.00 |
| refactor | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |
| transform | 116 | 0.06 | 0 | 0.00 |
| exhausted | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| The existing cases of `skills/tdd/scripts/tests/py/unit/test_script_help.py` no longer pin the whole entry as the default: the four that read a whole entry (`tick-ledger.sh`'s exact entry, the last entry's, the one-bullet case, `seam-settle.sh`'s entry and table) call it with `--full` after the name, their expected output unchanged, and the no-argument case asserts exit 2, empty stdout and one stderr line starting `usage: script-help.sh <name>`, its exact text being pinned again by the later usage step; that test file only, no production change, every case still passing on today's code ⟦diff-checked⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 21 | 12 | 20 | 3201 | 163268 | 29416 | 0.12 | 193 | n/a | n/a | n/a |  |  | full |
| `script-help.sh seam-settle.sh`, without `--full`, ends its entry's output with the seam contract table, each stage and its keys, as today (one small case in `skills/tdd/scripts/tests/py/unit/test_script_help.py`, asserting the table and not the entry's text) ⟦passes-at-base⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 14 | 24 | 4109 | 208052 | 32955 | 0.14 | 122 | unknown | unknown | unknown |  |  | pin |
| `script-help.sh <name>` prints, in the entry's order, its first sentence (which opens with the call and its arguments) and every later sentence that states an exit code (one holding a number 0 to 3 standing alone outside a code span, bold or plain, with or without an exit word, as in `A **2** also means the supervisor died`, `A 3 with no leaf running` or `on 0 and 3 alike`; or one holding `exit`, `exits`, `exited` or `exiting`, capitalised or not, with such a number or `non-zero` anywhere in the sentence, a code span included; standing alone is not being part of a longer word, number or decimal; a sentence holding such a number for another reason is kept too, since a code left out costs more than a sentence too many), leaves out every other sentence, then prints one closing line saying that `script-help.sh <name> --full` prints the whole entry; `--full` still prints the whole entry without that line, as the committed cases pin (one small case over a planted catalogue, its entry wrapped over several lines and holding one sentence of each of these forms: bold code, plain code with no exit word, `Exit`, `exiting`, a code inside a code span after an exit word, and `non-zero`, beside sentences that state no code: one with no number, one whose only number is part of a longer one, and one saying only `its exit code`) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 107 | 26 | 48 | 15733 | 437730 | 96565 | 0.44 | 430 | unknown | 0/5 | nothing-left |  |  | full |
| a sentence ending in closing markup, such as `.**`, ends a sentence of the short form, so the sentence after it is kept or left out on its own ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 67 | 24 | 48 | 9442 | 413320 | 82348 | 0.34 | 353 | unknown | 0/5 | nothing-left |  |  | full |
| An entry that is already shorter than its short form with the closing line would be is printed whole, as it stands in the catalogue and without that line (one small case over a planted catalogue) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 61 | 20 | 40 | 8851 | 319441 | 79838 | 0.32 | 348 | unknown | 0/5 | nothing-left |  |  | full |
| A full stop inside a code span, or one followed by a lowercase word (`e.g. a name`), ends no sentence of the short form, so a sentence holding one is printed whole or left out whole (one small case over a planted catalogue) ⟦criterion 1⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 116 | 28 | 50 | 16636 | 458916 | 120571 | 0.64 | 534 | 1/2 | 0/5 | nothing-left |  |  | full |
| An entry whose short form would be longer than 3,000 characters, closing line included, ends at its last whole sentence that fits, and its closing line says that exit codes were left out as well as naming `--full`; one within 3,000 keeps the plain closing line, as the earlier case pins (one small case over a planted catalogue) ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 97 | 25 | 46 | 14419 | 400804 | 91321 | 0.41 | 415 | unknown | 0/5 | nothing-left |  |  | full |
| An entry whose first sentence alone does not fit in the 3,000 characters prints its call with its arguments (the entry's first code span), then the closing line that says exit codes were left out (one small case over a planted catalogue) ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 78 | 30 | 56 | 11255 | 520806 | 109890 | 0.44 | 485 | unknown | 1/5 | structural-owed |  |  | full |
| For every entry of the real `skills/tdd/SCRIPTS.md`, `script-help.sh <name>` prints at most 3,000 characters, `seam-settle.sh`'s table included (one small case reading the names from the catalogue and reporting every name over the limit; it already holds once the earlier steps are in) ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 49 | 18 | 30 | 7641 | 362719 | 51002 | 0.24 | 145 | unknown | unknown | unknown |  |  | pin |
| `script-help.sh` with no argument exits 2 with the usage line `usage: script-help.sh <name> [--full]`, and the shim's header comment states the same usage (the no-argument case's exact line in `skills/tdd/scripts/tests/py/unit/test_script_help.py`) ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 59 | 22 | 40 | 8790 | 357246 | 108435 | 0.39 | 539 | unknown | 0/5 | nothing-left |  |  | full |
| The `script-help.sh` entry of `skills/tdd/SCRIPTS.md` states both forms: what the default prints (the call, the first sentence, the sentences that state an exit code, meaning a number 0 to 3 standing alone outside a code span, with or without an exit word, or an exit word in any form and capitalisation with such a number or `non-zero`, the closing line, the 3,000-character limit and what happens over it, a shorter entry printed whole, `seam-settle.sh`'s table kept) and that `--full` prints the whole entry, with its exit codes unchanged; no other entry and no code changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 54 | 18 | 28 | 8223 | 280109 | 48191 | 0.23 | 312 | n/a | n/a | n/a |  |  | full |
| `CLAUDE.md` states, under *Exit codes are the API*, that what a script prints stays in the caller's context: on success a few short lines, on a failure the first finding and the path of the full output, and the whole text only behind a flag; the file stays under the 6,000-byte cap of `skills/tdd/scripts/tests/py/unit/test_claude_md_byte_cap.py`, which is not raised, by moving the `make profile` and `make ceiling` rows of its *Commands* table to `operator/MAINTAINING.md`, their facts kept; *Merging* and *Force-pushing working branches* unchanged ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 14 | 26 | 6076 | 289803 | 48678 | 0.21 | 261 | n/a | n/a | n/a |  |  | full |
| `skills/tdd/SKILL.md#The scripts (this skill's `scripts/` directory)` carries its Requirements row SS3 as the issue rewords it; change: before calling a script whose arguments, output or exit codes the step at hand does not spell out, run `$S/script-help.sh <name>`, which prints the call and the exit codes, and add `--full` only when that does not answer the question; do not read or grep the whole file ⟦skill-edit⟧ ⟦criterion 4⟧ | 3 | 0 | 0 | 0 | 0 | 0 | 29 | 13 | 26 | 4047 | 219027 | 56334 | 0.20 | 73 | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — `USAGE` in `script_help.py` is used only by `main`; behaviour stays unchanged; a test file changes only to follow a name this refactoring moved or changed; no assertion line changes, not even to follow such a name; a refactoring that needs an assertion line changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 0 | 0 | 0 | 0 | 0 | 44 | 10 | 20 | 6202 | 208980 | 53496 | 0.22 | 114 | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_script_help.py::test_seam_settle_sh_prints_its_entry_then_the_seam_contract_table_4342: it checks only how the entry starts and the table after the first blank line, so `seam-settle.sh --full` printing the short form or a truncated entry would pass.; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 14 | 26 | 4927 | 246937 | 37314 | 0.17 | 340 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_script_help.py::test_main_without_full_cuts_a_short_form_over_3000_characters_at_a_sentence_and_says_exit_codes_left_out_6809: it measures the output with the trailing newline stripped and never lands on the boundary, so a default that prints 3,001 characters (3,000 plus the newline `print` adds, which the code allows) would pass.; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 0 | 0 | 0 | 0 | 24 | 6 | 12 | 3520 | 111241 | 19941 | 0.10 | 49 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_script_help.py::test_main_with_a_name_that_has_no_entry_in_scripts_md_exits_3_printing_nothing_on_stdout: it ignores stderr, so an unknown name that prints an error or traceback text there would pass, although the criterion says it prints nothing.; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 22 | 11 | 20 | 3020 | 172961 | 34549 | 0.13 | 328 | n/a | n/a | n/a |  |  | full |
| fix the bug a strengthened test found: POSSIBLE-BUG: skills/tdd/scripts/tests/py/unit/test_script_help.py::test_main_without_full_cuts_a_short_form_over_3000_characters_at_a_sentence_and_says_exit_codes_left_out_6809 expects at most 3000 characters of output, code yields 3001 ⟦diff-checked⟧ ⟦quality-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 12 | 22 | 5605 | 196453 | 43275 | 0.18 | 341 | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_script_help.py::test_main_with_a_name_prints_one_column_0_bullet_naming_that_script_and_no_other_entry, covered by kept skills/tdd/scripts/tests/py/unit/test_script_help.py::test_main_with_a_name_prints_exactly_that_scripts_entry_and_exits_0: already requires the exact `tick-ledger.sh` entry for the same call, which has only that one column-0 bullet; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 3 | 2 | 0 | 0 | 0 | 0 | 39 | 17 | 28 | 5621 | 252135 | 58943 | 0.23 | 304 | n/a | n/a | n/a |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: the default form is at most 3,000 characters at the exact boundary (a limit of 3,001 passes every case); UNPINNED: a standalone number above 3 does not make a sentence count as stating an exit code; UNPINNED: an entry exactly as long as its short form with the closing line is not "shorter", so it gets the short form ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 4 | 0 | 1 | 0 | 0 | 0 | 97 | 28 | 44 | 12255 | 436317 | 122607 | 0.73 | unknown | 2/2 | unknown | unknown |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: the default form is at most 3,000 characters at the exact boundary (the issue asks for it, so its code is taken out first, by a `SHORT_LIMIT` of 3001, and then built again test first by a step of its own); UNPINNED: a standalone number above 3 does not make a sentence count as stating an exit code (the issue asks for it, so its code is taken out first, by a number pattern of `[0-4]` in place of `[0-3]`, and then built again test first by a step of its own); UNPINNED: an entry exactly as long as its short form with the closing line is not "shorter", so it gets the short form (the issue asks for it, so its code is taken out first, by `<=` in place of `<` in that comparison, and then built again test first by a step of its own) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 51 | 18 | 30 | 6395 | 267888 | 72441 | 0.39 | 587 | 1/2 | unknown | unknown |  |  | full |
| fix what verify-branch rejected: UNPINNED: the default form is at most 3,000 characters at the exact boundary (the issue asks for it, so its code is taken out first, by a `SHORT_LIMIT` of 3001, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 74 | 23 | 42 | 10287 | 390129 | 104988 | 0.40 | 490 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a standalone number above 3 does not make a sentence count as stating an exit code (the issue asks for it, so its code is taken out first, by a number pattern of `[0-4]` in place of `[0-3]`, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 55 | 22 | 42 | 7706 | 364316 | 89227 | 0.34 | 448 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: an entry exactly as long as its short form with the closing line is not "shorter", so it gets the short form (the issue asks for it, so its code is taken out first, by `<=` in place of `<` in that comparison, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 10 | 2 | 1 | 0 | 0 | 0 | 151 | 56 | 106 | 20047 | 993299 | 190903 | 0.89 | 560 | 1/2 | 0/5 | nothing-left |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: a sentence whose exit word sits only inside a code span (for example "It ends with `exit 2`.") states an exit code and is kept by the default form. Searching for the exit word outside code spans only leaves every test green.; UNPINNED: `non-zero` in a sentence with no `exit` word does not count as stating an exit code. Counting it leaves every test green.; UNPINNED: the closing line says that `script-help.sh <name> --full` prints the whole entry (the words `Whole entry:`). Dropping those words leaves every test green, because the cases check only for the command.; UNPINNED: the kept sentences of the short form are joined by a single space. Joining them with newlines leaves every test green. ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 3 | 0 | 0 | 0 | 0 | 0 | 112 | 24 | 36 | 14407 | 414140 | 106257 | 0.74 | unknown | 1/2 | unknown | unknown |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: an exit word inside a code span makes a sentence state an exit code; UNPINNED: non-zero in a sentence with no exit word states no exit code; UNPINNED: the closing line says Whole entry before the --full command; UNPINNED: the kept sentences are joined by one space ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 72 | 14 | 28 | 10722 | 307691 | 54037 | 0.27 | 569 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: an exit word inside a code span makes a sentence state an exit code ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 63 | 22 | 42 | 8745 | 400036 | 97193 | 0.37 | 511 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: the closing line says Whole entry before the --full command ⟦branch-repair⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 60 | 25 | 46 | 8179 | 444283 | 107170 | 0.39 | 517 | unknown | 0/5 | nothing-left |  |  | full |
| delete the extra code of what verify-branch rejected: UNPINNED: the default output prints each kept sentence on its own line (`"\n".join` in `skills/tdd/scripts/veri/script_help.py` `main`) ⟦diff-checked⟧ ⟦branch-repair⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 8 | 16 | 3521 | 125464 | 32904 | 0.13 | 473 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: the default output prints each kept sentence on its own line (`"\n".join` in `skills/tdd/scripts/veri/script_help.py` `main`) ⟦branch-repair⟧ ⟦criterion 1⟧ | 7 | 2 | 0 | 0 | 0 | 0 | 106 | 33 | 60 | 14565 | 585505 | 172326 | 0.80 | 509 | 1/2 | 0/5 | nothing-left |  |  | full |
| `main` in `skills/tdd/scripts/veri/script_help.py` joins the kept sentences of the short form with one space in place of a newline, in both places it joins them, so that the next step builds the line breaks again test first; the closing line stays on a line of its own, no other behaviour changes, no test case changes and every existing case stays green ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 18 | 10 | 18 | 2598 | 135866 | 33520 | 0.12 | 433 | n/a | n/a | n/a |  |  | full |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `script-help.sh <name>` prints, in the entry's order, its first sentence (which opens with the call and its arguments) and every later sentence that states an exit code (one holding a number 0 to 3 standing alone outside a code span, bold or plain, with or without an exit word, as in `A **2** also means the supervisor died`, `A 3 with no leaf running` or `on 0 and 3 alike`; or one holding `exit`, `exits`, `exited` or `exiting`, capitalised or not, with such a number or `non-zero` anywhere in the sentence, a code span included; standing alone is not being part of a longer word, number or decimal; a sentence holding such a number for another reason is kept too, since a code left out costs more than a sentence too many), leaves out every other sentence, then prints one closing line saying that `script-help.sh <name> --full` prints the whole entry; `--full` still prints the whole entry without that line, as the committed cases pin (one small case over a planted catalogue, its entry wrapped over several lines and holding one sentence of each of these forms: bold code, plain code with no exit word, `Exit`, `exiting`, a code inside a code span after an exit word, and `non-zero`, beside sentences that state no code: one with no number, one whose only number is part of a longer one, and one saying only `its exit code`) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.08 |
| a sentence ending in closing markup, such as `.**`, ends a sentence of the short form, so the sentence after it is kept or left out on its own ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.07 |
| An entry that is already shorter than its short form with the closing line would be is printed whole, as it stands in the catalogue and without that line (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.06 |
| A full stop inside a code span, or one followed by a lowercase word (`e.g. a name`), ends no sentence of the short form, so a sentence holding one is printed whole or left out whole (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 11 | 0.06 |
| An entry whose short form would be longer than 3,000 characters, closing line included, ends at its last whole sentence that fits, and its closing line says that exit codes were left out as well as naming `--full`; one within 3,000 keeps the plain closing line, as the earlier case pins (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.06 |
| An entry whose first sentence alone does not fit in the 3,000 characters prints its call with its arguments (the entry's first code span), then the closing line that says exit codes were left out (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 119 | 0.16 |
| `script-help.sh` with no argument exits 2 with the usage line `usage: script-help.sh <name> [--full]`, and the shim's header comment states the same usage (the no-argument case's exact line in `skills/tdd/scripts/tests/py/unit/test_script_help.py`) ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.08 |
| fix what verify-branch rejected: UNPINNED: the default form is at most 3,000 characters at the exact boundary (the issue asks for it, so its code is taken out first, by a `SHORT_LIMIT` of 3001, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.07 |
| fix what verify-branch rejected: UNPINNED: a standalone number above 3 does not make a sentence count as stating an exit code (the issue asks for it, so its code is taken out first, by a number pattern of `[0-4]` in place of `[0-3]`, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| fix what verify-branch rejected: UNPINNED: an entry exactly as long as its short form with the closing line is not "shorter", so it gets the short form (the issue asks for it, so its code is taken out first, by `<=` in place of `<` in that comparison, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.07 |
| fix what verify-branch rejected: UNPINNED: an exit word inside a code span makes a sentence state an exit code ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.07 |
| fix what verify-branch rejected: UNPINNED: the closing line says Whole entry before the --full command ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| fix what verify-branch rejected: UNPINNED: the default output prints each kept sentence on its own line (`"\n".join` in `skills/tdd/scripts/veri/script_help.py` `main`) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.08 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `script-help.sh <name>` prints, in the entry's order, its first sentence (which opens with the call and its arguments) and every later sentence that states an exit code (one holding a number 0 to 3 standing alone outside a code span, bold or plain, with or without an exit word, as in `A **2** also means the supervisor died`, `A 3 with no leaf running` or `on 0 and 3 alike`; or one holding `exit`, `exits`, `exited` or `exiting`, capitalised or not, with such a number or `non-zero` anywhere in the sentence, a code span included; standing alone is not being part of a longer word, number or decimal; a sentence holding such a number for another reason is kept too, since a code left out costs more than a sentence too many), leaves out every other sentence, then prints one closing line saying that `script-help.sh <name> --full` prints the whole entry; `--full` still prints the whole entry without that line, as the committed cases pin (one small case over a planted catalogue, its entry wrapped over several lines and holding one sentence of each of these forms: bold code, plain code with no exit word, `Exit`, `exiting`, a code inside a code span after an exit word, and `non-zero`, beside sentences that state no code: one with no number, one whose only number is part of a longer one, and one saying only `its exit code`) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| a sentence ending in closing markup, such as `.**`, ends a sentence of the short form, so the sentence after it is kept or left out on its own ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| An entry that is already shorter than its short form with the closing line would be is printed whole, as it stands in the catalogue and without that line (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| A full stop inside a code span, or one followed by a lowercase word (`e.g. a name`), ends no sentence of the short form, so a sentence holding one is printed whole or left out whole (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| An entry whose short form would be longer than 3,000 characters, closing line included, ends at its last whole sentence that fits, and its closing line says that exit codes were left out as well as naming `--full`; one within 3,000 keeps the plain closing line, as the earlier case pins (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| An entry whose first sentence alone does not fit in the 3,000 characters prints its call with its arguments (the entry's first code span), then the closing line that says exit codes were left out (one small case over a planted catalogue) ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| `script-help.sh` with no argument exits 2 with the usage line `usage: script-help.sh <name> [--full]`, and the shim's header comment states the same usage (the no-argument case's exact line in `skills/tdd/scripts/tests/py/unit/test_script_help.py`) ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: the default form is at most 3,000 characters at the exact boundary (the issue asks for it, so its code is taken out first, by a `SHORT_LIMIT` of 3001, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a standalone number above 3 does not make a sentence count as stating an exit code (the issue asks for it, so its code is taken out first, by a number pattern of `[0-4]` in place of `[0-3]`, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: an entry exactly as long as its short form with the closing line is not "shorter", so it gets the short form (the issue asks for it, so its code is taken out first, by `<=` in place of `<` in that comparison, and then built again test first by a step of its own) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: an exit word inside a code span makes a sentence state an exit code ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: the closing line says Whole entry before the --full command ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: the default output prints each kept sentence on its own line (`"\n".join` in `skills/tdd/scripts/veri/script_help.py` `main`) ⟦branch-repair⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 14 | ? | ? | nothing-left 12, nothing-structural 1, structural-owed 1 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 75 | 63 | 62 | 47 | 0 | 66 | 48 | 0 | 65 | 48 | 0 | 66 | 65 | 49 | 0 | 69 | 51 | 0 | 71 | 52 | 0 | 69 | 71 | 69 | 49 | 0 | 68 | 70 | 68 | 68 | 71 | 71 | 69 | 67 | 72 | 70 | 72 | 63 | 64 | 101 | 89 | 90 | 87 | 96 | 108 | 101 | 93 | 91 | 87 | 0 | 92 | 72 | 0 | 91 | 71 | 0 | 90 | 92 | 101 | 107 | 99 | 97 | 92 | 0 | 101 | 79 | 0 | 111 | 102 | 100 | 93 | 95 | 70 | 0 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 5 | 4 | 5 | 8 | 7 | 7 | 8 | 0 | 8 | 7 | 8 | 8 | 0 | 8 | 8 | 8 | 8 | 0 | 8 | 8 | 8 | 8 | 8 | 9 | 0 | 9 | 8 | 8 | 9 | 8 | 9 | 9 | 9 | 9 | 0 | 5 | 6 | 8 | 8 | 9 | 8 | 46 | 27 | 45 | 39 | 46 | 2 | 46 | 7 | 3 | 118 | 2 | 121 | 6 | 117 | 2 | 116 | 149 | 4 | 3 | 152 | 4 | 8 | 9 | 153 | 4 | 4 | 9 | 8 | 0 | 4 | 3 | 9 | 8 | 0 | 4 | 3 | 3 | 4 | 9 | 8 | 0 | 8 | 10 | 9 | 51 | 3 | 4 | 10 | 51 | 183 | 3 | 3 | 9 | 9 | 0 | 4 | 4 | 9 | 11 | 0 | 4 | 172 | 3 | 3 | 9 | 157 | 4 | 5 | 10 | 8 | 0 |
| target | 1 | 2 | 2 | 2 | 2 | 2 | 2 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 4 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 4 | 4 | 0 | 0 | 0 | 0 | 404 |
| baseline | 4 | 4 | 0 | 0 | 0 | 0 | 302 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 80 |
| push | 49 | 49 | 0 | 0 | 0 | 0 | 103 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 13 | 13 | 0 | 0 | 0 | 0 | 584 |
| rebase | 21 | 4 | 1 | 6 | 10 | 0 | 65 |
| structural | 4 | 4 | 0 | 0 | 0 | 0 | 327 |
| branch-checks | 6 | 6 | 0 | 0 | 0 | 0 | 365 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 859 | 1460 | 408432 | 21881233 | 3823715 | 25.50 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

Green rejects by route: none

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 65 | 629359 | 423232 | 130 |
| verifier | claude-sonnet-5-6 | 56 | 721601 | 363712 | 112 |
| developer | claude-opus-5-6 | 8 | 110218 | 12290 | 16 |
| grader | claude-sonnet-5-5 | 4 | 8478 | 7530 | 8 |
| author | claude-sonnet-5-6 | 1 | 5237 | 6610 | 2 |

Gradings: 2, PASS 1, REJECT 1, cost $0.04, efforts default
