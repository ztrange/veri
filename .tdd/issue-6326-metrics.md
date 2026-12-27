### 📊 Metrics — issue 6326

Wall time for the issue: 43839 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 2 s, excluded from it.
Steps done: 77 of 77 planned.
GitHub calls: 1146; largest kinds: GET repos/{owner}/{repo}/issues/{n} 231, POST repos/{owner}/{repo}/issues/{n}/comments 120, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 107
Outcome: the run landed — its draft PR is https://github.com/ztrange/veri/pull/6512.
Lane: ready-for-agent
Bail: 1798368544 branch-rejected
Bail: 1798373015 branch-rejected
Bail: 1798377429 branch-rejected
Bail: 1798379304 branch-rejected
Suite flakes: skills/tdd/scripts/tests/py/unit/test_pid_file.py::test_ancestors_names_this_process_and_every_parent_up_to_pid_1.
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $39.19 over 690 turns, in 19 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22136 tokens, largest 209263 tokens
Conductor context: first turn 22136 tokens, largest 157919 tokens
Conductor context: first turn 22136 tokens, largest 139731 tokens
Conductor context: first turn 22136 tokens, largest 76500 tokens
Conductor context: first turn 22136 tokens, largest 190272 tokens
Conductor context: first turn 22136 tokens, largest 200010 tokens
Conductor context: first turn 22136 tokens, largest 165918 tokens
Conductor context: first turn 22136 tokens, largest 177468 tokens
Conductor context: first turn 22136 tokens, largest 163472 tokens
Conductor context: first turn 22136 tokens, largest 132116 tokens
Conductor context: first turn 22136 tokens, largest 140403 tokens
Conductor context: first turn 22136 tokens, largest 177513 tokens
Conductor context: first turn 22136 tokens, largest 137366 tokens
Conductor context: first turn 22136 tokens, largest 133009 tokens
Conductor context: first turn 22136 tokens, largest 238293 tokens
Conductor context: first turn 22133 tokens, largest 150161 tokens
Conductor context: first turn 22133 tokens, largest 171792 tokens
Conductor context: first turn 22133 tokens, largest 156829 tokens
Conductor context: first turn 22133 tokens, largest 93658 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.11 | 22136 |
| 2 | $-0.19 | 28326 |
| 3 | $-0.27 | 31582 |
| 4 | $-0.07 | 41716 |
| 5 | $0.53 | 70936 |
| 6 | $0.47 | 96869 |
| 7 | $0.66 | 127832 |
| 8 | $0.42 | 149090 |
| 9 | $0.65 | 177237 |
| 10 | $0.21 | 189119 |
| 11 | $0.03 | 194263 |
| 12 | $-0.04 | 197054 |
| 13 | $0.07 | 203306 |
| 14 | $0.03 | 207892 |
| 15 | $-0.06 | 209263 |
| 16 | $-0.23 | 22136 |
| 17 | $-0.05 | 28305 |
| 18 | $-0.08 | 33084 |
| 19 | $0.43 | 54985 |
| 20 | $0.01 | 61324 |
| 21 | $-0.12 | 63038 |
| 22 | $0.22 | 76273 |
| 23 | $0.35 | 93106 |
| 24 | $0.41 | 110986 |
| 25 | $0.38 | 127129 |
| 26 | $0.05 | 131190 |
| 27 | $0.00 | 133680 |
| 28 | $0.11 | 139323 |
| 29 | $-0.02 | 140822 |
| 30 | $0.19 | 149013 |
| 31 | $-0.02 | 149761 |
| 32 | $0.05 | 152845 |
| 33 | $0.09 | 157045 |
| 34 | $-0.01 | 157919 |
| 35 | $-0.18 | 22136 |
| 36 | $-0.03 | 27188 |
| 37 | $-0.01 | 32823 |
| 38 | $0.20 | 44801 |
| 39 | $-0.07 | 47616 |
| 40 | $0.25 | 60690 |
| 41 | $-0.03 | 63717 |
| 42 | $0.06 | 69938 |
| 43 | $0.16 | 78713 |
| 44 | $0.06 | 84035 |
| 45 | $0.00 | 87025 |
| 46 | $0.34 | 101247 |
| 47 | $0.14 | 108001 |
| 48 | $0.00 | 109698 |
| 49 | $0.00 | 111360 |
| 50 | $0.41 | 126575 |
| 51 | $0.12 | 131548 |
| 52 | $0.01 | 132287 |
| 53 | $0.08 | 135785 |
| 54 | $0.08 | 138802 |
| 55 | $0.02 | 139731 |
| 56 | $0.03 | 22136 |
| 57 | $0.20 | 27698 |
| 58 | $0.17 | 31917 |
| 59 | $0.86 | 59006 |
| 60 | $0.12 | 60020 |
| 61 | $0.33 | 67856 |
| 62 | $0.26 | 73112 |
| 63 | $0.19 | 75773 |
| 64 | $0.14 | 76500 |
| 65 | $-0.20 | 22136 |
| 66 | $-0.08 | 26864 |
| 67 | $-0.07 | 31354 |
| 68 | $0.49 | 54202 |
| 69 | $0.01 | 60323 |
| 70 | $-0.12 | 61422 |
| 71 | $0.00 | 66827 |
| 72 | $-0.05 | 70106 |
| 73 | $0.01 | 75099 |
| 74 | $-0.02 | 78964 |
| 75 | $0.19 | 89558 |
| 76 | $0.06 | 95666 |
| 77 | $-0.06 | 97169 |
| 78 | $-0.03 | 99315 |
| 79 | $0.04 | 104082 |
| 80 | $0.03 | 108247 |
| 81 | $0.03 | 111936 |
| 82 | $0.34 | 126110 |
| 83 | $0.18 | 134086 |
| 84 | $0.76 | 161182 |
| 85 | $0.18 | 167217 |
| 86 | $0.06 | 169287 |
| 87 | $0.17 | 174655 |
| 88 | $0.07 | 176687 |
| 89 | $0.16 | 181399 |
| 90 | $0.21 | 187555 |
| 91 | $0.11 | 190272 |
| 92 | $-0.18 | 22136 |
| 93 | $-0.02 | 27857 |
| 94 | $-0.02 | 32926 |
| 95 | $0.21 | 45526 |
| 96 | $0.15 | 55445 |
| 97 | $-0.10 | 56677 |
| 98 | $-0.09 | 57955 |
| 99 | $-0.10 | 59032 |
| 100 | $-0.08 | 60659 |
| 101 | $0.21 | 71629 |
| 102 | $0.17 | 80991 |
| 103 | $-0.06 | 82143 |
| 104 | $0.06 | 87513 |
| 105 | $-0.03 | 89153 |
| 106 | $-0.07 | 89668 |
| 107 | $-0.01 | 92233 |
| 108 | $-0.04 | 93416 |
| 109 | $-0.05 | 94209 |
| 110 | $0.03 | 97823 |
| 111 | $-0.04 | 98798 |
| 112 | $-0.01 | 100916 |
| 113 | $-0.04 | 101680 |
| 114 | $-0.04 | 102464 |
| 115 | $-0.05 | 103055 |
| 116 | $-0.04 | 103810 |
| 117 | $-0.04 | 104375 |
| 118 | $0.28 | 115858 |
| 119 | $0.00 | 117191 |
| 120 | $0.36 | 130560 |
| 121 | $0.06 | 133400 |
| 122 | $0.47 | 149649 |
| 123 | $0.17 | 154892 |
| 124 | $0.16 | 159598 |
| 125 | $0.14 | 163667 |
| 126 | $0.06 | 164749 |
| 127 | $0.13 | 167912 |
| 128 | $0.15 | 171878 |
| 129 | $0.67 | 192895 |
| 130 | $0.12 | 194549 |
| 131 | $0.11 | 195737 |
| 132 | $0.17 | 198890 |
| 133 | $0.12 | 200010 |
| 134 | $0.22 | 22136 |
| 135 | $-0.11 | 27722 |
| 136 | $-0.07 | 34468 |
| 137 | $-0.14 | 38333 |
| 138 | $0.39 | 59676 |
| 139 | $0.14 | 71972 |
| 140 | $0.58 | 98037 |
| 141 | $-0.05 | 101817 |
| 142 | $0.07 | 109229 |
| 143 | $-0.05 | 112600 |
| 144 | $0.08 | 119797 |
| 145 | $0.31 | 134628 |
| 146 | $0.04 | 139399 |
| 147 | $0.21 | 149851 |
| 148 | $0.20 | 159581 |
| 149 | $0.07 | 163983 |
| 150 | $-0.01 | 165918 |
| 151 | $-0.22 | 22136 |
| 152 | $-0.13 | 24957 |
| 153 | $-0.05 | 30165 |
| 154 | $0.26 | 45671 |
| 155 | $-0.15 | 46873 |
| 156 | $-0.05 | 51042 |
| 157 | $0.08 | 59429 |
| 158 | $0.13 | 69315 |
| 159 | $0.04 | 75445 |
| 160 | $-0.08 | 77160 |
| 161 | $0.20 | 88488 |
| 162 | $0.20 | 98928 |
| 163 | $-0.02 | 101720 |
| 164 | $0.02 | 105717 |
| 165 | $0.08 | 111187 |
| 166 | $0.53 | 131552 |
| 167 | $0.35 | 144943 |
| 168 | $0.17 | 151805 |
| 169 | $0.32 | 163207 |
| 170 | $0.08 | 166137 |
| 171 | $0.15 | 170994 |
| 172 | $0.11 | 174340 |
| 173 | $0.08 | 176583 |
| 174 | $0.04 | 177468 |
| 175 | $-0.21 | 22136 |
| 176 | $-0.13 | 24933 |
| 177 | $0.20 | 38519 |
| 178 | $-0.08 | 42219 |
| 179 | $-0.01 | 48038 |
| 180 | $0.19 | 60243 |
| 181 | $0.29 | 75287 |
| 182 | $-0.04 | 78316 |
| 183 | $0.06 | 84655 |
| 184 | $-0.07 | 86206 |
| 185 | $0.08 | 92863 |
| 186 | $0.05 | 98058 |
| 187 | $0.18 | 107494 |
| 188 | $0.03 | 111090 |
| 189 | $0.54 | 131779 |
| 190 | $0.33 | 144591 |
| 191 | $0.15 | 150451 |
| 192 | $0.13 | 155568 |
| 193 | $0.08 | 158654 |
| 194 | $0.03 | 159972 |
| 195 | $0.06 | 162216 |
| 196 | $0.04 | 163472 |
| 197 | $-0.22 | 22136 |
| 198 | $-0.04 | 28248 |
| 199 | $0.03 | 36534 |
| 200 | $0.32 | 53804 |
| 201 | $-0.06 | 57663 |
| 202 | $0.30 | 73071 |
| 203 | $0.71 | 101639 |
| 204 | $-0.04 | 103865 |
| 205 | $-0.08 | 104624 |
| 206 | $0.08 | 110351 |
| 207 | $0.04 | 114893 |
| 208 | $0.25 | 125747 |
| 209 | $-0.03 | 126929 |
| 210 | $0.06 | 131102 |
| 211 | $-0.03 | 132116 |
| 212 | $-0.26 | 22136 |
| 213 | $-0.19 | 24326 |
| 214 | $0.16 | 37877 |
| 215 | $-0.04 | 44199 |
| 216 | $1.25 | 93486 |
| 217 | $0.25 | 106548 |
| 218 | $0.19 | 117263 |
| 219 | $-0.01 | 120771 |
| 220 | $-0.03 | 123409 |
| 221 | $0.01 | 127130 |
| 222 | $-0.04 | 128847 |
| 223 | $0.09 | 135043 |
| 224 | $0.02 | 138752 |
| 225 | $-0.03 | 140403 |
| 226 | $-0.29 | 22136 |
| 227 | $-0.06 | 29714 |
| 228 | $0.19 | 45429 |
| 229 | $0.03 | 54817 |
| 230 | $-0.12 | 58873 |
| 231 | $0.15 | 71517 |
| 232 | $0.78 | 104627 |
| 233 | $0.02 | 110822 |
| 234 | $0.05 | 117730 |
| 235 | $0.37 | 134975 |
| 236 | $0.43 | 153441 |
| 237 | $0.03 | 157377 |
| 238 | $0.18 | 166294 |
| 239 | $-0.01 | 168223 |
| 240 | $0.01 | 170991 |
| 241 | $0.09 | 176305 |
| 242 | $-0.02 | 177513 |
| 243 | $-0.18 | 22136 |
| 244 | $0.00 | 28288 |
| 245 | $-0.09 | 31155 |
| 246 | $0.14 | 41709 |
| 247 | $0.52 | 64004 |
| 248 | $0.21 | 75216 |
| 249 | $-0.04 | 77258 |
| 250 | $-0.04 | 79513 |
| 251 | $0.02 | 83273 |
| 252 | $-0.02 | 85891 |
| 253 | $0.00 | 88630 |
| 254 | $0.38 | 104433 |
| 255 | $0.15 | 111457 |
| 256 | $-0.02 | 112447 |
| 257 | $0.14 | 118778 |
| 258 | $0.18 | 125893 |
| 259 | $0.04 | 128354 |
| 260 | $0.00 | 129092 |
| 261 | $0.15 | 134841 |
| 262 | $0.02 | 136206 |
| 263 | $0.03 | 137366 |
| 264 | $-0.17 | 22136 |
| 265 | $-0.10 | 24651 |
| 266 | $0.09 | 33236 |
| 267 | $0.35 | 50357 |
| 268 | $-0.10 | 51329 |
| 269 | $-0.09 | 52570 |
| 270 | $0.01 | 57223 |
| 271 | $0.05 | 63032 |
| 272 | $0.22 | 74189 |
| 273 | $0.05 | 78928 |
| 274 | $0.15 | 86900 |
| 275 | $0.05 | 90976 |
| 276 | $0.05 | 95056 |
| 277 | $0.44 | 111724 |
| 278 | $0.07 | 115492 |
| 279 | $0.06 | 118498 |
| 280 | $0.05 | 121307 |
| 281 | $0.07 | 124403 |
| 282 | $0.06 | 127273 |
| 283 | $0.16 | 133009 |
| 284 | $-0.25 | 22136 |
| 285 | $-0.07 | 28290 |
| 286 | $-0.08 | 33919 |
| 287 | $0.11 | 45326 |
| 288 | $-0.13 | 48254 |
| 289 | $0.14 | 60015 |
| 290 | $-0.11 | 63048 |
| 291 | $0.04 | 70531 |
| 292 | $0.07 | 78861 |
| 293 | $-0.06 | 82427 |
| 294 | $0.28 | 97214 |
| 295 | $0.27 | 110932 |
| 296 | $-0.06 | 112848 |
| 297 | $-0.06 | 114826 |
| 298 | $-0.06 | 116661 |
| 299 | $-0.03 | 119261 |
| 300 | $0.11 | 126593 |
| 301 | $-0.02 | 129303 |
| 302 | $0.14 | 136964 |
| 303 | $0.15 | 144500 |
| 304 | $0.06 | 148988 |
| 305 | $0.17 | 156510 |
| 306 | $0.18 | 164521 |
| 307 | $0.43 | 180139 |
| 308 | $0.34 | 191888 |
| 309 | $0.05 | 193453 |
| 310 | $0.06 | 195391 |
| 311 | $0.07 | 197326 |
| 312 | $0.06 | 199246 |
| 313 | $0.07 | 201007 |
| 314 | $0.04 | 201949 |
| 315 | $0.09 | 204367 |
| 316 | $0.57 | 222763 |
| 317 | $0.11 | 224727 |
| 318 | $0.21 | 229862 |
| 319 | $0.08 | 230709 |
| 320 | $0.09 | 231859 |
| 321 | $0.26 | 238293 |
| 322 | $0.28 | 22133 |
| 323 | $-0.04 | 28296 |
| 324 | $-0.15 | 30073 |
| 325 | $0.21 | 43921 |
| 326 | $0.07 | 52661 |
| 327 | $-0.11 | 54665 |
| 328 | $-0.11 | 56718 |
| 329 | $0.13 | 66391 |
| 330 | $0.13 | 75910 |
| 331 | $0.10 | 83825 |
| 332 | $0.34 | 99495 |
| 333 | $-0.01 | 102472 |
| 334 | $0.77 | 131458 |
| 335 | $0.01 | 133390 |
| 336 | $-0.02 | 134429 |
| 337 | $-0.01 | 135725 |
| 338 | $0.00 | 137376 |
| 339 | $0.22 | 146447 |
| 340 | $0.00 | 147288 |
| 341 | $0.03 | 149247 |
| 342 | $0.00 | 150161 |
| 343 | $0.26 | 22133 |
| 344 | $-0.07 | 27996 |
| 345 | $0.08 | 38332 |
| 346 | $-0.11 | 41654 |
| 347 | $-0.04 | 47362 |
| 348 | $-0.02 | 53211 |
| 349 | $0.03 | 60684 |
| 350 | $-0.09 | 63633 |
| 351 | $-0.07 | 67223 |
| 352 | $0.17 | 78437 |
| 353 | $0.01 | 83965 |
| 354 | $0.06 | 90775 |
| 355 | $0.07 | 97607 |
| 356 | $-0.04 | 100490 |
| 357 | $0.04 | 105643 |
| 358 | $1.16 | 148319 |
| 359 | $0.08 | 152411 |
| 360 | $0.05 | 155509 |
| 361 | $0.43 | 171061 |
| 362 | $0.00 | 171792 |
| 363 | $-0.19 | 22133 |
| 364 | $-0.03 | 27177 |
| 365 | $-0.05 | 31463 |
| 366 | $0.21 | 44148 |
| 367 | $0.06 | 51423 |
| 368 | $-0.09 | 52898 |
| 369 | $0.00 | 57559 |
| 370 | $0.06 | 64119 |
| 371 | $0.10 | 71335 |
| 372 | $-0.05 | 73643 |
| 373 | $-0.07 | 74717 |
| 374 | $-0.06 | 76546 |
| 375 | $0.17 | 85375 |
| 376 | $0.10 | 91743 |
| 377 | $0.05 | 96164 |
| 378 | $0.04 | 99993 |
| 379 | $0.01 | 102583 |
| 380 | $0.05 | 106702 |
| 381 | $0.66 | 130511 |
| 382 | $0.60 | 151146 |
| 383 | $0.13 | 155303 |
| 384 | $0.06 | 156829 |
| 385 | $0.03 | 22133 |
| 386 | $0.18 | 27043 |
| 387 | $0.09 | 28796 |
| 388 | $0.44 | 41999 |
| 389 | $0.11 | 43549 |
| 390 | $0.10 | 44674 |
| 391 | $0.17 | 48249 |
| 392 | $0.14 | 50648 |
| 393 | $0.24 | 56123 |
| 394 | $0.54 | 71175 |
| 395 | $0.22 | 74799 |
| 396 | $0.52 | 88283 |
| 397 | $0.18 | 89850 |
| 398 | $0.25 | 93658 |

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
| between | 348 | 30.14 |
| plan | 7 | 2.96 |
| untimed | 292 | 0.00 |
| refactor-loop | 20 | 3.71 |
| develop-green | 4 | 0.05 |
| verify-refactor | 1 | 0.01 |
| verify-diff | 1 | 0.04 |
| verify-green | 2 | 0.22 |
| push | 1 | -0.07 |
| revise-refactor | 1 | -0.04 |
| develop-red | 4 | 0.51 |
| structural | 4 | 0.48 |
| develop-cover | 1 | 0.67 |
| verify-branch | 3 | 0.31 |
| rebase | 1 | 0.18 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-5, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| contradiction | 19 | 0 | 0 | 0 | 174 | 134 | 19 | 38 | 18982 | 15046 | 180798 | 0.64 |
| plan | 14 | 11 | 3 | 0 | 794 | 685 | 152 | 198 | 102728 | 7380587 | 1341395 | 5.12 |
| red | 100 | 28 | 1 | 0 | 5271 | 2129 | 833 | 1360 | 319870 | 17712103 | 3276443 | 13.78 |
| green | 57 | 26 | 1 | 0 | 5217 | 1385 | 521 | 780 | 207943 | 10887273 | 1873140 | 8.19 |
| refactor | 33 | 5 | 1 | 0 | 1303 | 678 | 193 | 308 | 100311 | 3696063 | 1038408 | 4.05 |
| pin | 39 | 39 | 0 | 0 | 766 | 403 | 169 | 310 | 58891 | 2537138 | 753619 | 2.73 |
| diff | 21 | 10 | 0 | 0 | 2574 | 519 | 191 | 302 | 80111 | 3756336 | 619309 | 2.73 |
| prose | 5 | 0 | 0 | 0 | 77 | 67 | 5 | 10 | 11151 | 18554 | 49904 | 0.24 |
| skill-edit | 1 | 0 | 0 | 0 | 165 | 41 | 10 | 18 | 6397 | 406942 | 63437 | 0.26 |
| trace-rows | 1 | 0 | 0 | 0 | 27 | 24 | 8 | 10 | 3590 | 83956 | 35951 | 0.13 |
| predicate | 13 | 0 | 0 | 0 | 130 | 103 | 46 | 92 | 14119 | 660260 | 188694 | 0.68 |
| cover | 11 | 0 | 0 | 0 | 257 | 153 | 70 | 134 | 22370 | 1370613 | 256782 | 1.00 |
| structural | 11 | 0 | 0 | 0 | 427 | 209 | 88 | 172 | 31606 | 2002316 | 274386 | 1.20 |
| transform | 9 | 9 | 0 | 0 | 642 | 106 | 51 | 92 | 15433 | 736761 | 139099 | 0.58 |
| red-supersede | 1 | 0 | 0 | 0 | 71 | 40 | 11 | 16 | 6636 | 301667 | 54692 | 0.23 |
| test-quality | 1 | 0 | 0 | 0 | 74 | 72 | 12 | 12 | 11818 | 403747 | 170524 | 0.58 |
| branch | 9 | 1 | 8 | 0 | 3353 | 767 | 190 | 216 | 116756 | 7333667 | 1190069 | 4.88 |
| rebase | 2 | 1 | 0 | 0 | 507 | 72 | 23 | 44 | 11163 | 563908 | 82876 | 0.38 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| red | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| green | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| refactor | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 8 | 8 | 0 | 0 | 0 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verifier | claude-sonnet-5-6 | 145 | 130 | 14 | 0 | 11777 | 3342 | 1064 | 1564 | 500077 | 25585591 | 5463244 | 21.22 |
| developer | claude-sonnet-5-6 | 165 | 0 | 0 | 0 | 8981 | 3682 | 1389 | 2330 | 558676 | 31849214 | 5390320 | 22.41 |
| developer | claude-opus-5-6 | 12 | 0 | 0 | 0 | 655 | 321 | 105 | 152 | 44592 | 1991590 | 441823 | 2.63 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 1 | 1 | 0 |
| claude-sonnet-5-6 | 1 | 1 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| contradiction | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| red | 275 | 0.76 | 0 | 0.00 |
| green | 221 | 0.71 | 0 | 0.00 |
| refactor | 322 | 0.65 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| prose | 0 | 0.00 | 0 | 0.00 |
| skill-edit | 0 | 0.00 | 0 | 0.00 |
| trace-rows | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 0 | 0.00 | 0 | 0.00 |
| red-supersede | 0 | 0.00 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |
| rebase | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| `legacy-functions.sh <n>` exits 2 with one stderr line, no probe run and no `.tdd/issue-<n>-legacy` written, when the leaf's report in `.tdd/develop-legacy.out` (read as `extract_result.py` reads a leaf's output) cannot be read; one parametrized case over no such file, a report with no `FUNCTION:` line, a `FUNCTION:` line that is neither `none` nor `<file> | <symbol> | watched` or `legacy`, and a `legacy` function followed by no readable `MUTATION: <file> | <old> | <new>` line; the new script comes with its no-argument usage line and exit 2, its entry in `skills/tdd/SCRIPTS.md` and its line in `skills/tdd/scripts/veri/README.md` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 151 | 50 | 70 | 22985 | 1062258 | 158849 | 0.73 | 656 | unknown | 0/5 | nothing-left |  |  | full |
| `legacy-functions.sh <n>` exits 3 when the report names no legacy function, and leaves an empty `.tdd/issue-<n>-legacy` behind as the sign that the run has looked; one parametrized case over `FUNCTION: none` and a report whose every function is `watched` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 71 | 35 | 48 | 11050 | 502678 | 110575 | 0.44 | 522 | unknown | 0/5 | nothing-left |  |  | full |
| `legacy-functions.sh <n>` exits 0 and writes `.tdd/issue-<n>-legacy`, one `<file> | <symbol>` line per function the report calls `legacy` whose breaks all stay unnoticed, a `watched` function of the same report not in it ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 105 | 37 | 60 | 15167 | 640949 | 139403 | 0.56 | 637 | unknown | 0/5 | nothing-left |  |  | full |
| `legacy-functions.sh <n>` runs every break of each `legacy` function again through `mutation-probe.sh` with the all-tier command `detect-test-command.sh --tier all` gives, and a function with one killed break is watched: it is left out of `.tdd/issue-<n>-legacy` while a function whose breaks all survive stays in; the case tells the all-tier command from the fast one ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 125 | 35 | 64 | 17738 | 833495 | 161786 | 0.67 | 728 | unknown | 0/5 | nothing-left |  |  | full |
| `legacy-functions.sh <n>` exits 3, leaving an empty `.tdd/issue-<n>-legacy`, when every function the report calls `legacy` had a break killed on the second run ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 20 | 4248 | 216900 | 49624 | 0.19 | 198 | unknown | unknown | unknown |  |  | pin |
| `legacy-functions.sh <n>` exits 2, writing no `.tdd/issue-<n>-legacy`, when a break of a `legacy` function gets no answer; one parametrized case over a break `mutation-probe.sh` answers 2 and a break whose old text is not found exactly once in its file ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 26 | 46 | 11498 | 440617 | 114031 | 0.44 | 422 | unknown | 0/5 | nothing-left |  |  | full |
| `legacy-functions.sh <n>` exits 2 with a stderr line naming the path, no probe run and no `.tdd/issue-<n>-legacy` written, when `git status --porcelain` lists anything, since the leaf left the working tree changed; one parametrized case over a modified tracked file and an untracked `<file>.orig` ⟦criterion 2⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 179 | 52 | 90 | 26263 | 1076004 | 226422 | 0.94 | 569 | unknown | 0/5 | nothing-left |  |  | full |
| `scope-check.sh` exits 1, its stderr naming the file and symbol, when `.tdd/issue-<n>-legacy` beside the ledger names a function that no `⟦phases: seam,surround⟧` step has as its region, the region being the step's text before its first ` through `, which has to hold both the file and the symbol as whole words; no `plan` event is written; one parametrized case over a ledger with no such step, one whose step names another function of the same file, one whose symbol only begins like the recorded one, one naming the function only as its seam after ` through `, and one where only an ordinary step names the function ⟦criterion 3⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 166 | 62 | 80 | 26163 | 992226 | 183643 | 0.82 | 617 | unknown | 2/5 | structural-owed |  |  | full |
| `scope-check.sh` passes silently, as today, when every function `.tdd/issue-<n>-legacy` names is the region of a `⟦phases: seam,surround⟧` step with its whole group, and when that record is empty; one parametrized case over the two ⟦passes-at-base⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 12 | 22 | 3857 | 226066 | 41974 | 0.17 | 169 | unknown | unknown | unknown |  |  | pin |
| The older cases that pin the phases of `build-develop-prompt.sh` accept a phase `legacy`, standing right after `test-quality` in the phase list, beside today's list: the first case of `skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py` takes the usage line and the unknown-phase message with or without it, the two `build-develop-prompt.sh` checksums in `USAGE` of `skills/tdd/scripts/tests/py/unit/test_emitted_text.py` each become the pair of today's and the one with it, and `develop_argvs` in `skills/tdd/scripts/tests/py/unit/test_rendered_prompt_script_paths.py` gives that phase the spec, the test command and a readable ledger file, in that order, and no step text; every case stays green on the unchanged code, nothing else they assert is loosened, no case is added and no production file changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 16 | 28 | 9174 | 389388 | 69342 | 0.30 | 306 | n/a | n/a | n/a |  |  | full |
| `build-develop-prompt.sh legacy <spec-file> <test-cmd> <ledger-file>` renders `skills/tdd/scripts/prompts/develop-legacy.md`, created here with the shared slot, the spec, the whole plan read from the ledger file and the test command in it, and a declared report format of `FUNCTION:` and `MUTATION:` lines with no suite owed; it takes no step text, as `test-quality` takes none, and stands right after `test-quality` in the phase list; the same step adds the `## skills/tdd/scripts/prompts/develop-legacy.md` section, holding this issue's three DL rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 161 | 66 | 80 | 25825 | 1427126 | 242771 | 1.01 | 666 | unknown | 0/5 | nothing-left |  |  | full |
| The older cases of `skills/tdd/scripts/tests/py/unit/test_plan_publish.py` let a legacy look be added for plans that need one: the steps of the file's `LEDGER` constant and the two steps in its `Fake`'s `ledger-steps.sh` answer both carry `⟦diff-checked⟧`, the answer's kind column included, so a plan of theirs calls for no look; for the cases that write a ledger of their own, `Fake` answers a `legacy-functions.sh` run as that script's exit 3 by default, which `detach-command.sh wait` gives as exit 1 with `3` printed; the preflight record its fixture writes gains `full_cmd=make test`; and `NAMED_ELSEWHERE` lists, each with its reason, the scripts the look will call and `PLAN.md` does not name yet: `build-develop-prompt.sh`, `run-leaf.sh`, `detach-command.sh` and `legacy-functions.sh`; every case stays green on the unchanged code, no assertion is loosened, no case is added and no production file changes ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 21 | 28 | 8153 | 365723 | 57963 | 0.26 | 228 | n/a | n/a | n/a |  |  | full |
| `plan-publish.sh`, after its plan commit and before it launches `verdict-plan`, launches one `develop-legacy` leaf when any step of the plan is none of `⟦diff-checked⟧`, `⟦skill-edit⟧` and `⟦go-red⟧`: its prompt built by `build-develop-prompt.sh legacy` with the all-tier command, the preflight record's `full_cmd`, into `.tdd/develop-legacy.prompt`, the leaf started as `detach-leaf.sh supervise.sh develop-legacy run-leaf.sh` after the stop check every launch makes, its stdout to `.tdd/develop-legacy.out`, the file `legacy-functions.sh` reads, and waited on with `wait-leaf.sh develop-legacy`; one parametrized case over a plan with a Red/Green step beside a `⟦diff-checked⟧` one and a plan of `⟦phases: …⟧` steps only ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 310 | 109 | 152 | 49014 | 2354564 | 408777 | 1.75 | 1168 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` launches the `develop-legacy` leaf with `VERI_ISSUE=<n>` in its environment, as its `verdict-plan` launch has it and as *Launching a leaf* in `skills/tdd/SKILL.md` sets it on every developer leaf ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 42 | 64 | 11901 | 894461 | 161611 | 0.61 | 441 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` launches no `develop-legacy` leaf and runs no `legacy-functions.sh` when every step of the plan is `⟦diff-checked⟧`, `⟦skill-edit⟧` or `⟦go-red⟧`; one parametrized case over a plan of each kind alone and one mixing the three ⟦passes-at-base⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 15 | 26 | 6161 | 398639 | 79984 | 0.30 | 206 | unknown | unknown | unknown |  |  | pin |
| `plan-publish.sh`, once its `develop-legacy` leaf has ended 0, runs `legacy-functions.sh <n>` through `detach-command.sh` start and wait, since its suite runs can outlast one foreground call, and on that script's exit 3 goes on to `verdict-plan` ⟦criterion 1⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 167 | 62 | 90 | 24648 | 1205544 | 281797 | 1.25 | 773 | 1/2 | 1/5 | structural-owed |  |  | full |
| `plan-publish.sh` stops at `2c` with exit 1, its last line naming `legacy-functions.sh` and that script's exit 0, and launches no `verdict-plan`, when `legacy-functions.sh` recorded functions, so the plan is rewritten first ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 39 | 58 | 12638 | 796370 | 185230 | 0.67 | 427 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` stops at `2c` with exit 2, its last line naming `legacy-functions.sh` and that script's exit 2, and launches no `verdict-plan`, when `legacy-functions.sh` got no answer ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 79 | 35 | 54 | 11760 | 558521 | 130591 | 0.50 | 460 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` stops at `2c` with exit 2, its last line naming `legacy-functions.sh` and what its run gave, and launches no `verdict-plan`, when that run ends in none of the script's own answers 0, 2 and 3; one parametrized case over the script exiting 1, as a crash does, and `detach-command.sh wait` answering 2 because the command died leaving no exit code ⟦criterion 1⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 128 | 47 | 74 | 19451 | 1041182 | 210480 | 0.82 | 597 | unknown | 1/5 | structural-owed |  |  | full |
| `plan-publish.sh` stops at `2c` on `wait-leaf.sh develop-legacy` with that wait's code, running neither `legacy-functions.sh` nor `verdict-plan`, when the `develop-legacy` leaf ends 1 or 2 ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 13 | 24 | 5395 | 297332 | 56869 | 0.23 | 169 | unknown | unknown | unknown |  |  | pin |
| When the wait on the `develop-legacy` leaf runs out, `plan-publish.sh` exits 3 with the last line `waiting on develop-legacy`, running no `legacy-functions.sh` ⟦criterion 1⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 187 | 62 | 98 | 28027 | 1358524 | 266053 | 1.16 | 777 | 1/2 | 2/5 | structural-owed |  |  | full |
| `plan-publish.sh` called again by the same conductor after `waiting on develop-legacy` only waits on that leaf again, committing, posting and launching nothing a second time, then goes on to `legacy-functions.sh` ⟦criterion 1⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 188 | 58 | 94 | 26769 | 1329262 | 264774 | 1.23 | 745 | 1/2 | 0/5 | nothing-left |  |  | full |
| When the wait on `legacy-functions.sh` runs out, `plan-publish.sh` exits 3 with the last line `waiting on legacy-functions`, launching no `verdict-plan`, told apart from that script's own exit 3 ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 91 | 42 | 60 | 13763 | 769492 | 173322 | 0.65 | 451 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` called again by the same conductor after `waiting on legacy-functions` waits on that script again without starting it or the `develop-legacy` leaf a second time, then goes on by its exit ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 124 | 37 | 62 | 18691 | 838884 | 180114 | 0.72 | 478 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` does not look again when `.tdd/issue-<n>-legacy` exists: called again on the rewritten ledger, by the same conductor or a resumed one, it commits that ledger and goes on to `verdict-plan`, launching no `develop-legacy` leaf and running no `legacy-functions.sh` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 95 | 40 | 62 | 13767 | 781858 | 169990 | 0.64 | 489 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` called again on a ledger its last plan commit already holds makes no second commit, takes `HEAD` as `plan_sha` and goes on: a plan that already had the replacement group each recorded function needs, such as a `legacy` issue's, or one the conductor committed itself as `plan: rewrite`, is not stopped for having nothing to commit ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 32 | 54 | 13822 | 657750 | 152733 | 0.59 | 434 | unknown | 0/5 | nothing-left |  |  | full |
| `plan-publish.sh` called again after a legacy look ends stage `plan` no second time: one `stage-end stage=plan` per stage start ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 107 | 43 | 76 | 15504 | 998238 | 175156 | 0.69 | 475 | unknown | 0/5 | nothing-left |  |  | full |
| `skills/tdd/SCRIPTS.md` matches what this run built: the entries of `legacy-functions.sh`, `plan-publish.sh`, `scope-check.sh` and `build-develop-prompt.sh` state the look, its skip, waits, stops and exits, the record and its refusal, and the new phase as the code has them, and `CONTEXT.md` defines the legacy function beside the replacement group; no other file changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 42 | 10 | 0 | 0 | 0 | 0 | 608 | 259 | 476 | 90022 | 4950825 | 892232 | 3.63 | 353 | unknown | unknown | unknown |  |  | full |
| apply the owed refactoring Duplicated Code: Extract Function — the stop check in `plan_publish.launch` (the `stop-requested.sh` call, the mode test and the `Stop`) repeats the one in `fused.launch` in `skills/tdd/scripts/veri/fused.py`; extract one helper in `fused.py` for both. Left because those lines predate this cycle and were only moved. Calling `fused.launch` whole would add its live-owner checks, which changes behaviour: apply only this refactoring; behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 17 | 28 | 5325 | 319261 | 56092 | 0.23 | 319 | n/a | n/a | n/a |  |  | full |
| apply the owed refactoring Duplicated Code: Extract Function — the stop check in `plan_publish.launch` repeats the one in `fused.launch` in `skills/tdd/scripts/veri/fused.py`; one helper in `fused.py` could serve both: apply only this refactoring; behaviour stays unchanged, no test assertion changes, and a test file changes only to follow a name this refactoring moved or changed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 0 | 0 | 0 | 0 | 19 | 12 | 20 | 2700 | 247530 | 26633 | 0.12 | 130 | n/a | n/a | n/a |  |  | full |
| fix the branch-checks failure of `make test PY_SELECT='-m tree_audit'`: `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED test_every_module_is_in_exactly_one_group_of_the_index, AssertionError: modules in two groups {'scope_check': ['Ledger and plan', 'Prose grading and requirements']}; also FAILED test_every_section_sits_in_the_group_that_lists_its_module (scope_check: section in Ledger and plan, listed in Prose grading and requirements) and test_no_group_imports_against_the_directions_the_index_states (scope_check -> graded_file); `skills/tdd/scripts/tests/py/unit/test_local_process_fakes.py` — FAILED test_no_test_file_outside_the_list_installs_its_own_fake_on_subprocess, AssertionError: ['unit/test_legacy_functions.py'] install their own fake on subprocess: use fake_processes.answers instead, never add to FILES_WITH_A_LOCAL_PROCESS_FAKE ⟦suite-repair⟧ ⟦criterion 4⟧ | 16 | 4 | 0 | 0 | 0 | 0 | 415 | 140 | 218 | 63130 | 3324090 | 732241 | 2.95 | 3648 | 1/2 | 2/5 | nothing-left |  |  | full |
| the older cases skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_a_report_that_cannot_be_read_exits_2_with_one_stderr_line_probing_and_recording_nothing, skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_a_report_naming_no_legacy_function_exits_3_and_leaves_an_empty_record, skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_legacy_functions_whose_breaks_all_stay_unnoticed_are_recorded_and_a_watched_one_is_not, skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_a_break_only_the_all_tier_command_notices_keeps_its_function_out_of_the_record, skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_legacy_functions_that_each_have_a_break_killed_exit_3_and_leave_an_empty_record, skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_a_break_that_gets_no_answer_exits_2_and_writes_no_record, skills/tdd/scripts/tests/py/unit/test_legacy_functions.py::test_a_working_tree_the_leaf_left_changed_exits_2_naming_the_path_probing_and_recording_nothing are updated to hold both before and after the step that repairs the branch-checks failure: each takes its process answers from `fake_processes.answers` instead of installing its own fake on `subprocess`, every assertion and case name kept, with no production code edited and nothing added to FILES_WITH_A_LOCAL_PROCESS_FAKE ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 60 | 20 | 30 | 9299 | 407825 | 67053 | 0.30 | unknown | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_plan_publish.py::test_4025_it_launches_no_leaf_but_through_supervise: a `detach-leaf.sh run-leaf.sh` launch that skips `supervise.sh` passes, because `fake.names()` holds only the script called and never its arguments; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 14 | 26 | 5596 | 262706 | 47937 | 0.20 | 291 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_plan_publish.py::test_4025_every_inner_call_in_the_ordered_list_is_a_script_skill_md_steps_2_2b_and_2c_name: it checks only the hand-kept `CALLS` tuple, which omits `build-develop-prompt.sh`, `run-leaf.sh`, `detach-command.sh` and `legacy-functions.sh`, so a call to a script the procedure does not name passes; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 58 | 18 | 30 | 8850 | 343064 | 58275 | 0.27 | 332 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_emitted_text.py::test_usage_output_on_a_missing_argument_is_unchanged: it accepts both the old and new checksums of the `build-develop-prompt.sh` usage, so dropping `legacy` from the usage line passes; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 16 | 26 | 4641 | 223748 | 31040 | 0.15 | 279 | n/a | n/a | n/a |  |  | full |
| delete the redundant cases skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_main_freezes_production_in_a_dual_stub_revise_prompt_as_a_cover_new_revise_does_2826, covered by kept skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_main_keeps_a_dual_stub_revise_prompt_on_the_production_freeze_rule_and_off_the_test_freeze_rule_2922: makes the same call and the same three assertions; skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_main_builds_a_revise_prompt_for_the_rebase_phase_and_exits_0_instead_of_refusing_it_as_an_unknown_phase_to_revise_2127, covered by kept skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_main_builds_a_rebase_revise_prompt_non_empty_with_no_unfilled_placeholder_5946: makes the same phase call and also asserts that no placeholder is left; skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_4770_revise_red_builds_the_prompt_for_a_verify_pin_reason_saying_the_case_stays_green_on_the_before_state, covered by kept skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py::test_main_renders_a_red_revise_prompt_asking_for_fail_output_and_prediction_note_and_naming_both_in_its_report_format_key_list_2949: already asserts exit 0, empty stderr and a non-empty red revise prompt, and this case asserts nothing about its reason text; skills/tdd/scripts/tests/py/unit/test_scope_check.py::test_3636_a_skill_edit_step_with_no_path_shaped_backticked_token_is_refused_with_exit_2_naming_the_step, covered by kept skills/tdd/scripts/tests/py/unit/test_scope_check.py::test_3636_a_skill_edit_step_with_no_path_shaped_token_is_refused_on_its_own_not_as_a_missing_none_heading: uses the same ledger and spec and asserts the exact stderr line; delete only those cases, no production code ⟦redundant-case⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 15 | 28 | 7688 | 322542 | 49159 | 0.23 | 306 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: a `legacy` function's unreadable `MUTATION:` line beside a readable one must give exit 2 (it is currently dropped) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 98 | 41 | 64 | 14126 | 610243 | 130823 | 0.66 | 673 | 1/2 | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a function whose symbol appears in its file path still needs its own `seam,surround` region (currently satisfied by another function's group) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 60 | 25 | 46 | 8439 | 397551 | 99769 | 0.37 | 417 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: `scope-check.sh` matches the recorded file as well as the symbol (ignoring the file leaves all 56 `test_scope_check.py` cases green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 61 | 24 | 32 | 8847 | 372237 | 88292 | 0.51 | 253 | 1/2 | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `scope-check.sh` matches the symbol as a whole word on its left side (removing the left boundary leaves all 56 cases green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 12 | 22 | 4320 | 217011 | 41386 | 0.17 | 210 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` exits 2 with its usage line on bad arguments (changing the check to `if not argv` leaves `test_legacy_functions.py` and `test_emitted_text.py` green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4209 | 199521 | 36497 | 0.15 | 156 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `build-develop-prompt.sh legacy` with an unreadable ledger exits 2 with no stdout ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 50 | 22 | 40 | 7216 | 589189 | 66733 | 0.30 | 174 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `plan-publish.sh` stops at `2c`, naming the wait, on any other answer of `detach-command.sh wait legacy-functions`, and does not go on to verify-plan ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 44 | 20 | 32 | 6753 | 485969 | 65407 | 0.28 | 178 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `scope-check.sh` counts a region as covering a recorded function only when it names the file as a whole word ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 13 | 24 | 4828 | 268894 | 53685 | 0.21 | 162 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `scope-check.sh` checks every function in `.tdd/issue-<n>-legacy`, not only the first: a record of two functions whose second alone has no `seam,surround` region is refused, naming that second one ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 9 | 18 | 3409 | 157461 | 40652 | 0.15 | 190 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` exits 2 and writes no record when any break gets no answer, a later break of the same function included: codes 1 then 2 ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 10 | 18 | 3950 | 159184 | 37947 | 0.15 | 148 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` runs the all-tier command through `sh -c`, so a command of several words or a compound one runs as the shell reads it ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 17 | 28 | 6683 | 312714 | 52778 | 0.23 | 206 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `plan-publish.sh` removes `.tdd/develop-legacy.exit` and `.tdd/develop-legacy.pid` before launching that leaf, so the result of an earlier run is not read as the result of this one ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4379 | 254974 | 53293 | 0.20 | 173 | unknown | unknown | unknown |  |  | pin |
| `legacy-functions.sh <n>` exits 2 with one stderr line, no probe run and no `.tdd/issue-<n>-legacy` written, when `detect-test-command.sh --tier all` gives no command: today `sh -c` then runs an empty command, which passes, so every break survives and every function the report calls `legacy` is recorded without a test having run ⟦added⟧ ⟦criterion 4⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 149 | 43 | 72 | 20420 | 843986 | 178865 | 0.89 | 705 | 1/2 | 0/5 | nothing-left |  |  | full |
| the first case of `skills/tdd/scripts/tests/py/unit/test_build_develop_prompt.py` accepts only the phase list that has `legacy` right after `test-quality`, no longer the older list too; no other assertion changes and no production file changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4094 | 188382 | 32643 | 0.14 | 209 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` reads `FUNCTION:`/`MUTATION:` only at the start of a line (`veri/legacy_functions.py:14`); dropping the `^`, so that a mention in prose is parsed, fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 23 | 8 | 16 | 3539 | 136938 | 38745 | 0.15 | 163 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: trailing spaces, tabs or a carriage return on a report line are ignored (`veri/legacy_functions.py:14`); dropping that strip fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 8 | 16 | 4080 | 139730 | 40079 | 0.16 | 161 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a `FUNCTION:` or `MUTATION:` line with more than three ` | ` fields cannot be read, so exit 2 (`veri/legacy_functions.py:20`); accepting extra fields fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 9 | 16 | 4508 | 142364 | 42669 | 0.17 | 167 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a `MUTATION:` line before the first `FUNCTION:` line is ignored (`veri/legacy_functions.py:31`); changing that guard fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 9 | 18 | 4050 | 155321 | 37591 | 0.15 | 174 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `scope-check.sh` matches the recorded file and symbol literally, not as regex patterns (`veri/scope_check.py:126`); removing `re.escape`, so that `src/plan.py` also matches `src/plan_py`, fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 4 | 2 | 0 | 0 | 0 | 0 | 94 | 31 | 60 | 14636 | 703006 | 120209 | 0.52 | 164 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `build-develop-prompt.sh legacy` with fewer than its 4 arguments exits 2 with `legacy needs 4 arguments, got 3` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 24 | 4623 | 251395 | 49348 | 0.19 | 240 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `plan-publish.sh` stops, launching no `develop-legacy` leaf, when `build-develop-prompt.sh legacy` fails ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 12 | 22 | 4260 | 265041 | 52253 | 0.20 | 184 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `plan-publish.sh` stops, without waiting or going on to `verify-plan`, when `detach-command.sh start legacy-functions` fails ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 18 | 26 | 5504 | 393115 | 69803 | 0.27 | 193 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `plan-publish.sh` stops at `2c` when `detach-command.sh wait legacy-functions` answers 2 with `3` printed: only its exit 1 carries the exit of the script ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 15 | 24 | 4945 | 290217 | 60911 | 0.23 | 183 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `scope-check.sh` refuses a recorded function whose file is named by one `seam,surround` region and whose symbol by another: one region has to name both ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 15 | 28 | 4576 | 258958 | 35813 | 0.16 | 201 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` exits 2 on a `legacy` function followed by no `MUTATION:` line at all ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 12 | 22 | 5074 | 223269 | 43141 | 0.18 | 178 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` exits 2 on a `FUNCTION:` line whose third field is neither `watched` nor `legacy`, readable `MUTATION:` lines after it included ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4547 | 219753 | 47484 | 0.19 | 208 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a resume or second call whose `.tdd/issue-<n>-legacy` is empty (the exit 3, no-legacy-function case) does not look again; requiring a non-empty record to skip the look fails no case, because the record-present cases only use a non-empty one ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 11 | 22 | 4184 | 289678 | 57994 | 0.22 | 203 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the `develop-legacy` prompt is built in the run's worktree; dropping `cwd=wt` from the `build-develop-prompt.sh legacy` call fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 12 | 24 | 4014 | 293093 | 55002 | 0.21 | 202 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the `develop-legacy` leaf is launched in the run's worktree; launching it outside, where its breaks would edit the main checkout, fails no case ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 12 | 22 | 4638 | 248433 | 50333 | 0.20 | 211 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: after `plan-publish.sh` exits 3 on `waiting on develop-legacy` or `waiting on legacy-functions`, the next call keeps `plan_sha=`, `steps=`, `pr_url=` and `pr_number=` and prints and writes them with `verify_plan=PASS`; one parametrized case over the two waits ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 15 | 22 | 5481 | 258724 | 67612 | 0.25 | 318 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh <n>` names its record after the `<n>` it was given: run for another number than the one the other cases use, it writes that number's `.tdd/issue-<n>-legacy` and no other ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 11 | 22 | 3786 | 246651 | 49487 | 0.19 | 252 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` reads a `FUNCTION:` or `MUTATION:` line whose colon is followed by tabs or several spaces as it reads one space ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 14 | 26 | 5066 | 289845 | 40110 | 0.18 | 227 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a kill of any one break makes the function watched, including an earlier break when a later one survives (`legacy-functions.sh`) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 37 | 13 | 26 | 5524 | 318286 | 58061 | 0.23 | 229 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a step whose phases are other than `seam,surround` and that names a recorded legacy function does not satisfy `scope-check.sh` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 17 | 28 | 5709 | 362319 | 55070 | 0.23 | 189 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: any exit of `legacy-functions.sh` other than 0 or 3 (127 and 137, for example) stops `plan-publish.sh` at 2c with exit 2 and never launches `verify-plan` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 15 | 24 | 5282 | 284115 | 50479 | 0.21 | 197 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` exits 2 and writes no record when an unreadable `FUNCTION:` line comes before a good one in the report ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 8 | 16 | 4431 | 152983 | 48415 | 0.18 | 209 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` exits 2 and writes no record when an earlier function's break gets no answer and a later function's break is answered ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 13 | 22 | 4609 | 237257 | 44673 | 0.18 | 214 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `legacy-functions.sh` asks `detect-test-command.sh` for `--tier all` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 16 | 24 | 5265 | 328025 | 70913 | 0.26 | 317 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: on a report `legacy-functions.sh` cannot read, its one stderr line names `.tdd/develop-legacy.out` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 12 | 22 | 5584 | 226711 | 48481 | 0.20 | unknown | unknown | unknown | unknown |  |  | pin |

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `legacy-functions.sh <n>` exits 2 with one stderr line, no probe run and no `.tdd/issue-<n>-legacy` written, when the leaf's report in `.tdd/develop-legacy.out` (read as `extract_result.py` reads a leaf's output) cannot be read; one parametrized case over no such file, a report with no `FUNCTION:` line, a `FUNCTION:` line that is neither `none` nor `<file> | <symbol> | watched` or `legacy`, and a `legacy` function followed by no readable `MUTATION: <file> | <old> | <new>` line; the new script comes with its no-argument usage line and exit 2, its entry in `skills/tdd/SCRIPTS.md` and its line in `skills/tdd/scripts/veri/README.md` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.07 |
| `legacy-functions.sh <n>` exits 3 when the report names no legacy function, and leaves an empty `.tdd/issue-<n>-legacy` behind as the sign that the run has looked; one parametrized case over `FUNCTION: none` and a report whose every function is `watched` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.06 |
| `legacy-functions.sh <n>` exits 0 and writes `.tdd/issue-<n>-legacy`, one `<file> | <symbol>` line per function the report calls `legacy` whose breaks all stay unnoticed, a `watched` function of the same report not in it ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.09 |
| `legacy-functions.sh <n>` runs every break of each `legacy` function again through `mutation-probe.sh` with the all-tier command `detect-test-command.sh --tier all` gives, and a function with one killed break is watched: it is left out of `.tdd/issue-<n>-legacy` while a function whose breaks all survive stays in; the case tells the all-tier command from the fast one ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.11 |
| `legacy-functions.sh <n>` exits 2, writing no `.tdd/issue-<n>-legacy`, when a break of a `legacy` function gets no answer; one parametrized case over a break `mutation-probe.sh` answers 2 and a break whose old text is not found exactly once in its file ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.07 |
| `legacy-functions.sh <n>` exits 2 with a stderr line naming the path, no probe run and no `.tdd/issue-<n>-legacy` written, when `git status --porcelain` lists anything, since the leaf left the working tree changed; one parametrized case over a modified tracked file and an untracked `<file>.orig` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.08 |
| `scope-check.sh` exits 1, its stderr naming the file and symbol, when `.tdd/issue-<n>-legacy` beside the ledger names a function that no `⟦phases: seam,surround⟧` step has as its region, the region being the step's text before its first ` through `, which has to hold both the file and the symbol as whole words; no `plan` event is written; one parametrized case over a ledger with no such step, one whose step names another function of the same file, one whose symbol only begins like the recorded one, one naming the function only as its seam after ` through `, and one where only an ordinary step names the function ⟦criterion 3⟧ | 1 | 2/5 | structural-owed | PASS | 0 | 143 | 0.28 |
| `build-develop-prompt.sh legacy <spec-file> <test-cmd> <ledger-file>` renders `skills/tdd/scripts/prompts/develop-legacy.md`, created here with the shared slot, the spec, the whole plan read from the ledger file and the test command in it, and a declared report format of `FUNCTION:` and `MUTATION:` lines with no suite owed; it takes no step text, as `test-quality` takes none, and stands right after `test-quality` in the phase list; the same step adds the `## skills/tdd/scripts/prompts/develop-legacy.md` section, holding this issue's three DL rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.14 |
| `plan-publish.sh`, after its plan commit and before it launches `verdict-plan`, launches one `develop-legacy` leaf when any step of the plan is none of `⟦diff-checked⟧`, `⟦skill-edit⟧` and `⟦go-red⟧`: its prompt built by `build-develop-prompt.sh legacy` with the all-tier command, the preflight record's `full_cmd`, into `.tdd/develop-legacy.prompt`, the leaf started as `detach-leaf.sh supervise.sh develop-legacy run-leaf.sh` after the stop check every launch makes, its stdout to `.tdd/develop-legacy.out`, the file `legacy-functions.sh` reads, and waited on with `wait-leaf.sh develop-legacy`; one parametrized case over a plan with a Red/Green step beside a `⟦diff-checked⟧` one and a plan of `⟦phases: …⟧` steps only ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 61 | 0.36 |
| `plan-publish.sh` launches the `develop-legacy` leaf with `VERI_ISSUE=<n>` in its environment, as its `verdict-plan` launch has it and as *Launching a leaf* in `skills/tdd/SKILL.md` sets it on every developer leaf ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.11 |
| `plan-publish.sh`, once its `develop-legacy` leaf has ended 0, runs `legacy-functions.sh <n>` through `detach-command.sh` start and wait, since its suite runs can outlast one foreground call, and on that script's exit 3 goes on to `verdict-plan` ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 122 | 0.28 |
| `plan-publish.sh` stops at `2c` with exit 1, its last line naming `legacy-functions.sh` and that script's exit 0, and launches no `verdict-plan`, when `legacy-functions.sh` recorded functions, so the plan is rewritten first ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.09 |
| `plan-publish.sh` stops at `2c` with exit 2, its last line naming `legacy-functions.sh` and that script's exit 2, and launches no `verdict-plan`, when `legacy-functions.sh` got no answer ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.09 |
| `plan-publish.sh` stops at `2c` with exit 2, its last line naming `legacy-functions.sh` and what its run gave, and launches no `verdict-plan`, when that run ends in none of the script's own answers 0, 2 and 3; one parametrized case over the script exiting 1, as a crash does, and `detach-command.sh wait` answering 2 because the command died leaving no exit code ⟦criterion 1⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 133 | 0.30 |
| When the wait on the `develop-legacy` leaf runs out, `plan-publish.sh` exits 3 with the last line `waiting on develop-legacy`, running no `legacy-functions.sh` ⟦criterion 1⟧ | 1 | 2/5 | structural-owed | PASS | 1 | 322 | 0.65 |
| `plan-publish.sh` called again by the same conductor after `waiting on develop-legacy` only waits on that leaf again, committing, posting and launching nothing a second time, then goes on to `legacy-functions.sh` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.16 |
| When the wait on `legacy-functions.sh` runs out, `plan-publish.sh` exits 3 with the last line `waiting on legacy-functions`, launching no `verdict-plan`, told apart from that script's own exit 3 ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.14 |
| `plan-publish.sh` called again by the same conductor after `waiting on legacy-functions` waits on that script again without starting it or the `develop-legacy` leaf a second time, then goes on by its exit ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 28 | 0.14 |
| `plan-publish.sh` does not look again when `.tdd/issue-<n>-legacy` exists: called again on the rewritten ledger, by the same conductor or a resumed one, it commits that ledger and goes on to `verdict-plan`, launching no `develop-legacy` leaf and running no `legacy-functions.sh` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| `plan-publish.sh` called again on a ledger its last plan commit already holds makes no second commit, takes `HEAD` as `plan_sha` and goes on: a plan that already had the replacement group each recorded function needs, such as a `legacy` issue's, or one the conductor committed itself as `plan: rewrite`, is not stopped for having nothing to commit ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.10 |
| `plan-publish.sh` called again after a legacy look ends stage `plan` no second time: one `stage-end stage=plan` per stage start ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.14 |
| fix the branch-checks failure of `make test PY_SELECT='-m tree_audit'`: `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED test_every_module_is_in_exactly_one_group_of_the_index, AssertionError: modules in two groups {'scope_check': ['Ledger and plan', 'Prose grading and requirements']}; also FAILED test_every_section_sits_in_the_group_that_lists_its_module (scope_check: section in Ledger and plan, listed in Prose grading and requirements) and test_no_group_imports_against_the_directions_the_index_states (scope_check -> graded_file); `skills/tdd/scripts/tests/py/unit/test_local_process_fakes.py` — FAILED test_no_test_file_outside_the_list_installs_its_own_fake_on_subprocess, AssertionError: ['unit/test_legacy_functions.py'] install their own fake on subprocess: use fake_processes.answers instead, never add to FILES_WITH_A_LOCAL_PROCESS_FAKE ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 2/5 | nothing-left | PASS | 0 | 177 | 0.21 |
| fix what verify-branch rejected: UNPINNED: a `legacy` function's unreadable `MUTATION:` line beside a readable one must give exit 2 (it is currently dropped) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.07 |
| fix what verify-branch rejected: UNPINNED: a function whose symbol appears in its file path still needs its own `seam,surround` region (currently satisfied by another function's group) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.09 |
| `legacy-functions.sh <n>` exits 2 with one stderr line, no probe run and no `.tdd/issue-<n>-legacy` written, when `detect-test-command.sh --tier all` gives no command: today `sh -c` then runs an empty command, which passes, so every break survives and every function the report calls `legacy` is recorded without a test having run ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.10 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `legacy-functions.sh <n>` exits 2 with one stderr line, no probe run and no `.tdd/issue-<n>-legacy` written, when the leaf's report in `.tdd/develop-legacy.out` (read as `extract_result.py` reads a leaf's output) cannot be read; one parametrized case over no such file, a report with no `FUNCTION:` line, a `FUNCTION:` line that is neither `none` nor `<file> | <symbol> | watched` or `legacy`, and a `legacy` function followed by no readable `MUTATION: <file> | <old> | <new>` line; the new script comes with its no-argument usage line and exit 2, its entry in `skills/tdd/SCRIPTS.md` and its line in `skills/tdd/scripts/veri/README.md` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `legacy-functions.sh <n>` exits 3 when the report names no legacy function, and leaves an empty `.tdd/issue-<n>-legacy` behind as the sign that the run has looked; one parametrized case over `FUNCTION: none` and a report whose every function is `watched` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `legacy-functions.sh <n>` exits 0 and writes `.tdd/issue-<n>-legacy`, one `<file> | <symbol>` line per function the report calls `legacy` whose breaks all stay unnoticed, a `watched` function of the same report not in it ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `legacy-functions.sh <n>` runs every break of each `legacy` function again through `mutation-probe.sh` with the all-tier command `detect-test-command.sh --tier all` gives, and a function with one killed break is watched: it is left out of `.tdd/issue-<n>-legacy` while a function whose breaks all survive stays in; the case tells the all-tier command from the fast one ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `legacy-functions.sh <n>` exits 2, writing no `.tdd/issue-<n>-legacy`, when a break of a `legacy` function gets no answer; one parametrized case over a break `mutation-probe.sh` answers 2 and a break whose old text is not found exactly once in its file ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `legacy-functions.sh <n>` exits 2 with a stderr line naming the path, no probe run and no `.tdd/issue-<n>-legacy` written, when `git status --porcelain` lists anything, since the leaf left the working tree changed; one parametrized case over a modified tracked file and an untracked `<file>.orig` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `scope-check.sh` exits 1, its stderr naming the file and symbol, when `.tdd/issue-<n>-legacy` beside the ledger names a function that no `⟦phases: seam,surround⟧` step has as its region, the region being the step's text before its first ` through `, which has to hold both the file and the symbol as whole words; no `plan` event is written; one parametrized case over a ledger with no such step, one whose step names another function of the same file, one whose symbol only begins like the recorded one, one naming the function only as its seam after ` through `, and one where only an ordinary step names the function ⟦criterion 3⟧ | 1 | 2 | 0 | structural-owed 1 |
| `build-develop-prompt.sh legacy <spec-file> <test-cmd> <ledger-file>` renders `skills/tdd/scripts/prompts/develop-legacy.md`, created here with the shared slot, the spec, the whole plan read from the ledger file and the test command in it, and a declared report format of `FUNCTION:` and `MUTATION:` lines with no suite owed; it takes no step text, as `test-quality` takes none, and stands right after `test-quality` in the phase list; the same step adds the `## skills/tdd/scripts/prompts/develop-legacy.md` section, holding this issue's three DL rows, to `skills/tdd/scripts/prompts/REQUIREMENTS.md`, so the new prompt is a listed unit that only owes its grade until its skill-edit step ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh`, after its plan commit and before it launches `verdict-plan`, launches one `develop-legacy` leaf when any step of the plan is none of `⟦diff-checked⟧`, `⟦skill-edit⟧` and `⟦go-red⟧`: its prompt built by `build-develop-prompt.sh legacy` with the all-tier command, the preflight record's `full_cmd`, into `.tdd/develop-legacy.prompt`, the leaf started as `detach-leaf.sh supervise.sh develop-legacy run-leaf.sh` after the stop check every launch makes, its stdout to `.tdd/develop-legacy.out`, the file `legacy-functions.sh` reads, and waited on with `wait-leaf.sh develop-legacy`; one parametrized case over a plan with a Red/Green step beside a `⟦diff-checked⟧` one and a plan of `⟦phases: …⟧` steps only ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` launches the `develop-legacy` leaf with `VERI_ISSUE=<n>` in its environment, as its `verdict-plan` launch has it and as *Launching a leaf* in `skills/tdd/SKILL.md` sets it on every developer leaf ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh`, once its `develop-legacy` leaf has ended 0, runs `legacy-functions.sh <n>` through `detach-command.sh` start and wait, since its suite runs can outlast one foreground call, and on that script's exit 3 goes on to `verdict-plan` ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| `plan-publish.sh` stops at `2c` with exit 1, its last line naming `legacy-functions.sh` and that script's exit 0, and launches no `verdict-plan`, when `legacy-functions.sh` recorded functions, so the plan is rewritten first ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` stops at `2c` with exit 2, its last line naming `legacy-functions.sh` and that script's exit 2, and launches no `verdict-plan`, when `legacy-functions.sh` got no answer ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` stops at `2c` with exit 2, its last line naming `legacy-functions.sh` and what its run gave, and launches no `verdict-plan`, when that run ends in none of the script's own answers 0, 2 and 3; one parametrized case over the script exiting 1, as a crash does, and `detach-command.sh wait` answering 2 because the command died leaving no exit code ⟦criterion 1⟧ | 1 | 1 | 0 | structural-owed 1 |
| When the wait on the `develop-legacy` leaf runs out, `plan-publish.sh` exits 3 with the last line `waiting on develop-legacy`, running no `legacy-functions.sh` ⟦criterion 1⟧ | 1 | 2 | 0 | structural-owed 1 |
| `plan-publish.sh` called again by the same conductor after `waiting on develop-legacy` only waits on that leaf again, committing, posting and launching nothing a second time, then goes on to `legacy-functions.sh` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| When the wait on `legacy-functions.sh` runs out, `plan-publish.sh` exits 3 with the last line `waiting on legacy-functions`, launching no `verdict-plan`, told apart from that script's own exit 3 ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` called again by the same conductor after `waiting on legacy-functions` waits on that script again without starting it or the `develop-legacy` leaf a second time, then goes on by its exit ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` does not look again when `.tdd/issue-<n>-legacy` exists: called again on the rewritten ledger, by the same conductor or a resumed one, it commits that ledger and goes on to `verdict-plan`, launching no `develop-legacy` leaf and running no `legacy-functions.sh` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` called again on a ledger its last plan commit already holds makes no second commit, takes `HEAD` as `plan_sha` and goes on: a plan that already had the replacement group each recorded function needs, such as a `legacy` issue's, or one the conductor committed itself as `plan: rewrite`, is not stopped for having nothing to commit ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `plan-publish.sh` called again after a legacy look ends stage `plan` no second time: one `stage-end stage=plan` per stage start ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix the branch-checks failure of `make test PY_SELECT='-m tree_audit'`: `skills/tdd/scripts/tests/py/unit/test_veri_interface_index.py` — FAILED test_every_module_is_in_exactly_one_group_of_the_index, AssertionError: modules in two groups {'scope_check': ['Ledger and plan', 'Prose grading and requirements']}; also FAILED test_every_section_sits_in_the_group_that_lists_its_module (scope_check: section in Ledger and plan, listed in Prose grading and requirements) and test_no_group_imports_against_the_directions_the_index_states (scope_check -> graded_file); `skills/tdd/scripts/tests/py/unit/test_local_process_fakes.py` — FAILED test_no_test_file_outside_the_list_installs_its_own_fake_on_subprocess, AssertionError: ['unit/test_legacy_functions.py'] install their own fake on subprocess: use fake_processes.answers instead, never add to FILES_WITH_A_LOCAL_PROCESS_FAKE ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 2 | 0 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a `legacy` function's unreadable `MUTATION:` line beside a readable one must give exit 2 (it is currently dropped) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a function whose symbol appears in its file path still needs its own `seam,surround` region (currently satisfied by another function's group) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `legacy-functions.sh <n>` exits 2 with one stderr line, no probe run and no `.tdd/issue-<n>-legacy` written, when `detect-test-command.sh --tier all` gives no command: today `sh -c` then runs an empty command, which passes, so every break survives and every function the report calls `legacy` is recorded without a test having run ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 26 | ? | ? | nothing-left 21, nothing-structural 1, structural-owed 4 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s | run 212 s | run 213 s | run 214 s | run 215 s | run 216 s | run 217 s | run 218 s | run 219 s | run 220 s | run 221 s | run 222 s | run 223 s | run 224 s | run 225 s | run 226 s | run 227 s | run 228 s | run 229 s | run 230 s | run 231 s | run 232 s | run 233 s | run 234 s | run 235 s | run 236 s | run 237 s | run 238 s | run 239 s | run 240 s | run 241 s | run 242 s | run 243 s | run 244 s | run 245 s | run 246 s | run 247 s | run 248 s | run 249 s | run 250 s | run 251 s | run 252 s | run 253 s | run 254 s | run 255 s | run 256 s | run 257 s | run 258 s | run 259 s | run 260 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| changed | 11 | 10 | 37 | 70 | 40 | 15 | 11 | 35 | 59 | 34 | 16 | 16 | 37 | 67 | 38 | 13 | 13 | 16 | 60 | 34 | 11 | 12 | 9 | 11 | 13 | 0 | 10 | 9 | 30 | 28 | 10 | 9 | 33 | 63 | 34 | 8 | 10 | 13 | 12 | 10 | 8 | 7 | 9 | 6 | 4 | 10 | 35 | 11 | 12 | 43 | 83 | 40 | 7 | 37 | 11 | 10 | 11 | 10 | 10 | 12 | 0 | 12 | 11 | 13 | 11 | 13 | 10 | 9 | 14 | 0 | 9 | 10 | 11 | 10 | 16 | 0 | 10 | 14 | 0 | 9 | 10 | 7 | 9 | 12 | 17 | 0 | 11 | 11 | 13 | 18 | 11 | 10 | 11 | 11 | 17 | 0 | 8 | 12 | 10 | 9 | 10 | 10 | 14 | 0 | 7 | 7 | 10 | 7 | 11 | 10 | 10 | 10 | 10 | 11 | 11 | 10 | 14 | 11 | 12 | 11 | 11 | 14 | 0 | 10 | 9 | 10 | 13 | 10 | 11 | 11 | 10 | 13 | 0 | 3 | 9 | 9 | 9 | 10 | 14 | 0 | 11 | 11 | 11 | 14 | 10 | 27 | 38 | 38 | 6 | 6 | 6 | 8 | 6 | 5 | 6 | 6 | 10 | 10 | 10 | 13 | 14 | 14 | 13 | 7 | 6 | 7 | 6 | 7 | 7 | 7 | 7 | 6 | 7 | 46 | 7 | 17 | 16 | 56 | 16 | 10 | 10 | 27 | 25 | 27 | 10 | 51 | 10 | 11 | 25 | 54 | 25 | 7 | 7 | 8 | 6 | 28 | 10 | 61 | 8 | 70 | 11 | 64 | 11 | 63 | 10 | 9 | 8 | 9 | 9 | 9 | 0 | 6 | 5 | 9 | 9 | 0 | 6 | 6 | 10 | 10 | 10 | 10 | 9 | 10 | 9 | 8 | 10 | 10 | 9 | 9 | 10 | 50 | 0 | 10 | 10 | 9 | 9 | 9 | 11 | 13 | 11 | 14 | 11 | 11 | 13 | 9 | 14 | 11 | 15 | 12 | 15 | 15 | 16 | 10 | 9 | 12 | 11 | 13 | 13 | 16 |
| fast | 54 | 125 | 0 | 57 | 85 | 0 | 59 | 101 | 0 | 55 | 88 | 0 | 50 | 94 | 0 | 45 | 46 | 65 | 49 | 109 | 0 | 52 | 87 | 0 | 47 | 51 | 51 | 53 | 88 | 0 | 47 | 50 | 49 | 47 | 46 | 76 | 0 | 55 | 52 | 48 | 47 | 97 | 0 | 47 | 80 | 0 | 50 | 76 | 0 | 46 | 51 | 83 | 0 | 56 | 92 | 0 | 55 | 88 | 0 | 54 | 46 | 78 | 0 | 47 | 49 | 48 | 48 | 0 | 50 | 84 | 0 | 52 | 82 | 0 | 45 | 77 | 0 | 46 | 76 | 0 | 44 | 76 | 0 | 48 | 78 | 0 | 47 | 47 | 45 | 49 | 46 | 49 | 50 | 49 | 49 | 48 | 49 | 48 | 46 | 46 | 59 | 47 | 47 | 47 | 46 | 48 | 93 | 0 | 47 | 59 | 49 | 58 | 58 | 50 | 49 | 45 | 52 | 43 | 43 | 72 | 0 | 44 | 83 | 0 | 47 | 76 | 0 | 45 | 47 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| target | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 0 | 3 | 2 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 9 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 3 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 4 | 2 | 2 | 3 | 2 | 4 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 4 | 2 | 4 | 3 | 4 | 4 | 4 | 3 | 2 | 3 | 2 | 3 | 3 | 2 | 4 | 3 | 3 | 4 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| all | 48 | 353 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 18 | 18 | 0 | 0 | 0 | 0 | 2287 |
| baseline | 19 | 19 | 0 | 0 | 0 | 0 | 1639 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 172 |
| push | 86 | 86 | 0 | 0 | 0 | 0 | 162 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| rebase | 54 | 1 | 2 | 23 | 28 | 0 | 95 |
| refactor-loop | 25 | 25 | 0 | 0 | 0 | 0 | 2775 |
| structural | 1 | 1 | 0 | 0 | 0 | 0 | 1633 |
| branch-checks | 12 | 11 | 1 | 0 | 0 | 0 | 1465 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 3259 | 4864 | 1446091 | 96120524 | 14124561 | 86.58 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| `plan-publish.sh`, once its `develop-legacy` leaf has ended 0, runs `legacy-functions.sh <n>` through `detach-command.sh` start and wait, since its suite runs can outlast one foreground call, and on that script's exit 3 goes on to `verdict-plan` ⟦criterion 1⟧ | 1 | revise |  | The target test, `make unit` and the affected test files are green, but `discarded-exit.sh` flags `skills/tdd/scripts/veri/plan_publish.py:172` and `skills/tdd/scripts/veri/plan_publish.py:173`, where the exit codes of `detach-command.sh` `start` and `wait` are discarded and the spec does not say to ignore them, so `verdict-plan` is launched even when `legacy-functions.sh` exits 0 or 2 or the start fails. |

Green rejects by route: revise 1
Green rejects by check: unnamed 1

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| grader | claude-sonnet-5-5 | 24 | 230702 | 33600 | 48 |
| verifier | claude-sonnet-5-6 | 145 | 1832119 | 914672 | 290 |
| developer | claude-sonnet-5-6 | 170 | 1697831 | 1091145 | 340 |
| developer | claude-opus-5-6 | 7 | 108452 | 6145 | 14 |
| author | claude-sonnet-5-6 | 1 | 20590 | 6610 | 2 |

Gradings: 3, PASS 2, REJECT 1, cost $0.20, efforts default
