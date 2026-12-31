### 📊 Metrics — issue 6605

Wall time for the issue: 107247 s, summed over the run's launches, without the time between them.
Seconds the machine was not running inside that span: 3 s, excluded from it.
Steps done: 156 of 156 planned.
GitHub calls: 2448; largest kinds: GET repos/{owner}/{repo}/issues/{n} 433, GET repos/{owner}/{repo}/issues/{n}/comments?per_page={v}&page={v} 373, GET repos/{owner}/{repo}/pulls?state={v}&per_page={v}&head={v}&page={v} 238
Outcome: the run bailed — branch-rejected, a process failure.
Lane: ready-for-agent
Bail: 1798666187 branch-rejected
Bail: 1798685248 branch-rejected
Bail: 1798688868 branch-rejected
Bail: 1798692395 branch-rejected
Bail: 1798709735 ci-timeout
Bail: 1798711986 branch-rejected
Rework: rejected=15.75 repairs=7.68 lost=0.57 conductor=17.37 total=142.82
Cost is every leaf of the run, and the conductor own spending.
Conductor own spending: $59.95 over 1195 turns, in 26 sessions, on opus (estimate).
The Conductor own spending figure is estimated: the output tokens of a session without a result record are not yet known.
Conductor context: first turn 22132 tokens, largest 142570 tokens
Conductor context: first turn 22132 tokens, largest 130296 tokens
Conductor context: first turn 22132 tokens, largest 131062 tokens
Conductor context: first turn 22132 tokens, largest 190991 tokens
Conductor context: first turn 22132 tokens, largest 150410 tokens
Conductor context: first turn 22132 tokens, largest 168728 tokens
Conductor context: first turn 22132 tokens, largest 129588 tokens
Conductor context: first turn 22132 tokens, largest 133658 tokens
Conductor context: first turn 22132 tokens, largest 155429 tokens
Conductor context: first turn 22132 tokens, largest 185646 tokens
Conductor context: first turn 22132 tokens, largest 139847 tokens
Conductor context: first turn 22132 tokens, largest 167836 tokens
Conductor context: first turn 22132 tokens, largest 155300 tokens
Conductor context: first turn 22132 tokens, largest 158853 tokens
Conductor context: first turn 22132 tokens, largest 166448 tokens
Conductor context: first turn 22132 tokens, largest 166411 tokens
Conductor context: first turn 22132 tokens, largest 168752 tokens
Conductor context: first turn 22132 tokens, largest 209145 tokens
Conductor context: first turn 22132 tokens, largest 170168 tokens
Conductor context: first turn 22132 tokens, largest 137765 tokens
Conductor context: first turn 22132 tokens, largest 153728 tokens
The per-turn dollars are estimated: each turn's non-output usage priced, plus a share of the result record's remaining cost.

#### Conductor per turn

| turn | dollars | context |
| --- | ---: | ---: |
| 1 | $0.18 | 22132 |
| 2 | $0.08 | 26898 |
| 3 | $0.07 | 30245 |
| 4 | $0.14 | 41693 |
| 5 | $0.25 | 66939 |
| 6 | $0.19 | 84250 |
| 7 | $0.30 | 115884 |
| 8 | $0.19 | 131578 |
| 9 | $0.10 | 135932 |
| 10 | $0.11 | 140870 |
| 11 | $0.07 | 142088 |
| 12 | $0.07 | 142570 |
| 13 | $0.02 | 22132 |
| 14 | $0.05 | 26899 |
| 15 | $0.05 | 30162 |
| 16 | $0.16 | 48334 |
| 17 | $0.10 | 56856 |
| 18 | $0.03 | 57714 |
| 19 | $0.13 | 70589 |
| 20 | $0.04 | 72295 |
| 21 | $0.08 | 79748 |
| 22 | $0.07 | 83709 |
| 23 | $0.08 | 90578 |
| 24 | $0.06 | 94197 |
| 25 | $0.05 | 95618 |
| 26 | $0.05 | 98765 |
| 27 | $0.07 | 102551 |
| 28 | $0.05 | 104407 |
| 29 | $0.05 | 107258 |
| 30 | $0.11 | 116618 |
| 31 | $0.06 | 118960 |
| 32 | $0.05 | 120695 |
| 33 | $0.05 | 121682 |
| 34 | $0.04 | 122285 |
| 35 | $0.04 | 122764 |
| 36 | $0.04 | 123314 |
| 37 | $0.05 | 124440 |
| 38 | $0.05 | 125825 |
| 39 | $0.06 | 128971 |
| 40 | $0.05 | 130296 |
| 41 | $0.16 | 22132 |
| 42 | $0.06 | 27244 |
| 43 | $0.05 | 30133 |
| 44 | $0.13 | 44355 |
| 45 | $0.21 | 66467 |
| 46 | $0.07 | 71581 |
| 47 | $0.05 | 73995 |
| 48 | $0.05 | 76600 |
| 49 | $0.17 | 93041 |
| 50 | $0.14 | 106347 |
| 51 | $0.14 | 119465 |
| 52 | $0.09 | 125471 |
| 53 | $0.05 | 126133 |
| 54 | $0.07 | 129687 |
| 55 | $0.06 | 131062 |
| 56 | $0.02 | 22132 |
| 57 | $0.06 | 26770 |
| 58 | $0.05 | 30080 |
| 59 | $0.09 | 38440 |
| 60 | $0.11 | 48896 |
| 61 | $0.04 | 49809 |
| 62 | $0.11 | 59545 |
| 63 | $0.18 | 78486 |
| 64 | $0.10 | 87364 |
| 65 | $0.05 | 88638 |
| 66 | $0.13 | 100385 |
| 67 | $0.05 | 102137 |
| 68 | $0.06 | 104891 |
| 69 | $0.09 | 110967 |
| 70 | $0.05 | 111694 |
| 71 | $0.06 | 113851 |
| 72 | $0.04 | 114329 |
| 73 | $0.14 | 126668 |
| 74 | $0.22 | 147863 |
| 75 | $0.12 | 156933 |
| 76 | $0.10 | 163138 |
| 77 | $0.09 | 168021 |
| 78 | $0.07 | 170956 |
| 79 | $0.06 | 171640 |
| 80 | $0.10 | 177588 |
| 81 | $0.08 | 181221 |
| 82 | $0.08 | 183737 |
| 83 | $0.07 | 185360 |
| 84 | $0.08 | 189383 |
| 85 | $0.07 | 190991 |
| 86 | $0.02 | 22132 |
| 87 | $0.06 | 26896 |
| 88 | $0.05 | 30226 |
| 89 | $0.20 | 51845 |
| 90 | $0.03 | 52689 |
| 91 | $0.05 | 55087 |
| 92 | $0.06 | 58164 |
| 93 | $0.07 | 64295 |
| 94 | $0.06 | 67197 |
| 95 | $0.20 | 88047 |
| 96 | $0.05 | 90073 |
| 97 | $0.05 | 91787 |
| 98 | $0.20 | 112930 |
| 99 | $0.18 | 129605 |
| 100 | $0.09 | 135934 |
| 101 | $0.07 | 139595 |
| 102 | $0.08 | 142993 |
| 103 | $0.07 | 146252 |
| 104 | $0.07 | 149121 |
| 105 | $0.06 | 150410 |
| 106 | $0.02 | 22132 |
| 107 | $0.03 | 23383 |
| 108 | $0.06 | 27017 |
| 109 | $0.20 | 49255 |
| 110 | $0.04 | 50757 |
| 111 | $0.09 | 59496 |
| 112 | $0.05 | 61477 |
| 113 | $0.05 | 64135 |
| 114 | $0.20 | 85593 |
| 115 | $0.10 | 93782 |
| 116 | $0.05 | 95203 |
| 117 | $0.05 | 96775 |
| 118 | $0.09 | 103679 |
| 119 | $0.06 | 106252 |
| 120 | $0.06 | 108289 |
| 121 | $0.06 | 110684 |
| 122 | $0.16 | 125922 |
| 123 | $0.14 | 138196 |
| 124 | $0.07 | 140867 |
| 125 | $0.07 | 143887 |
| 126 | $0.09 | 149915 |
| 127 | $0.10 | 155898 |
| 128 | $0.07 | 158280 |
| 129 | $0.09 | 164283 |
| 130 | $0.08 | 167731 |
| 131 | $0.06 | 168728 |
| 132 | $0.01 | 22132 |
| 133 | $0.05 | 26892 |
| 134 | $0.04 | 30186 |
| 135 | $0.13 | 45277 |
| 136 | $0.06 | 50086 |
| 137 | $0.06 | 55643 |
| 138 | $0.04 | 58463 |
| 139 | $0.04 | 61543 |
| 140 | $0.06 | 66156 |
| 141 | $0.14 | 80467 |
| 142 | $0.03 | 82318 |
| 143 | $0.09 | 89562 |
| 144 | $0.05 | 93039 |
| 145 | $0.03 | 93795 |
| 146 | $0.04 | 95522 |
| 147 | $0.03 | 95896 |
| 148 | $0.03 | 96239 |
| 149 | $0.03 | 96594 |
| 150 | $0.03 | 97015 |
| 151 | $0.03 | 97854 |
| 152 | $0.03 | 98228 |
| 153 | $0.03 | 98436 |
| 154 | $0.05 | 101402 |
| 155 | $0.03 | 101570 |
| 156 | $0.03 | 101769 |
| 157 | $0.03 | 102135 |
| 158 | $0.03 | 102417 |
| 159 | $0.03 | 102692 |
| 160 | $0.03 | 103062 |
| 161 | $0.03 | 103518 |
| 162 | $0.03 | 103722 |
| 163 | $0.03 | 104069 |
| 164 | $0.03 | 104365 |
| 165 | $0.03 | 104778 |
| 166 | $0.03 | 104905 |
| 167 | $0.03 | 105187 |
| 168 | $0.03 | 105548 |
| 169 | $0.04 | 106105 |
| 170 | $0.06 | 109986 |
| 171 | $0.08 | 117157 |
| 172 | $0.04 | 118293 |
| 173 | $0.04 | 119103 |
| 174 | $0.03 | 119681 |
| 175 | $0.04 | 119890 |
| 176 | $0.04 | 120754 |
| 177 | $0.03 | 121106 |
| 178 | $0.04 | 122493 |
| 179 | $0.04 | 123255 |
| 180 | $0.04 | 123735 |
| 181 | $0.03 | 123866 |
| 182 | $0.03 | 124407 |
| 183 | $0.04 | 124721 |
| 184 | $0.03 | 125072 |
| 185 | $0.04 | 125347 |
| 186 | $0.04 | 125864 |
| 187 | $0.05 | 128788 |
| 188 | $0.04 | 129588 |
| 189 | $0.02 | 22132 |
| 190 | $0.06 | 26559 |
| 191 | $0.04 | 29944 |
| 192 | $0.27 | 60263 |
| 193 | $0.06 | 64794 |
| 194 | $0.16 | 80237 |
| 195 | $0.07 | 85447 |
| 196 | $0.04 | 85991 |
| 197 | $0.08 | 91898 |
| 198 | $0.08 | 97444 |
| 199 | $0.05 | 99095 |
| 200 | $0.07 | 103500 |
| 201 | $0.04 | 104991 |
| 202 | $0.05 | 106483 |
| 203 | $0.05 | 108144 |
| 204 | $0.09 | 113907 |
| 205 | $0.09 | 120801 |
| 206 | $0.09 | 126823 |
| 207 | $0.05 | 127960 |
| 208 | $0.08 | 132624 |
| 209 | $0.05 | 133658 |
| 210 | $0.02 | 22132 |
| 211 | $0.07 | 26935 |
| 212 | $0.03 | 28524 |
| 213 | $0.11 | 39075 |
| 214 | $0.15 | 53463 |
| 215 | $0.05 | 56259 |
| 216 | $0.06 | 60148 |
| 217 | $0.09 | 67382 |
| 218 | $0.06 | 70573 |
| 219 | $0.08 | 77286 |
| 220 | $0.20 | 97914 |
| 221 | $0.23 | 121722 |
| 222 | $0.14 | 133775 |
| 223 | $0.08 | 137556 |
| 224 | $0.08 | 142270 |
| 225 | $0.10 | 147914 |
| 226 | $0.07 | 150957 |
| 227 | $0.07 | 153981 |
| 228 | $0.07 | 155429 |
| 229 | $0.02 | 22132 |
| 230 | $0.06 | 26904 |
| 231 | $0.08 | 32994 |
| 232 | $0.11 | 43193 |
| 233 | $0.12 | 55878 |
| 234 | $0.08 | 62147 |
| 235 | $0.05 | 64229 |
| 236 | $0.10 | 71843 |
| 237 | $0.05 | 74831 |
| 238 | $0.15 | 88469 |
| 239 | $0.05 | 90077 |
| 240 | $0.04 | 91615 |
| 241 | $0.17 | 108082 |
| 242 | $0.06 | 110710 |
| 243 | $0.06 | 112672 |
| 244 | $0.06 | 114735 |
| 245 | $0.10 | 121971 |
| 246 | $0.07 | 125798 |
| 247 | $0.17 | 141273 |
| 248 | $0.11 | 148382 |
| 249 | $0.10 | 155405 |
| 250 | $0.08 | 159244 |
| 251 | $0.09 | 163655 |
| 252 | $0.08 | 167933 |
| 253 | $0.10 | 174079 |
| 254 | $0.10 | 178967 |
| 255 | $0.08 | 182100 |
| 256 | $0.07 | 184025 |
| 257 | $0.07 | 185646 |
| 258 | $0.02 | 22132 |
| 259 | $0.05 | 26914 |
| 260 | $0.05 | 31031 |
| 261 | $0.09 | 40459 |
| 262 | $0.14 | 55775 |
| 263 | $0.03 | 56835 |
| 264 | $0.04 | 58333 |
| 265 | $0.05 | 62551 |
| 266 | $0.08 | 69393 |
| 267 | $0.04 | 71138 |
| 268 | $0.04 | 72749 |
| 269 | $0.03 | 74198 |
| 270 | $0.03 | 75143 |
| 271 | $0.12 | 85737 |
| 272 | $0.03 | 86679 |
| 273 | $0.04 | 88057 |
| 274 | $0.04 | 89100 |
| 275 | $0.04 | 90773 |
| 276 | $0.04 | 92059 |
| 277 | $0.03 | 93146 |
| 278 | $0.05 | 95023 |
| 279 | $0.04 | 96525 |
| 280 | $0.04 | 98205 |
| 281 | $0.05 | 99871 |
| 282 | $0.06 | 103750 |
| 283 | $0.04 | 104504 |
| 284 | $0.06 | 108959 |
| 285 | $0.05 | 110222 |
| 286 | $0.04 | 111729 |
| 287 | $0.06 | 115124 |
| 288 | $0.08 | 120308 |
| 289 | $0.11 | 129700 |
| 290 | $0.04 | 130824 |
| 291 | $0.07 | 134508 |
| 292 | $0.05 | 136830 |
| 293 | $0.06 | 138696 |
| 294 | $0.04 | 139847 |
| 295 | $0.16 | 22132 |
| 296 | $0.05 | 26447 |
| 297 | $0.04 | 29076 |
| 298 | $0.11 | 39582 |
| 299 | $0.15 | 56184 |
| 300 | $0.17 | 74004 |
| 301 | $0.06 | 77046 |
| 302 | $0.05 | 79690 |
| 303 | $0.06 | 83035 |
| 304 | $0.09 | 90052 |
| 305 | $0.08 | 96124 |
| 306 | $0.11 | 106412 |
| 307 | $0.16 | 120736 |
| 308 | $0.05 | 123121 |
| 309 | $0.25 | 149043 |
| 310 | $0.07 | 152275 |
| 311 | $0.09 | 157190 |
| 312 | $0.07 | 160690 |
| 313 | $0.06 | 162232 |
| 314 | $0.09 | 166661 |
| 315 | $0.05 | 167836 |
| 316 | $0.02 | 22132 |
| 317 | $0.04 | 24511 |
| 318 | $0.12 | 37330 |
| 319 | $0.05 | 40643 |
| 320 | $0.03 | 42711 |
| 321 | $0.07 | 47908 |
| 322 | $0.06 | 52322 |
| 323 | $0.04 | 54651 |
| 324 | $0.10 | 63435 |
| 325 | $0.12 | 76137 |
| 326 | $0.05 | 78283 |
| 327 | $0.07 | 83156 |
| 328 | $0.10 | 91904 |
| 329 | $0.12 | 102932 |
| 330 | $0.12 | 113236 |
| 331 | $0.12 | 123761 |
| 332 | $0.07 | 127484 |
| 333 | $0.09 | 133577 |
| 334 | $0.12 | 144482 |
| 335 | $0.07 | 146762 |
| 336 | $0.08 | 151670 |
| 337 | $0.06 | 153972 |
| 338 | $0.06 | 155300 |
| 339 | $0.02 | 22132 |
| 340 | $0.05 | 26764 |
| 341 | $0.10 | 36340 |
| 342 | $0.18 | 56529 |
| 343 | $0.05 | 59440 |
| 344 | $0.09 | 67193 |
| 345 | $0.04 | 68760 |
| 346 | $0.05 | 71887 |
| 347 | $0.04 | 73833 |
| 348 | $0.33 | 110873 |
| 349 | $0.14 | 123835 |
| 350 | $0.14 | 135946 |
| 351 | $0.07 | 139634 |
| 352 | $0.07 | 143647 |
| 353 | $0.09 | 149386 |
| 354 | $0.07 | 152981 |
| 355 | $0.06 | 154682 |
| 356 | $0.07 | 157486 |
| 357 | $0.05 | 158853 |
| 358 | $0.02 | 22132 |
| 359 | $0.06 | 27101 |
| 360 | $0.03 | 28673 |
| 361 | $0.07 | 35158 |
| 362 | $0.17 | 53725 |
| 363 | $0.19 | 74684 |
| 364 | $0.04 | 75591 |
| 365 | $0.05 | 77546 |
| 366 | $0.04 | 79560 |
| 367 | $0.05 | 82448 |
| 368 | $0.32 | 118135 |
| 369 | $0.05 | 119810 |
| 370 | $0.09 | 125389 |
| 371 | $0.14 | 138035 |
| 372 | $0.07 | 142357 |
| 373 | $0.09 | 148055 |
| 374 | $0.06 | 149714 |
| 375 | $0.05 | 150720 |
| 376 | $0.05 | 151791 |
| 377 | $0.06 | 153780 |
| 378 | $0.06 | 154812 |
| 379 | $0.05 | 155858 |
| 380 | $0.09 | 161621 |
| 381 | $0.07 | 164261 |
| 382 | $0.06 | 165654 |
| 383 | $0.05 | 166448 |
| 384 | $0.02 | 22132 |
| 385 | $0.05 | 26573 |
| 386 | $0.05 | 29552 |
| 387 | $0.10 | 39020 |
| 388 | $0.15 | 55047 |
| 389 | $0.08 | 62565 |
| 390 | $0.05 | 65663 |
| 391 | $0.21 | 87609 |
| 392 | $0.20 | 109168 |
| 393 | $0.07 | 113054 |
| 394 | $0.07 | 116316 |
| 395 | $0.09 | 123789 |
| 396 | $0.15 | 136769 |
| 397 | $0.08 | 141655 |
| 398 | $0.11 | 150304 |
| 399 | $0.08 | 154296 |
| 400 | $0.06 | 156132 |
| 401 | $0.08 | 160517 |
| 402 | $0.06 | 162192 |
| 403 | $0.06 | 164165 |
| 404 | $0.07 | 166411 |
| 405 | $0.02 | 22132 |
| 406 | $0.05 | 26883 |
| 407 | $0.05 | 29949 |
| 408 | $0.09 | 39561 |
| 409 | $0.14 | 54433 |
| 410 | $0.03 | 55314 |
| 411 | $0.15 | 70504 |
| 412 | $0.04 | 71963 |
| 413 | $0.04 | 74247 |
| 414 | $0.05 | 76858 |
| 415 | $0.05 | 78642 |
| 416 | $0.19 | 98865 |
| 417 | $0.11 | 109050 |
| 418 | $0.06 | 112662 |
| 419 | $0.05 | 113960 |
| 420 | $0.04 | 114932 |
| 421 | $0.05 | 116677 |
| 422 | $0.05 | 117512 |
| 423 | $0.06 | 120512 |
| 424 | $0.04 | 121139 |
| 425 | $0.07 | 125254 |
| 426 | $0.05 | 126562 |
| 427 | $0.09 | 133042 |
| 428 | $0.10 | 141022 |
| 429 | $0.06 | 142575 |
| 430 | $0.11 | 150919 |
| 431 | $0.05 | 151721 |
| 432 | $0.07 | 155488 |
| 433 | $0.06 | 157307 |
| 434 | $0.06 | 158945 |
| 435 | $0.06 | 161269 |
| 436 | $0.06 | 163392 |
| 437 | $0.08 | 167978 |
| 438 | $0.06 | 168752 |
| 439 | $0.02 | 22132 |
| 440 | $0.06 | 26888 |
| 441 | $0.09 | 34978 |
| 442 | $0.04 | 37810 |
| 443 | $0.13 | 50520 |
| 444 | $0.14 | 64358 |
| 445 | $0.04 | 65969 |
| 446 | $0.06 | 69177 |
| 447 | $0.10 | 77938 |
| 448 | $0.06 | 81228 |
| 449 | $0.07 | 86487 |
| 450 | $0.16 | 101698 |
| 451 | $0.06 | 104286 |
| 452 | $0.05 | 106879 |
| 453 | $0.12 | 116295 |
| 454 | $0.08 | 121874 |
| 455 | $0.15 | 135328 |
| 456 | $0.24 | 159819 |
| 457 | $0.10 | 166107 |
| 458 | $0.18 | 182367 |
| 459 | $0.15 | 194249 |
| 460 | $0.12 | 201915 |
| 461 | $0.09 | 206200 |
| 462 | $0.08 | 209145 |
| 463 | $0.02 | 22132 |
| 464 | $0.05 | 26896 |
| 465 | $0.09 | 35846 |
| 466 | $0.11 | 47304 |
| 467 | $0.05 | 50208 |
| 468 | $0.04 | 52844 |
| 469 | $0.12 | 64490 |
| 470 | $0.14 | 78483 |
| 471 | $0.08 | 85816 |
| 472 | $0.07 | 90375 |
| 473 | $0.04 | 91575 |
| 474 | $0.09 | 98930 |
| 475 | $0.06 | 102670 |
| 476 | $0.10 | 110557 |
| 477 | $0.06 | 113243 |
| 478 | $0.04 | 114160 |
| 479 | $0.04 | 114860 |
| 480 | $0.04 | 115549 |
| 481 | $0.05 | 117312 |
| 482 | $0.10 | 124750 |
| 483 | $0.11 | 134092 |
| 484 | $0.11 | 143572 |
| 485 | $0.06 | 145754 |
| 486 | $0.05 | 146737 |
| 487 | $0.07 | 150107 |
| 488 | $0.06 | 152230 |
| 489 | $0.06 | 153788 |
| 490 | $0.15 | 167208 |
| 491 | $0.05 | 168302 |
| 492 | $0.06 | 170168 |
| 493 | $0.02 | 22132 |
| 494 | $0.05 | 26407 |
| 495 | $0.04 | 29696 |
| 496 | $0.17 | 49516 |
| 497 | $0.09 | 58037 |
| 498 | $0.06 | 62286 |
| 499 | $0.06 | 66700 |
| 500 | $0.03 | 67882 |
| 501 | $0.05 | 70733 |
| 502 | $0.04 | 71823 |
| 503 | $0.12 | 83762 |
| 504 | $0.04 | 86041 |
| 505 | $0.06 | 89131 |
| 506 | $0.04 | 90583 |
| 507 | $0.03 | 91388 |
| 508 | $0.06 | 94518 |
| 509 | $0.12 | 106471 |
| 510 | $0.06 | 109118 |
| 511 | $0.03 | 109660 |
| 512 | $0.05 | 110674 |
| 513 | $0.04 | 112191 |
| 514 | $0.04 | 113198 |
| 515 | $0.04 | 114106 |
| 516 | $0.04 | 114674 |
| 517 | $0.04 | 115261 |
| 518 | $0.04 | 115727 |
| 519 | $0.04 | 115973 |
| 520 | $0.04 | 116676 |
| 521 | $0.14 | 130872 |
| 522 | $0.06 | 133397 |
| 523 | $0.06 | 136612 |
| 524 | $0.05 | 137765 |
| 525 | $0.15 | 22132 |
| 526 | $0.07 | 28032 |
| 527 | $0.03 | 29579 |
| 528 | $0.07 | 36041 |
| 529 | $0.13 | 49782 |
| 530 | $0.06 | 54654 |
| 531 | $0.03 | 55676 |
| 532 | $0.14 | 70542 |
| 533 | $0.09 | 78750 |
| 534 | $0.05 | 80375 |
| 535 | $0.24 | 107706 |
| 536 | $0.08 | 113223 |
| 537 | $0.09 | 120124 |
| 538 | $0.06 | 122664 |
| 539 | $0.06 | 125857 |
| 540 | $0.06 | 129006 |
| 541 | $0.05 | 130303 |
| 542 | $0.06 | 132598 |
| 543 | $0.11 | 141314 |
| 544 | $0.05 | 142250 |
| 545 | $0.06 | 145320 |
| 546 | $0.09 | 150504 |
| 547 | $0.06 | 153728 |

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
| between | 404 | 30.14 |
| plan | 6 | 1.14 |
| untimed | 334 | 0.00 |
| revise-green | 2 | 0.09 |
| develop-green | 12 | 0.43 |
| verify-red | 8 | 0.31 |
| refactor-loop | 74 | 6.99 |
| develop-red | 5 | 0.45 |
| verify-green | 5 | 0.21 |
| develop-refactor | 10 | 0.79 |
| verify-refactor | 7 | 0.23 |
| develop-diff | 1 | 0.04 |
| verify-transform | 2 | 0.15 |
| structural | 1 | 0.05 |
| develop-structural | 1 | 0.05 |
| verify-branch | 8 | 0.62 |
| verify-pin | 1 | 0.04 |

Models requested: VERI_MODEL unset, VERI_MODEL_DEVELOPER unset, VERI_MODEL_VERIFIER unset, VERI_MODEL_REVISE unset, VERI_MODEL_REVISE_GREEN unset, VERI_EFFORT_VERIFIER unset; models that answered: claude-opus-5-6, claude-sonnet-5-6.

#### By phase

| phase | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| legacy | 1 | 0 | 0 | 0 | 17 | 14 | 4 | 6 | 1657 | 46769 | 35568 | 0.11 |
| plan | 23 | 14 | 9 | 0 | 1287 | 1144 | 169 | 234 | 166766 | 5767696 | 1628714 | 6.32 |
| diff | 27 | 14 | 0 | 0 | 2897 | 444 | 185 | 326 | 63789 | 2980006 | 504794 | 2.20 |
| red | 251 | 88 | 3 | 0 | 13593 | 5057 | 1949 | 3264 | 738170 | 38019951 | 6595568 | 28.76 |
| green | 187 | 87 | 5 | 0 | 13396 | 3611 | 1173 | 2038 | 505896 | 21149305 | 4083523 | 18.29 |
| refactor | 98 | 7 | 2 | 0 | 4139 | 2007 | 498 | 820 | 285158 | 8763164 | 2717020 | 10.85 |
| red-repair | 1 | 0 | 0 | 0 | 31 | 18 | 9 | 14 | 2552 | 118328 | 15275 | 0.08 |
| tests-frozen-refused | 1 | 0 | 0 | 0 | 20 | 17 | 5 | 6 | 1983 | 39491 | 40609 | 0.25 |
| rebase | 2 | 1 | 0 | 0 | 483 | 28 | 12 | 20 | 3878 | 163270 | 50967 | 0.18 |
| pin | 64 | 64 | 0 | 0 | 1255 | 734 | 301 | 556 | 103574 | 4647495 | 1256643 | 4.64 |
| exhausted | 1 | 0 | 0 | 0 | 35 | 31 | 7 | 10 | 3340 | 114209 | 38219 | 0.28 |
| predicate | 24 | 0 | 0 | 0 | 265 | 210 | 78 | 156 | 26444 | 1013694 | 297104 | 1.11 |
| cover | 11 | 0 | 0 | 0 | 304 | 145 | 58 | 116 | 20151 | 1019190 | 201799 | 0.81 |
| structural | 11 | 0 | 0 | 0 | 465 | 167 | 73 | 146 | 24156 | 1506886 | 227518 | 0.96 |
| transform | 11 | 10 | 1 | 0 | 877 | 110 | 60 | 102 | 15401 | 705424 | 130727 | 0.55 |
| test-quality | 1 | 0 | 0 | 0 | 35 | 34 | 8 | 6 | 4997 | 43391 | 66367 | 0.22 |
| branch | 11 | 1 | 9 | 0 | 13264 | 850 | 183 | 192 | 126426 | 4673775 | 2051974 | 6.86 |
| ci-timeout | 1 | 0 | 0 | 0 | 57 | 36 | 10 | 14 | 4261 | 179315 | 55190 | 0.40 |

#### REJECT outcomes

| phase | REJECT | caught | flipped | overturned | unresolved | pending | untracked |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| plan | 9 | 9 | 0 | 0 | 0 | 0 | 0 |
| red | 3 | 3 | 0 | 0 | 0 | 0 | 0 |
| green | 5 | 5 | 0 | 0 | 0 | 0 | 0 |
| refactor | 2 | 2 | 0 | 0 | 0 | 0 | 0 |
| transform | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| branch | 9 | 8 | 0 | 0 | 1 | 0 | 0 |

#### By model

| role | model | attempts | PASS | REJECT | kills | wall s | API s | turns | input | output | cache read | cache creation | $ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 385 | 0 | 0 | 0 | 20363 | 7951 | 2755 | 4840 | 1142832 | 56035560 | 10108307 | 42.67 |
| verifier | claude-sonnet-5-6 | 316 | 286 | 29 | 0 | 30241 | 5792 | 1808 | 2846 | 840131 | 30195294 | 8937635 | 33.77 |
| adjudicator | claude-opus-5-6 | 2 | 0 | 0 | 0 | 77 | 53 | 15 | 20 | 6244 | 218806 | 95799 | 0.65 |
| developer | claude-opus-5-6 | 23 | 0 | 0 | 0 | 1739 | 861 | 204 | 320 | 109392 | 4501699 | 855838 | 5.78 |

#### Revise-green, by model

| model | leaves | PASS | REJECT |
| --- | ---: | ---: | ---: |
| claude-opus-5-6 | 3 | 3 | 0 |
| claude-sonnet-5-6 | 3 | 3 | 0 |

#### Rework and waste, by phase

| phase | rework wall s | rework $ | waste wall s | waste $ |
| --- | ---: | ---: | ---: | ---: |
| legacy | 0 | 0.00 | 0 | 0.00 |
| plan | 0 | 0.00 | 0 | 0.00 |
| diff | 0 | 0.00 | 0 | 0.00 |
| red | 643 | 1.95 | 202 | 0.57 |
| green | 1953 | 3.05 | 0 | 0.00 |
| refactor | 724 | 1.42 | 0 | 0.00 |
| red-repair | 0 | 0.00 | 0 | 0.00 |
| tests-frozen-refused | 0 | 0.00 | 0 | 0.00 |
| rebase | 0 | 0.00 | 0 | 0.00 |
| pin | 0 | 0.00 | 0 | 0.00 |
| exhausted | 0 | 0.00 | 0 | 0.00 |
| predicate | 0 | 0.00 | 0 | 0.00 |
| cover | 0 | 0.00 | 0 | 0.00 |
| structural | 0 | 0.00 | 0 | 0.00 |
| transform | 877 | 0.55 | 0 | 0.00 |
| test-quality | 0 | 0.00 | 0 | 0.00 |
| branch | 0 | 0.00 | 0 | 0.00 |
| ci-timeout | 0 | 0.00 | 0 | 0.00 |

#### By step

| step | attempts | PASS | REJECT | kills | retries | no-verdict | API s | turns | input | output | cache read | cache creation | $ | wall s | revise | refactor | stopped | crossed at | split | kind |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| the existing case in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py` that counts the direct pins of `requirements-dev.in` as exactly 4 no longer fixes their number, only that there is at least one, every other assertion of it unchanged, so that a fifth pin does not turn it red; no case is added and no file but that one changes ⟦diff-checked⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 13 | 20 | 3754 | 144053 | 25034 | 0.11 | 166 | n/a | n/a | n/a |  |  | full |
| `coverage` at version 7.18.1 is a direct pin of `requirements-dev.in`, locked in `requirements-dev.txt` with a sha256 hash for each platform the lock's header lists for a package with platform wheels, by the steps that header gives; the case is small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py`; the shared development environment already holds that version, so no leaf installs anything ⟦criterion 2⟧ | 10 | 3 | 1 | 0 | 0 | 0 | 217 | 59 | 106 | 31723 | 985663 | 186136 | 0.99 | 361 | 1/2 | 0/5 | nothing-left |  |  | full |
| `codebase-health.sh` given any argument prints its usage line on stderr and nothing on stdout, and exits 2; the step adds the script, which takes no argument, with its module `veri/codebase_health.py`, its entry in `skills/tdd/SCRIPTS.md` and its line in the group Conductors and operator tools of `skills/tdd/scripts/veri/README.md`; the case is small, in the new `skills/tdd/scripts/tests/py/unit/test_codebase_health.py`, as is every later case of this plan that names no other file ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 34 | 56 | 12070 | 710477 | 125262 | 0.51 | 477 | unknown | 0/5 | nothing-left |  |  | full |
| `codebase-health.sh`, run with no argument at the root of a Python repository (one with a tracked `.py` file), prints one JSON object whose `commit` is the full sha of `HEAD` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 87 | 34 | 54 | 11878 | 564799 | 113633 | 0.46 | 451 | unknown | 0/5 | nothing-left |  |  | full |
| in a repository with neither a tracked `.py` file nor a tracked `go.mod` at its root, `codebase-health.sh` prints nothing on stdout, says so on stderr and exits 3 ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 29 | 52 | 11047 | 483421 | 103271 | 0.42 | 468 | unknown | 0/5 | nothing-left |  |  | full |
| `code_files`, `code_lines`, `test_files` and `test_lines` are right for a Python repository and for a Go one (one with a tracked `go.mod` at its root, whether or not it also has `.py` files) alike, by CH1's definitions: tracked `.py`, `.go`, `.sh`, `.js` and `.css` files, a symbolic link and any other extension excluded, a test file being one named `test_*.py`, `*_test.go` or `conftest.py` or lying under a folder named `tests` or `testdata` at any depth, and a last line without a newline counted; one case parametrized over the two languages, each over a tree holding each kind ⟦criterion 1⟧ | 8 | 3 | 0 | 0 | 0 | 0 | 227 | 66 | 110 | 33435 | 1336481 | 197014 | 0.96 | 863 | 0/? | 0/5 | nothing-left |  |  | full |
| `code_files_over` counts the code files longer than 400 lines and `test_files_over` the test files longer than 1,000, a file of exactly 400 or 1,000 lines not counted; one case over a tree holding a file at each limit and one a line past it ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 52 | 23 | 40 | 7636 | 339965 | 85105 | 0.32 | 559 | unknown | 0/5 | nothing-left |  |  | full |
| `cores` is the number of processors in this process's CPU affinity, not the machine's count, on a platform that gives an affinity ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 72 | 30 | 50 | 10001 | 470187 | 99878 | 0.40 | 392 | unknown | 0/5 | nothing-left |  |  | full |
| `cores` is the machine's processor count on a platform that gives no CPU affinity, such as macOS ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 68 | 30 | 54 | 9512 | 506478 | 95905 | 0.39 | 361 | unknown | 0/5 | nothing-left |  |  | full |
| `functions` in a Python repository is the number of `def` and `async def` functions and methods, nested ones among them, in its `.py` code files, those in test files, in strings and in comments not counted ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 79 | 25 | 42 | 10727 | 373958 | 93288 | 0.38 | 397 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository with a tracked `.py` code file that does not parse, `functions` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 26 | 46 | 12303 | 404616 | 87211 | 0.38 | 393 | unknown | 0/5 | nothing-left |  |  | full |
| `functions` in a Go repository is the number of functions and methods declared in its `.go` code files, those in test files, in raw strings and in block comments not counted ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 188 | 51 | 96 | 26099 | 847939 | 182479 | 0.80 | 900 | unknown | 0/5 | nothing-left |  |  | full |
| `functions` in a Go repository still counts a function declared after a quoted string or a rune literal that holds an escaped quote (`"\""`, `'\''`) and before a later such literal; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 75 | 22 | 42 | 10162 | 331616 | 77256 | 0.33 | 423 | unknown | 0/5 | nothing-left |  |  | full |
| `functions` counts only the code files of the language measured: in a Go repository that also has `.py` code files only the functions of its `.go` files, and in a Python repository that also has `.go` code files only those of its `.py` files; one parametrized case over the two, small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 58 | 26 | 46 | 8484 | 413024 | 96011 | 0.37 | 378 | unknown | 0/5 | nothing-left |  |  | full |
| `total_tests` in a Go repository is the number of top-level `Test` functions (`TestMain` is not one) in its `_test.go` files, whatever a file's `//go:build` line ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 29 | 46 | 12765 | 420326 | 94471 | 0.41 | 439 | unknown | 0/5 | nothing-left |  |  | full |
| `total_tests` in a Go repository does not count a top-level function whose name only begins with `Test` and goes on with a lowercase letter, such as `func Testimony()`, which Go does not treat as a test, while `func Test(t *testing.T)`, `func Test_x(t *testing.T)` and `func Test1(t *testing.T)` are counted; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 123 | 44 | 82 | 18083 | 662237 | 161955 | 0.65 | 776 | unknown | 0/5 | nothing-left |  |  | full |
| every existing case of `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` that measures a repository, the `commit` case and the over-limit case among them, answers its processes through one shared helper of that file, which answers the git calls the case names and gives any other process a non-zero exit instead of refusing it as unexpected, so that a later step may start pytest, the fast command or `go` without turning them red; every assertion unchanged, no case added, no file but that one changed; every later small case of this plan that measures a repository uses that helper ⟦diff-checked⟧ ⟦criterion 1⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 17 | 30 | 5309 | 354007 | 57228 | 0.23 | 234 | n/a | n/a | n/a |  |  | full |
| in a Python repository whose pytest collection exits non-zero, `total_tests` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 ⟦criterion 4⟧ | 7 | 4 | 0 | 0 | 0 | 0 | 218 | 64 | 110 | 30690 | 1810981 | 244020 | 1.10 | 869 | unknown | 1/5 | structural-owed |  |  | full |
| `total_tests` in a Python repository is the number of cases pytest collects at its root, each parametrized case counted; the case is medium, marked `process`, on a real git repository built with `repo_builder.new_repo` and a real pytest, in the new `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 199 | 62 | 102 | 29264 | 1042356 | 205649 | 0.91 | 929 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository where pytest collects no cases, its collection exiting 5, `total_tests` is 0, not left out, and no stderr line names it; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 64 | 29 | 50 | 8988 | 457021 | 102748 | 0.39 | 427 | unknown | 0/5 | nothing-left |  |  | full |
| `dependencies` and `dependencies_direct` in a Python repository are the distinct packages pinned with `==` in its tracked `requirements*.txt` files, and the distinct packages its tracked `requirements*.in` files name, comments, hashes, continuation lines and `-r`/`-c` option lines not counted ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 88 | 27 | 48 | 12523 | 502027 | 115301 | 0.46 | 448 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository `dependencies` and `dependencies_direct` each count one package once when its requirements files spell its name differently, such as `Foo_bar`, `foo-bar` and `foo.bar`: Python package names ignore case and treat runs of `-`, `_` and `.` as the same; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 70 | 27 | 46 | 9679 | 423075 | 93697 | 0.37 | 413 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository with no tracked `requirements*.txt` or `requirements*.in` file, `dependencies` or `dependencies_direct` respectively is left out and named on stderr, never 0, exit 0; one parametrized case over the two kinds of file ⟦criterion 4⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 94 | 35 | 68 | 13503 | 735779 | 133729 | 0.54 | 617 | unknown | 1/5 | nothing-structural |  |  | full |
| `dependencies` and `dependencies_direct` in a Go repository are the modules its root `go.mod` requires, in the block form and the one-line form alike, and those of them without `// indirect` ⟦criterion 1⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 209 | 59 | 104 | 27756 | 997635 | 203996 | 0.89 | 872 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository a comment at the end of a module line of a `require (` block that holds a closing parenthesis, such as `example.test/a v1.0.0 // indirect (see notes)`, does not end the block: the modules after it are counted in `dependencies`, and in `dependencies_direct` when they have no `// indirect`; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 33 | 58 | 12605 | 569535 | 130420 | 0.51 | 1693 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository whose root `go.mod` has a `require (` block with no closing parenthesis, `dependencies` and `dependencies_direct` are left out, each named with its reason in one stderr line, every other figure still printed, exit 0, and the command ends at once however many module lines with a `//` comment the block holds: the pattern that reads the block must not backtrack exponentially on it, as `GO_REQUIRE` does now; the fixture of the case holds at most 5 such lines, on which the present code answers 0 in under a second instead of hanging; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 105 | 34 | 60 | 15305 | 615195 | 108085 | 0.48 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| in a repository for which `detect_test_command` resolves no command for the tier `fast`, `unit_tests`, `unit_seconds` and `functions_tested` are left out and named on stderr with that reason, and every other figure is printed, exit 0 ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 107 | 33 | 54 | 15106 | 623716 | 153284 | 0.60 | unknown | unknown | 0/5 | nothing-left |  |  | full |
| `unit_tests` in a Python repository is the number of passed, skipped, xfailed and xpassed cases of a run of its fast command, the one `detect_test_command` resolves for the tier `fast`; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 14 | 5 | 1 | 0 | 0 | 0 | 258 | 86 | 142 | 36542 | 1361971 | 318691 | 1.41 | 1279 | 1/2 | 0/5 | nothing-left |  |  | full |
| in a Python repository whose fast command exits 0 but reports no pytest case counts, such as `python3 -m unittest`, `unit_tests` is left out and named with its reason in one stderr line, never 0, exit 0; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 82 | 30 | 50 | 11396 | 477231 | 94431 | 0.40 | 463 | unknown | 0/5 | nothing-left |  |  | full |
| one measurement of a Python repository starts its fast command exactly once, a count this criterion names: the fixture's command appends a line to a file outside the repository, and one line is there; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 15 | 26 | 4514 | 280022 | 45228 | 0.19 | 168 | unknown | unknown | unknown |  |  | pin |
| what the fast command itself prints never reaches stdout, which holds the one JSON object and nothing else; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 12 | 22 | 4592 | 205890 | 41499 | 0.17 | unknown | unknown | unknown | unknown |  |  | already-satisfied |
| `unit_seconds` is the wall time of that one fast run in whole seconds, read from an injected clock ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 84 | 28 | 48 | 12319 | 558952 | 126185 | 0.49 | 467 | unknown | 0/5 | nothing-left |  |  | full |
| `functions_tested` in a Python repository is the number of the functions `functions` counts of which some statement of the body ran during that same fast run, so a function whose module was only imported is not counted; coverage is turned on through the environment the fast command is started with, never by changing the command, and nothing put on the repository's import path may shadow one of its modules (`veri/` itself never goes there); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 14 | 4 | 2 | 0 | 0 | 0 | 550 | 106 | 172 | 73826 | 2162635 | 413698 | 2.46 | 1875 | 2/2 | 0/5 | nothing-left |  |  | full |
| `functions_tested` also counts a function that ran only in a `pytest-xdist` worker of the fast run; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 12 | 20 | 5531 | 233132 | 53851 | 0.21 | 209 | unknown | unknown | unknown |  |  | pin |
| in a Python repository whose own environment has no coverage.py, the fast command still runs and gives `unit_tests` and `unit_seconds`, and `functions_tested` alone is left out and named on stderr, exit 0 (PRD call C9); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 108 | 37 | 60 | 16076 | 702760 | 130002 | 0.56 | 531 | unknown | 0/5 | nothing-left |  |  | full |
| `unit_tests` in a Go repository whose fast command succeeds is the number of top-level `Test` functions (`TestMain` is not one) in its `_test.go` files that have no `//go:build` line ⟦criterion 2⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 209 | 71 | 106 | 28699 | 1585109 | 270673 | 1.37 | 720 | 1/2 | 0/5 | nothing-left |  |  | full |
| `unit_seconds` in a Go repository whose fast command succeeds is the wall time of its one fast run in whole seconds, read from the same injected clock as in a Python repository; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 79 | 29 | 50 | 11302 | 513126 | 136874 | 0.51 | 475 | unknown | 0/5 | nothing-left |  |  | full |
| a fast command that exits non-zero leaves out `unit_tests`, `unit_seconds` and `functions_tested`, all three named on stderr with its exit code, every other figure still printed, exit 0; one parametrized case over a Python and a Go repository ⟦criterion 2⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 141 | 52 | 84 | 19995 | 1063003 | 178225 | 0.75 | 691 | unknown | 1/5 | structural-owed |  |  | full |
| `functions_tested` in a Go repository is the number of the functions `functions` counts that the fast run entered, one entered only by another package's test among them; coverage is turned on through `GOFLAGS`; medium, `process`, a real `go` on a module with no dependency, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 10 | 3 | 2 | 0 | 0 | 0 | 220 | 65 | 104 | 31021 | 1219305 | 262651 | 1.28 | 1295 | green 1/2, refactor 1/2 | 1/5 | structural-owed |  |  | full |
| what the caller's `GOFLAGS` already holds still reaches the Go fast run beside the coverage flags: with a `-tags` value there, a test file that needs that tag is run; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 79 | 28 | 50 | 11273 | 473997 | 114428 | 0.45 | 491 | unknown | 0/5 | nothing-left |  |  | full |
| the Go fast run is never answered from Go's test cache: measured twice with nothing changed, a test that appends a line to a file outside the repository has appended two; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 34 | 56 | 11611 | 623250 | 119333 | 0.48 | 474 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository whose `CLAUDE.md` has no line `veri: shipped folder: <path>`, or that has no `CLAUDE.md`, `build_bytes` is left out and named on stderr, exit 0; one parametrized case ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 92 | 42 | 64 | 13192 | 778941 | 143425 | 0.57 | 488 | unknown | 0/5 | nothing-left |  |  | full |
| `build_bytes` in a Python repository is the bytes of the tracked files under the folder that the line `veri: shipped folder: <path>` of its `CLAUDE.md` names, backticks around the path allowed, an untracked file there not counted ⟦criterion 3⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 143 | 45 | 78 | 20869 | 880004 | 171903 | 0.73 | 748 | unknown | 1/5 | structural-owed |  |  | full |
| `build_bytes` in a Python repository is the same when the folder its `CLAUDE.md` line `veri: shipped folder: <path>` names is written with a trailing slash, such as `skills/`, as without one, never 0 for a folder that holds tracked bytes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 3⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 91 | 39 | 66 | 13060 | 604920 | 128499 | 0.63 | 827 | 1/2 | 0/5 | nothing-left |  |  | full |
| this repository's `CLAUDE.md` has the line ``veri: shipped folder: `skills` `` under *Commands*, beside its other `veri:` lines, and stays under the byte cap `test_claude_md_byte_cap.py` holds it to ⟦diff-checked⟧ ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 12 | 20 | 3443 | 166503 | 31542 | 0.13 | 260 | n/a | n/a | n/a |  |  | full |
| in a Go repository whose programs `go` cannot list or build, such as one with a `.go` file that does not compile, `build_bytes` is left out and named on stderr, every other figure still printed, exit 0; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 97 | 40 | 62 | 14254 | 693159 | 146896 | 0.58 | 596 | unknown | 0/5 | nothing-left |  |  | full |
| `build_bytes` in a Go repository with no `cmd/` folder is the summed size of the programs built from every main package of the module, two whose folders share a base name both counted; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 106 | 37 | 58 | 14636 | 607131 | 140969 | 0.56 | 548 | unknown | 0/5 | nothing-left |  |  | full |
| `build_bytes` in a Go repository with a `cmd/` folder is the summed size of the programs built from `cmd/*`, a main package elsewhere not built; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 76 | 33 | 54 | 10504 | 518878 | 120127 | 0.46 | 751 | unknown | 0/5 | nothing-left |  |  | full |
| the folder a Go measurement builds its programs into lies outside the repository and is gone once the command has ended; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 59 | 17 | 28 | 7445 | 372755 | 60170 | 0.26 | 237 | unknown | unknown | unknown |  |  | pin |
| in a Go repository with no main package at all, `build_bytes` is left out and named on stderr, never 0, exit 0; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 68 | 29 | 44 | 10127 | 423160 | 134524 | 0.48 | 619 | unknown | 0/5 | nothing-left |  |  | full |
| the working tree is the same before and after a whole measurement, ignored and untracked files included (no `.pytest_cache`, `__pycache__`, coverage data, profile or built program left, and nothing that was there removed), file for file and byte for byte; one parametrized case over a Python and a Go repository, medium, `process`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 114 | 37 | 58 | 17192 | 670231 | 149194 | 0.61 | 634 | unknown | 0/5 | nothing-left |  |  | full |
| `make install-dev` installs coverage 7.18.1 from its compiled wheel on every Python `venv_builder` accepts that has its own coverage wheel, 3.12 and 3.13: `requirements-dev.txt` locks `coverage==7.18.1` with the sha256 PyPI publishes for the `cp312` and the `cp313` wheel of each of the four platforms the header lists, eight hashes, where today it holds only the four `cp312` ones and `pip install --require-hashes` refuses the package on Python 3.13; the header says a package whose wheels are built per Python version carries one hash per platform and per Python version, step 2 run once per `--python-version`; the case `test_coverage_7_18_1_is_a_direct_pin_locked_with_one_sha256_hash_per_platform_issue_6605` changes to expect the Python versions the header names times its platforms; small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py` ⟦added⟧ ⟦criterion 2⟧ | 11 | 2 | 1 | 0 | 0 | 0 | 238 | 65 | 106 | 32025 | 972398 | 252835 | 1.55 | 2017 | 3/2 | 0/5 | nothing-left |  |  | full |
| the case `test_coverage_7_18_1_is_a_direct_pin_locked_with_one_sha256_hash_per_platform_issue_6605` in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py` is updated, with no production code edited, to hold both before and after the next step's change: it reads the Python versions from the header of `requirements-dev.txt`, as it already reads the platforms, and expects four platforms and as many distinct sha256 hashes of `coverage==7.18.1` as Python versions times platforms (one version and four hashes today, two and eight after), its other assertions unchanged; no case is added and no file but that one changes ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 11 | 20 | 3901 | 147700 | 26099 | 0.12 | unknown | n/a | n/a | n/a |  |  | full |
| the entry of `codebase-health.sh` in `skills/tdd/SCRIPTS.md` states every key and its meaning as the table of `specs/prd-066.md` 066.1 gives it, which language is measured when a repository holds both (Go, by a root `go.mod`), that a function has a unit test when some statement of its body ran in the fast tests, when each figure is left out, that the tree is left as it was, and the exit codes 0, 2 and 3 ⟦diff-checked⟧ ⟦criterion 4⟧ | 59 | 11 | 1 | 0 | 0 | 0 | 700 | 291 | 552 | 96401 | 4597556 | 911544 | 3.70 | unknown | unknown | unknown | unknown |  |  | full |
| Leaky Scope: Move Statements into Function — `GO_REQUIRE`, `GO_COMMENT_LINE` and `GO_MODULE` are each used only by `go_dependencies`; behaviour stays unchanged, a test file changes only to follow a name this refactoring moved or changed, no assertion line changes, not even to follow such a name, and a refactoring that needs one changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 13 | 24 | 3351 | 177521 | 24520 | 0.11 | 221 | n/a | n/a | n/a |  |  | full |
| Mysterious Name: Rename Variable — in `go_dependencies`, `comments` holds what follows each module's version (often empty) and is counted as the modules; behaviour stays unchanged, a test file changes only to follow a name this refactoring moved or changed, no assertion line changes, not even to follow such a name, and a refactoring that needs one changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 15 | 26 | 3390 | 212263 | 30481 | 0.13 | 290 | n/a | n/a | n/a |  |  | full |
| Long Function: Extract Function — `size_figures` in `skills/tdd/scripts/veri/codebase_health.py` has a 31-line body (limit 30), pushed over by this cycle's two lines; move the per-file tally loop into its own function; behaviour stays unchanged, a test file changes only to follow a name this refactoring moved or changed, no assertion line changes, not even to follow such a name, and a refactoring that needs one changed is not started and nothing is committed ⟦owed-refactor⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 14 | 24 | 5258 | 260582 | 57132 | 0.22 | 266 | n/a | n/a | n/a |  |  | full |
| fix the branch checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_leaf_env_allow_list.py — FAILED skills/tdd/scripts/tests/py/unit/test_leaf_env_allow_list.py::test_3976_every_environment_variable_a_leafs_scripts_read_by_name_passes_the_allow_list_or_is_exempt_by_reason - AssertionError: assert ['PYTHONPATH'] == [] ⟦suite-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 70 | 26 | 50 | 9765 | 435514 | 117010 | 0.43 | 2090 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository (one with a tracked `go.mod` at its root) with no tracked `_test.go` file, `total_tests` is 0, not left out, and no stderr line names it; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦criterion 1⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 69 | 27 | 42 | 9724 | 374350 | 134924 | 0.47 | 600 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository that also has a tracked `_test.go` file and whose pytest collection exits non-zero, `total_tests` is left out of the object, not given as the count of Go test functions, and named with its reason in one stderr line, every other figure still printed, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 71 | 30 | 52 | 9829 | 499544 | 107828 | 0.42 | 632 | unknown | 0/5 | nothing-left |  |  | full |
| the entry of `codebase-health.sh` in `skills/tdd/SCRIPTS.md` no longer holds the sentence "A Go repository with no `*_test.go` file has no `total_tests` either, and stderr does not name it.", since `total_tests` is 0 there; no other sentence of the entry and no other file changes ⟦diff-checked⟧ ⟦criterion 4⟧ | 3 | 1 | 0 | 0 | 0 | 0 | 57 | 21 | 28 | 8536 | 204577 | 94593 | 0.34 | 351 | unknown | unknown | unknown |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/test_codebase_health_process.py::test_functions_tested_leaves_out_a_never_called_one_line_function_on_line_1_of_an_imported_module: It only checks a never-called line-1 function, so `entered()` could always return False when the body starts on line 1, and called line-1 functions would be missing from `functions_tested`; I found no other case that calls one; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 10 | 20 | 4390 | 160716 | 31580 | 0.14 | 337 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_requirements_lock.py::test_requirements_dev_txt_locks_every_package_the_direct_pins_pull_in_each_with_a_sha256_hash_issue_3967: This run loosened the direct-pin count from 4 to `>= 1`, so dropping a development tool from `requirements-dev.in` while its lock entry stays would pass this case (without fixing how many direct pins there are); edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 42 | 13 | 24 | 6057 | 241884 | 40721 | 0.19 | 338 | n/a | n/a | n/a |  |  | full |
| fix the weak-assertion case skills/tdd/scripts/tests/py/unit/test_codebase_health.py::test_a_python_repository_with_a_tracked_test_go_file_whose_pytest_collection_exits_non_zero_leaves_total_tests_out: `printed.get("total_tests")` being None also passes when the output holds `"total_tests": null`, so a figure printed as null instead of left out would get through; edit only that case, no production code ⟦test-quality⟧ ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 12 | 24 | 3636 | 195485 | 30495 | 0.13 | 286 | n/a | n/a | n/a |  |  | full |
| fix what verify-branch rejected: UNPINNED: CH4: a Go measurement with no `go` executable leaves the figures needing it out, names them and exits 0 (currently exits 2) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 176 | 71 | 112 | 26598 | 1459869 | 297918 | 1.16 | 1199 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: CH4: a tracked dangling symlink under the shipped folder does not abort the measurement (currently exits 2) ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 71 | 32 | 52 | 10284 | 481420 | 112305 | 0.43 | 548 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: the fast run keeps the caller's existing `PYTHONPATH` when the line-1 plugin folder is added to it ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 14 | 26 | 5741 | 274917 | 50400 | 0.21 | 228 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a failure to read the coverage data leaves `functions_tested` out and names it with the reader's exit code ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 16 | 26 | 5453 | 307916 | 56306 | 0.23 | 215 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: line-1 functions with coverage data present but no calls file (the plugin never started) leave `functions_tested` out with a reason ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 14 | 26 | 5589 | 302328 | 51202 | 0.21 | 218 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a failing `go tool cover` leaves `functions_tested` out and names it with its exit code ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 13 | 24 | 4599 | 269588 | 47258 | 0.19 | 208 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a failing `go list` leaves `build_bytes` out with that failure as the reason, not "no main package" ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 20 | 4020 | 193146 | 51120 | 0.19 | 201 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `requirements*.txt` and `requirements*.in` files in subfolders are matched by base name and counted ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 10 | 20 | 4389 | 184508 | 40104 | 0.16 | 210 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `functions_tested` counts a function that ran and whose first statement is a decorated `def` or class (the behaviour is also wrong) ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 83 | 31 | 50 | 12017 | 494951 | 111922 | 0.45 | 603 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: a tracked source file missing from the working tree leaves its figures out, names them on stderr and exits 0 (it currently crashes with exit 2) ⟦branch-repair⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 100 | 32 | 50 | 14482 | 492989 | 122046 | 0.50 | 641 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository, a tracked `_test.go` file missing from the working tree makes `count_file` raise before counting its tests, so `total_tests` and `unit_tests` are printed too low and not named on stderr: both are left out of the object and each named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 118 | 31 | 52 | 17028 | 559901 | 130708 | 0.55 | 741 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository, a missing tracked file that is not a `_test.go` file must not leave `total_tests` or `unit_tests` out, since both can still be counted; `if missing:` in `repository_figures` currently drops them for any missing source file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 72 | 27 | 46 | 10580 | 434342 | 113170 | 0.43 | 612 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository with a tracked non-test `.go` file missing, `functions` is left out but `functions_tested` is still printed, counted over only the other files: it is left out too and named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 79 | 29 | 46 | 11574 | 446775 | 119842 | 0.46 | 728 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository, a tracked code file that is missing or does not parse leaves `functions` out, but `functions_tested` is still printed, counted over only the other files: it is left out too and named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 89 | 32 | 54 | 12288 | 573908 | 127789 | 0.50 | 668 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository where a tracked `requirements*.txt` or `requirements*.in` file is missing from the working tree, `dependencies` or `dependencies_direct` respectively is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently exits 2 with no output); one case parametrized over the two kinds of file, small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 29 | 50 | 11111 | 510521 | 133824 | 0.50 | 642 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository whose tracked root `go.mod` is missing from the working tree, each figure read from it, `dependencies`, `dependencies_direct` and `functions_tested`, is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 8 | 3 | 1 | 0 | 0 | 0 | 217 | 62 | 100 | 30033 | 1365165 | 242444 | 1.30 | 1259 | 1/2 | 1/5 | structural-owed |  |  | full |
| fix what verify-branch rejected: UNPINNED: the temporary folder holding the Python fast run's coverage data is removed afterwards ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 16 | 24 | 5924 | 250889 | 49813 | 0.21 | 183 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the temporary folder holding the Go fast run's cover profile is removed afterwards ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 15 | 28 | 5871 | 330735 | 61090 | 0.24 | 208 | unknown | unknown | unknown |  |  | pin |
| in a Go repository whose tracked root `go.mod` is missing from the working tree and whose `CLAUDE.md` declares no fast command, `unit_tests`, `unit_seconds` and `functions_tested` are left out of the object and each named with its reason in one stderr line, exit 0 (it currently exits 2 with a `TypeError`: `go_fast_run_figures` is handed no command); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 6 | 3 | 0 | 0 | 0 | 0 | 138 | 54 | 88 | 20360 | 1159375 | 160840 | 0.72 | 940 | unknown | 1/5 | structural-owed |  |  | full |
| in a Python repository a tracked `requirements*.txt` or `requirements*.in` file that cannot be decoded as UTF-8, such as one in UTF-16, leaves `dependencies` or `dependencies_direct` respectively out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently exits 2 with a `UnicodeDecodeError`); one parametrized case over the two kinds of file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 178 | 61 | 110 | 25945 | 1085894 | 220937 | 0.92 | 1332 | unknown | 0/5 | nothing-left |  |  | full |
| `build_bytes` in a Python repository counts a tracked symbolic link under the shipped folder as the link's own size, never as its target's; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 77 | 31 | 52 | 11656 | 498305 | 109709 | 0.44 | 641 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository where a tracked path under the shipped folder is missing from the working tree, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it is currently printed too low, with nothing on stderr); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 87 | 32 | 46 | 12896 | 438147 | 106036 | 0.44 | 649 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository where the parent folder of a tracked path under the shipped folder has been replaced by a file in the working tree, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently raises `NotADirectoryError`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 6 | 2 | 0 | 0 | 0 | 0 | 114 | 40 | 70 | 15308 | 696270 | 153063 | 0.75 | 767 | 1/2 | 0/5 | nothing-left |  |  | full |
| in a repository where the parent folder of a tracked source file has been replaced by a file in the working tree, each figure read from that source file is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0 (`line_count` currently raises `NotADirectoryError`, exit 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 81 | 31 | 56 | 11760 | 559956 | 122641 | 0.48 | 641 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository where the parent folder of a tracked `requirements*.txt` or `requirements*.in` file has been replaced by a file in the working tree, `dependencies` or `dependencies_direct` respectively is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0; one parametrized case over the two kinds of file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 80 | 31 | 54 | 11338 | 573937 | 130809 | 0.50 | 605 | unknown | 0/5 | nothing-left |  |  | full |
| whatever keeps a figure from being read, any `OSError` or any `ValueError` (a `UnicodeDecodeError` is one) raised while that figure is computed, in a Python and in a Go repository alike, leaves only the figures computed from that input out of the object, each named with its reason in one stderr line, every other figure still printed, exit 0: each group of figures is computed under one shared guard for these two kinds of error in place of a separate handler per file kind, and any other kind of error still ends the command; one parametrized case that makes the reading of each kind of input fail with each kind of error; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 7 | 2 | 1 | 0 | 0 | 0 | 328 | 66 | 104 | 48766 | 1672928 | 292321 | 1.60 | 1154 | 1/2 | 0/5 | nothing-left |  |  | full |
| `dependencies` in a Python repository counts the lines of its `requirements*.txt` files that pin a package: one with extras (`foo[bar]==1`) counts, one with no `==` pin does not, and one whose only `==` stands in an environment marker or a comment does not; one parametrized case; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 14 | 22 | 4509 | 235401 | 46708 | 0.19 | 198 | unknown | unknown | unknown |  |  | pin |
| `dependencies_direct` in a Python repository counts each requirement given only as a URL, such as `git+https://example.test/a.git`, in its `requirements*.in` files as a dependency of its own, two different URLs counting two (both currently count as one package named `git`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 10 | 4 | 0 | 0 | 0 | 0 | 143 | 60 | 96 | 20984 | 872591 | 203115 | 0.81 | 1222 | unknown | 0/5 | nothing-left |  |  | full |
| `functions_tested` in a Go repository matches each line of the cover report by the file's full module path, so of two files of the same name in different folders only the functions of the one that ran are counted; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 16 | 30 | 6115 | 391568 | 64554 | 0.26 | 174 | unknown | unknown | unknown |  |  | pin |
| in a Go repository with a tracked `_test.go` file that cannot be decoded as UTF-8, such as one in UTF-16, `total_tests` and `unit_tests` are left out of the object and each named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 109 | 31 | 56 | 16037 | 616268 | 130660 | 0.55 | 710 | unknown | 0/5 | nothing-left |  |  | full |
| in a Go repository whose tracked root `go.mod` holds a byte that is not UTF-8, such as a Latin-1 letter in a comment, `dependencies`, `dependencies_direct` and `functions_tested` are left out of the object and each named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 51 | 13 | 26 | 7353 | 335818 | 60090 | 0.26 | 188 | unknown | unknown | unknown |  |  | pin |
| in a repository where a tracked source file has been replaced by a directory in the working tree, each figure read from that file is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2 with an `IsADirectoryError`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 110 | 35 | 56 | 16396 | 632503 | 129053 | 0.55 | 667 | unknown | 0/5 | nothing-left |  |  | full |
| the case `test_an_oserror_or_valueerror_reading_an_input_leaves_out_only_its_figures_and_any_other_error_ends_the_command` in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` passes when the environment it is run in already holds `COVERAGE_PROCESS_START`, as it does when `codebase-health.sh` measures this repository: it removes that variable from its own environment before it runs the command, so that its stand-in for the fast run no longer writes `data.host.1` into the outer measurement's folder; every assertion unchanged, no case added, no production code and no file but that one changed ⟦diff-checked⟧ ⟦added⟧ ⟦criterion 2⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 14 | 28 | 4681 | 281169 | 41757 | 0.18 | 312 | n/a | n/a | n/a |  |  | full |
| in a Python repository whose `veri: shipped folder:` line names a folder that holds no tracked file, such as one that does not exist, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it is currently printed as 0, with nothing on stderr); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 74 | 26 | 46 | 10583 | 433955 | 107775 | 0.42 | 751 | unknown | 0/5 | nothing-left |  |  | full |
| fix what verify-branch rejected: UNPINNED: CH3, this repository's `CLAUDE.md` names `skills` as its shipped folder (changing it to `docs` leaves every test green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 30 | 9 | 18 | 4391 | 165790 | 36753 | 0.15 | 173 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: CH4, `SCRIPTS.md` has the script's entry (removing the entry's heading leaves every test green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 10 | 20 | 3958 | 205638 | 47395 | 0.18 | 191 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: CH4, `codebase-health.sh` passes its arguments to the module, so bad arguments exit 2 (dropping `"$@"` from the shim leaves every test green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 13 | 26 | 4726 | 240225 | 35418 | 0.16 | 178 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a source whose parent folder is now a file is reported as "is missing from the working tree" (dropping `NotADirectoryError` from that branch leaves every test green) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 13 | 24 | 3987 | 238907 | 42440 | 0.17 | 172 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a fast run in which no line-1 function is called still gives `functions_tested`, because the recorder creates the calls file at start-up ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 60 | 26 | 42 | 9232 | 601617 | 60485 | 0.30 | 215 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: the line-1 recorder records a function's resolved path, so one imported through a symlinked path counts as tested ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 36 | 16 | 26 | 5379 | 286659 | 59151 | 0.23 | 180 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: a failed `go build` leaves `build_bytes` out with a stderr reason naming the `go build` failure ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 16 | 24 | 5002 | 282010 | 61731 | 0.23 | 168 | unknown | unknown | unknown |  |  | pin |
| fix what verify-branch rejected: UNPINNED: `selects_subset` accepts only a command that starts with the declared all-tests command followed by ` TESTS=` ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 15 | 28 | 5142 | 309111 | 39554 | 0.18 | 179 | unknown | unknown | unknown |  |  | pin |
| `functions_tested` in a Python repository does not count a one-line function that is its module's first statement, whatever line it stands on, when the fast run only imports the module, and counts it when the run calls it: a module holding `# a`, `# b`, `def never(): return 1` gives 0, not today's 1: coverage records the module's own entry as an arc ending on that line and `entered` in `skills/tdd/scripts/veri/python_coverage.py` allows for it on line 1 only; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 91 | 28 | 54 | 12804 | 533937 | 104986 | 0.44 | 710 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository a tracked `*_test.go` file that is missing or cannot be read leaves `total_tests` and `unit_tests` in the object, with no stderr line naming either; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 15 | 26 | 5717 | 334415 | 69594 | 0.26 | 188 | unknown | unknown | unknown |  |  | pin |
| in a Go repository with no `go` executable whose declared fast command succeeds, the stderr line that names `functions_tested` gives `no go executable` as its reason; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 13 | 22 | 4798 | 225893 | 53990 | 0.21 | 172 | unknown | unknown | unknown |  |  | pin |
| what the caller's `PYTEST_ADDOPTS` already holds still reaches the fast run and the pytest collection, beside the option that keeps pytest from writing its cache, as the caller's `GOFLAGS` does in a Go repository; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 84 | 32 | 56 | 12086 | 645313 | 136438 | 0.53 | 707 | unknown | 0/5 | nothing-left |  |  | full |
| in a Python repository a method that starts below line 1 and is called by the fast run does not make a never-called function of the same name on line 1 of the same file count in `functions_tested`; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 52 | 22 | 34 | 7374 | 421556 | 60184 | 0.27 | 282 | unknown | unknown | unknown |  |  | pin |
| a repository with a tracked `.py` file and a tracked `go.mod` only in a subfolder is measured as Python: `functions` counts its Python functions; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 40 | 17 | 30 | 6099 | 348360 | 47530 | 0.21 | 235 | unknown | unknown | unknown |  |  | pin |
| a repository with no tracked `.py` file and a tracked `go.mod` only in a subfolder exits 3 with nothing on stdout; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 14 | 26 | 4761 | 273931 | 48905 | 0.20 | 194 | unknown | unknown | unknown |  |  | pin |
| `total_tests` in a Python repository counts only the cases pytest's collection lists: a line of its warnings summary that holds `::`, such as the one of a test module whose import warns with `std::string is old`, is not counted (it is today: 3 for a module with one test); medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 75 | 27 | 50 | 10680 | 448455 | 120139 | 0.45 | 775 | unknown | 0/5 | nothing-left |  |  | full |
| `functions_tested` in a Python repository counts a called one-line function whose decorator stands on line 1 of its file, such as `@staticmethod` above `def called(): return 1` (it is not counted today); medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 115 | 40 | 66 | 16402 | 792984 | 131563 | 0.57 | 813 | unknown | 0/5 | nothing-left |  |  | full |
| `functions_tested` in a Python repository does not count a never-called one-line function whose decorator stands on line 1 of its file when the fast run only imports the module; the step before this one leaves this so, and no production code changes; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 18 | 30 | 6570 | 459322 | 65194 | 0.27 | 224 | unknown | unknown | unknown |  |  | pin |
| `unit_tests` in a Go repository counts the tests of a `_test.go` file that has no build constraint but holds a line starting `//go:build ` after its `package` clause, inside a raw string (they are not counted today); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 107 | 35 | 54 | 15852 | 559116 | 113793 | 0.50 | 808 | unknown | 0/5 | nothing-left |  |  | full |
| `unit_tests` in a Go repository does not count the tests of a `_test.go` file whose `//go:build ` line follows a `/* … */` comment that holds a line starting `package ` (they are counted today, because `count_file` ends the header at that line); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 2⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 90 | 25 | 40 | 12970 | 348498 | 138564 | 0.51 | 706 | unknown | 0/5 | nothing-left |  |  | full |
| `build_bytes` in a Python repository is the same when the `veri: shipped folder:` line names the folder as `./skills` as when it names it `skills` (it is left out today); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 5 | 2 | 0 | 0 | 0 | 0 | 62 | 30 | 48 | 8882 | 423554 | 107306 | 0.40 | 686 | unknown | 0/5 | nothing-left |  |  | full |
| `unit_tests` in a Python repository does not count the deselected cases of pytest's summary line, such as the 2 of `3 passed, 2 deselected in 0.01s`; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 38 | 18 | 28 | 5206 | 355980 | 59170 | 0.24 | 189 | unknown | unknown | unknown |  |  | pin |
| `unit_tests` in a Python repository does not count the warnings of pytest's summary line, such as the 2 of `3 passed, 2 warnings in 0.01s`; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 12 | 24 | 4242 | 213825 | 34808 | 0.15 | 179 | unknown | unknown | unknown |  |  | pin |
| `unit_tests` in a Python repository is the sum over the summary lines of two pytest runs that one fast command makes; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 17 | 32 | 5581 | 339936 | 44593 | 0.20 | 187 | unknown | unknown | unknown |  |  | pin |
| `unit_tests` in a Python repository does not count a pytest summary line the fast command writes on stderr; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 13 | 24 | 4588 | 260299 | 50428 | 0.20 | 177 | unknown | unknown | unknown |  |  | pin |
| a fast command killed by a signal leaves `unit_tests`, `unit_seconds` and `functions_tested` out of the object, in a Python and in a Go repository, one row each; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 14 | 26 | 5752 | 286543 | 53539 | 0.22 | 181 | unknown | unknown | unknown |  |  | pin |
| a fast command that exits 5 leaves `unit_tests`, `unit_seconds` and `functions_tested` out of the object, in a Python and in a Go repository, one row each; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 35 | 17 | 26 | 5217 | 289385 | 48631 | 0.20 | 171 | unknown | unknown | unknown |  |  | pin |
| `functions` in a Go repository counts both of two functions that stand between block comments, one comment before each and one after each; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 22 | 4016 | 208511 | 46198 | 0.18 | 165 | unknown | unknown | unknown |  |  | pin |
| `functions` in a Go repository does not count a `func ` in the middle of a line; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 13 | 24 | 4786 | 243384 | 43006 | 0.18 | 170 | unknown | unknown | unknown |  |  | pin |
| `functions_tested` in a Go repository is matched by the module path of the `module` line of `go.mod`, not by a comment line above it that holds `module x`; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 11 | 20 | 4316 | 203733 | 50090 | 0.19 | 166 | unknown | unknown | unknown |  |  | pin |
| `dependencies_direct` in a Go repository counts a required module whose line ends in a comment other than `// indirect`; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 15 | 26 | 4838 | 304243 | 50954 | 0.21 | 171 | unknown | unknown | unknown |  |  | pin |
| a `require (` left open in `go.mod` after an earlier closed one leaves `dependencies` and `dependencies_direct` out of the object; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 10 | 20 | 3754 | 188489 | 40592 | 0.16 | 167 | unknown | unknown | unknown |  |  | pin |
| `functions_tested` in a Python repository counts both of two called one-line functions of the same name that stand on line 1 of two files; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 23 | 36 | 7096 | 456445 | 60102 | 0.27 | 222 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `total_tests` when pytest's collection fails gives the reason `pytest collection exited <n>`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 31 | 14 | 24 | 4599 | 210117 | 41566 | 0.17 | 173 | unknown | unknown | unknown |  |  | pin |
| the stderr line for each of the three run figures when the fast command fails gives the reason `the fast command exited <n>`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 34 | 15 | 26 | 4986 | 305029 | 46258 | 0.20 | 179 | unknown | unknown | unknown |  |  | pin |
| the stderr line for each of the three run figures when the repository has no fast command gives the reason `no fast test command gave it`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 11 | 22 | 4136 | 213637 | 39983 | 0.16 | 173 | unknown | unknown | unknown |  |  | pin |
| the stderr line for a dependency figure with no tracked file to read gives the reason `no tracked requirements*.txt file` or `no tracked requirements*.in file`, word for word, one row for each kind of file; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 25 | 10 | 20 | 3710 | 195871 | 36958 | 0.15 | 138 | unknown | unknown | unknown |  |  | pin |
| the stderr line for each dependency figure when a `require (` is left open gives the reason `a require block in go.mod is never closed`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 27 | 10 | 20 | 4013 | 188374 | 36393 | 0.15 | 163 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `build_bytes` in a Go repository on a machine with no `go` gives the reason `no go executable`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 11 | 20 | 4417 | 203844 | 48416 | 0.19 | 173 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `functions_tested` when the cover report fails gives the reason `go tool cover exited <n>`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 11 | 20 | 4163 | 190699 | 45967 | 0.18 | 175 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `build_bytes` when the shipped folder has no tracked file gives the reason `the shipped folder <folder>/ holds no tracked file`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 10 | 20 | 3746 | 186927 | 40619 | 0.16 | 171 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `build_bytes` in a Python repository that declares no shipped folder gives the reason `CLAUDE.md names no shipped folder`, word for word, one row with a `CLAUDE.md` that has no such line and one with no `CLAUDE.md` at all; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 21 | 9 | 18 | 3304 | 168426 | 42051 | 0.16 | 164 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `build_bytes` when a `go` command fails gives the reason `go <list or build> exited <n>`, word for word, one row for each of the two; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 10 | 20 | 3935 | 182330 | 35535 | 0.15 | 170 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `build_bytes` in a Go repository with no program gives the reason `no main package`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 23 | 11 | 22 | 3481 | 218076 | 45940 | 0.17 | 170 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `functions` and `functions_tested` when a code file has a syntax error gives the reason `<file> does not parse`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 12 | 24 | 4100 | 250998 | 50101 | 0.19 | 175 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `functions_tested` when the fast run leaves no coverage record gives the reason `coverage did not start in the fast run`, word for word, one row with no data file and one with no calls file of the line-1 plugin; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 29 | 12 | 24 | 4155 | 285747 | 50432 | 0.20 | 176 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `functions_tested` when the reader of the coverage data fails gives the reason `reading the coverage data exited <n>`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 21 | 9 | 18 | 3263 | 161417 | 38753 | 0.15 | 154 | unknown | unknown | unknown |  |  | pin |
| the stderr line for `total_tests` and `unit_tests` when a tracked `_test.go` file is not UTF-8 gives the reason `<file>: <the decoding error>`, word for word; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 33 | 13 | 24 | 5265 | 253351 | 46214 | 0.19 | 174 | unknown | unknown | unknown |  |  | pin |
| the stderr line for a figure whose input raises an `OSError` when it is read gives the reason `<input>: <the error>`, word for word, one row for each input the command names in words: `pytest collection`, `the fast run`, `the coverage data`, `go tool cover`, `the built programs` and `a file the shipped folder is read from`; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 41 | 14 | 22 | 6118 | 263526 | 61385 | 0.24 | 178 | unknown | unknown | unknown |  |  | pin |
| the fast run's `PYTHONPATH` is the caller's own value, with no folder added, when no measured function has its body on line 1 of its file; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 39 | 16 | 28 | 5975 | 343027 | 47327 | 0.21 | 180 | unknown | unknown | unknown |  |  | pin |
| the fast run's `PYTHONPATH` stays unset when the caller has none and no measured function has its body on line 1 of its file; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 45 | 19 | 36 | 6666 | 360283 | 39493 | 0.20 | 183 | unknown | unknown | unknown |  |  | pin |
| a tracked `myconftest.py` is counted as a code file, not as a test file; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 26 | 11 | 22 | 3672 | 210248 | 38155 | 0.15 | 161 | unknown | unknown | unknown |  |  | pin |
| `functions_tested` in a Python repository counts the called functions of each of two code files that have the same name in different folders; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 47 | 18 | 32 | 7102 | 364938 | 50237 | 0.23 | 191 | unknown | unknown | unknown |  |  | pin |
| `build_bytes` in a Python repository adds nothing for a folder whose path only contains the shipped folder's name, such as `other/skills/` beside `skills/`; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 24 | 10 | 20 | 3280 | 197297 | 50388 | 0.18 | 166 | unknown | unknown | unknown |  |  | pin |
| `build_bytes` in a Go repository with a plain file named `cmd` and no `cmd/` folder is still the size of its main packages; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 28 | 11 | 20 | 4164 | 192015 | 37800 | 0.16 | 185 | unknown | unknown | unknown |  |  | pin |
| `functions` in a Python repository does not count a lambda; earlier steps of this plan already give this, so its one case passes as the code stands and no production code changes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 1 | 0 | 0 | 0 | 0 | 32 | 13 | 26 | 4388 | 247465 | 37033 | 0.16 | 174 | unknown | unknown | unknown |  |  | pin |
| fix the CI failure: `skills/tdd/scripts/tests/py/test_codebase_health_process.py` — 17 cases fail on CI, such as `test_total_tests_is_the_number_of_cases_pytest_collects_at_the_root_each_parametrized_case_counted` with `assert (0, None) == (0, 5)` and `total_tests left out: pytest collection exited 1`: the measured repository's `python3` is the first one on `PATH`, and on CI that one has no pytest, coverage or xdist, since `make install-dev` puts them in the `VERI_VENV` environment that CI does not put on `PATH`; every case of the file passes whatever `python3` comes first on the caller's `PATH`, the cases that need these tools giving the measured repository a `python3` that has them; reproduced here by running the file through `make test TESTS=…` with the `VERI_VENV` `bin` folder taken off `PATH`; no production code and no assertion changes ⟦ci-repair⟧ ⟦criterion 4⟧ | 5 | 1 | 0 | 0 | 0 | 0 | 130 | 38 | 62 | 16307 | 1153932 | 251121 | 1.00 | 3478 | 1/2 | 0/5 | nothing-left |  |  | full |

Adjudications: retry 0, bail 1, route 0, unparsed 0

The figure comparable across runs is turns, the same measurement on any model; dollars are not comparable, the same measurement only at the same VERI_MODEL, VERI_MODEL_DEVELOPER, VERI_MODEL_VERIFIER, VERI_MODEL_REVISE and VERI_MODEL_REVISE_GREEN.

#### By refactor pass

| step | pass | refactor | stopped | verdict | revise | wall s | $ |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `coverage` at version 7.18.1 is a direct pin of `requirements-dev.in`, locked in `requirements-dev.txt` with a sha256 hash for each platform the lock's header lists for a package with platform wheels, by the steps that header gives; the case is small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py`; the shared development environment already holds that version, so no leaf installs anything ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 8 | 0.05 |
| `codebase-health.sh` given any argument prints its usage line on stderr and nothing on stdout, and exits 2; the step adds the script, which takes no argument, with its module `veri/codebase_health.py`, its entry in `skills/tdd/SCRIPTS.md` and its line in the group Conductors and operator tools of `skills/tdd/scripts/veri/README.md`; the case is small, in the new `skills/tdd/scripts/tests/py/unit/test_codebase_health.py`, as is every later case of this plan that names no other file ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 9 | 0.06 |
| `codebase-health.sh`, run with no argument at the root of a Python repository (one with a tracked `.py` file), prints one JSON object whose `commit` is the full sha of `HEAD` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.08 |
| in a repository with neither a tracked `.py` file nor a tracked `go.mod` at its root, `codebase-health.sh` prints nothing on stdout, says so on stderr and exits 3 ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.09 |
| `code_files`, `code_lines`, `test_files` and `test_lines` are right for a Python repository and for a Go one (one with a tracked `go.mod` at its root, whether or not it also has `.py` files) alike, by CH1's definitions: tracked `.py`, `.go`, `.sh`, `.js` and `.css` files, a symbolic link and any other extension excluded, a test file being one named `test_*.py`, `*_test.go` or `conftest.py` or lying under a folder named `tests` or `testdata` at any depth, and a last line without a newline counted; one case parametrized over the two languages, each over a tree holding each kind ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.11 |
| `code_files_over` counts the code files longer than 400 lines and `test_files_over` the test files longer than 1,000, a file of exactly 400 or 1,000 lines not counted; one case over a tree holding a file at each limit and one a line past it ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 8 | 0.04 |
| `cores` is the number of processors in this process's CPU affinity, not the machine's count, on a platform that gives an affinity ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.06 |
| `cores` is the machine's processor count on a platform that gives no CPU affinity, such as macOS ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 10 | 0.05 |
| `functions` in a Python repository is the number of `def` and `async def` functions and methods, nested ones among them, in its `.py` code files, those in test files, in strings and in comments not counted ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.06 |
| in a Python repository with a tracked `.py` code file that does not parse, `functions` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.06 |
| `functions` in a Go repository is the number of functions and methods declared in its `.go` code files, those in test files, in raw strings and in block comments not counted ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 42 | 0.15 |
| `functions` in a Go repository still counts a function declared after a quoted string or a rune literal that holds an escaped quote (`"\""`, `'\''`) and before a later such literal; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 14 | 0.06 |
| `functions` counts only the code files of the language measured: in a Go repository that also has `.py` code files only the functions of its `.go` files, and in a Python repository that also has `.go` code files only those of its `.py` files; one parametrized case over the two, small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 12 | 0.06 |
| `total_tests` in a Go repository is the number of top-level `Test` functions (`TestMain` is not one) in its `_test.go` files, whatever a file's `//go:build` line ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.08 |
| `total_tests` in a Go repository does not count a top-level function whose name only begins with `Test` and goes on with a lowercase letter, such as `func Testimony()`, which Go does not treat as a test, while `func Test(t *testing.T)`, `func Test_x(t *testing.T)` and `func Test1(t *testing.T)` are counted; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 35 | 0.15 |
| in a Python repository whose pytest collection exits non-zero, `total_tests` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 ⟦criterion 4⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 136 | 0.31 |
| `total_tests` in a Python repository is the number of cases pytest collects at its root, each parametrized case counted; the case is medium, marked `process`, on a real git repository built with `repo_builder.new_repo` and a real pytest, in the new `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 51 | 0.17 |
| in a Python repository where pytest collects no cases, its collection exiting 5, `total_tests` is 0, not left out, and no stderr line names it; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.10 |
| `dependencies` and `dependencies_direct` in a Python repository are the distinct packages pinned with `==` in its tracked `requirements*.txt` files, and the distinct packages its tracked `requirements*.in` files name, comments, hashes, continuation lines and `-r`/`-c` option lines not counted ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.08 |
| in a Python repository `dependencies` and `dependencies_direct` each count one package once when its requirements files spell its name differently, such as `Foo_bar`, `foo-bar` and `foo.bar`: Python package names ignore case and treat runs of `-`, `_` and `.` as the same; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| in a Python repository with no tracked `requirements*.txt` or `requirements*.in` file, `dependencies` or `dependencies_direct` respectively is left out and named on stderr, never 0, exit 0; one parametrized case over the two kinds of file ⟦criterion 4⟧ | 1 | 1/5 | nothing-structural | PASS | 0 | 115 | 0.20 |
| `dependencies` and `dependencies_direct` in a Go repository are the modules its root `go.mod` requires, in the block form and the one-line form alike, and those of them without `// indirect` ⟦criterion 1⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 51 | 0.19 |
| in a Go repository a comment at the end of a module line of a `require (` block that holds a closing parenthesis, such as `example.test/a v1.0.0 // indirect (see notes)`, does not end the block: the modules after it are counted in `dependencies`, and in `dependencies_direct` when they have no `// indirect`; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 1086 | 0.23 |
| in a Go repository whose root `go.mod` has a `require (` block with no closing parenthesis, `dependencies` and `dependencies_direct` are left out, each named with its reason in one stderr line, every other figure still printed, exit 0, and the command ends at once however many module lines with a `//` comment the block holds: the pattern that reads the block must not backtrack exponentially on it, as `GO_REQUIRE` does now; the fixture of the case holds at most 5 such lines, on which the present code answers 0 in under a second instead of hanging; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.12 |
| in a repository for which `detect_test_command` resolves no command for the tier `fast`, `unit_tests`, `unit_seconds` and `functions_tested` are left out and named on stderr with that reason, and every other figure is printed, exit 0 ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 32 | 0.16 |
| `unit_tests` in a Python repository is the number of passed, skipped, xfailed and xpassed cases of a run of its fast command, the one `detect_test_command` resolves for the tier `fast`; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 38 | 0.16 |
| in a Python repository whose fast command exits 0 but reports no pytest case counts, such as `python3 -m unittest`, `unit_tests` is left out and named with its reason in one stderr line, never 0, exit 0; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.07 |
| `unit_seconds` is the wall time of that one fast run in whole seconds, read from an injected clock ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.07 |
| `functions_tested` in a Python repository is the number of the functions `functions` counts of which some statement of the body ran during that same fast run, so a function whose module was only imported is not counted; coverage is turned on through the environment the fast command is started with, never by changing the command, and nothing put on the repository's import path may shadow one of its modules (`veri/` itself never goes there); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 72 | 0.28 |
| in a Python repository whose own environment has no coverage.py, the fast command still runs and gives `unit_tests` and `unit_seconds`, and `functions_tested` alone is left out and named on stderr, exit 0 (PRD call C9); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.09 |
| `unit_tests` in a Go repository whose fast command succeeds is the number of top-level `Test` functions (`TestMain` is not one) in its `_test.go` files that have no `//go:build` line ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 34 | 0.13 |
| `unit_seconds` in a Go repository whose fast command succeeds is the wall time of its one fast run in whole seconds, read from the same injected clock as in a Python repository; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 31 | 0.16 |
| a fast command that exits non-zero leaves out `unit_tests`, `unit_seconds` and `functions_tested`, all three named on stderr with its exit code, every other figure still printed, exit 0; one parametrized case over a Python and a Go repository ⟦criterion 2⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 141 | 0.32 |
| `functions_tested` in a Go repository is the number of the functions `functions` counts that the fast run entered, one entered only by another package's test among them; coverage is turned on through `GOFLAGS`; medium, `process`, a real `go` on a module with no dependency, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 285 | 0.53 |
| what the caller's `GOFLAGS` already holds still reaches the Go fast run beside the coverage flags: with a `-tags` value there, a test file that needs that tag is run; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 27 | 0.13 |
| the Go fast run is never answered from Go's test cache: measured twice with nothing changed, a test that appends a line to a file outside the repository has appended two; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 17 | 0.10 |
| in a Python repository whose `CLAUDE.md` has no line `veri: shipped folder: <path>`, or that has no `CLAUDE.md`, `build_bytes` is left out and named on stderr, exit 0; one parametrized case ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 37 | 0.17 |
| `build_bytes` in a Python repository is the bytes of the tracked files under the folder that the line `veri: shipped folder: <path>` of its `CLAUDE.md` names, backticks around the path allowed, an untracked file there not counted ⟦criterion 3⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 156 | 0.27 |
| `build_bytes` in a Python repository is the same when the folder its `CLAUDE.md` line `veri: shipped folder: <path>` names is written with a trailing slash, such as `skills/`, as without one, never 0 for a folder that holds tracked bytes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| in a Go repository whose programs `go` cannot list or build, such as one with a `.go` file that does not compile, `build_bytes` is left out and named on stderr, every other figure still printed, exit 0; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.12 |
| `build_bytes` in a Go repository with no `cmd/` folder is the summed size of the programs built from every main package of the module, two whose folders share a base name both counted; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.11 |
| `build_bytes` in a Go repository with a `cmd/` folder is the summed size of the programs built from `cmd/*`, a main package elsewhere not built; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.10 |
| in a Go repository with no main package at all, `build_bytes` is left out and named on stderr, never 0, exit 0; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.14 |
| the working tree is the same before and after a whole measurement, ignored and untracked files included (no `.pytest_cache`, `__pycache__`, coverage data, profile or built program left, and nothing that was there removed), file for file and byte for byte; one parametrized case over a Python and a Go repository, medium, `process`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.12 |
| `make install-dev` installs coverage 7.18.1 from its compiled wheel on every Python `venv_builder` accepts that has its own coverage wheel, 3.12 and 3.13: `requirements-dev.txt` locks `coverage==7.18.1` with the sha256 PyPI publishes for the `cp312` and the `cp313` wheel of each of the four platforms the header lists, eight hashes, where today it holds only the four `cp312` ones and `pip install --require-hashes` refuses the package on Python 3.13; the header says a package whose wheels are built per Python version carries one hash per platform and per Python version, step 2 run once per `--python-version`; the case `test_coverage_7_18_1_is_a_direct_pin_locked_with_one_sha256_hash_per_platform_issue_6605` changes to expect the Python versions the header names times its platforms; small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| fix the branch checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_leaf_env_allow_list.py — FAILED skills/tdd/scripts/tests/py/unit/test_leaf_env_allow_list.py::test_3976_every_environment_variable_a_leafs_scripts_read_by_name_passes_the_allow_list_or_is_exempt_by_reason - AssertionError: assert ['PYTHONPATH'] == [] ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 6 | 0.04 |
| in a Go repository (one with a tracked `go.mod` at its root) with no tracked `_test.go` file, `total_tests` is 0, not left out, and no stderr line names it; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦criterion 1⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.12 |
| in a Python repository that also has a tracked `_test.go` file and whose pytest collection exits non-zero, `total_tests` is left out of the object, not given as the count of Go test functions, and named with its reason in one stderr line, every other figure still printed, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 16 | 0.08 |
| fix what verify-branch rejected: UNPINNED: CH4: a Go measurement with no `go` executable leaves the figures needing it out, names them and exits 0 (currently exits 2) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 37 | 0.20 |
| fix what verify-branch rejected: UNPINNED: CH4: a tracked dangling symlink under the shipped folder does not abort the measurement (currently exits 2) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.09 |
| fix what verify-branch rejected: UNPINNED: `functions_tested` counts a function that ran and whose first statement is a decorated `def` or class (the behaviour is also wrong) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.10 |
| fix what verify-branch rejected: UNPINNED: a tracked source file missing from the working tree leaves its figures out, names them on stderr and exits 0 (it currently crashes with exit 2) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| in a Go repository, a tracked `_test.go` file missing from the working tree makes `count_file` raise before counting its tests, so `total_tests` and `unit_tests` are printed too low and not named on stderr: both are left out of the object and each named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 25 | 0.12 |
| in a Go repository, a missing tracked file that is not a `_test.go` file must not leave `total_tests` or `unit_tests` out, since both can still be counted; `if missing:` in `repository_figures` currently drops them for any missing source file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.10 |
| in a Go repository with a tracked non-test `.go` file missing, `functions` is left out but `functions_tested` is still printed, counted over only the other files: it is left out too and named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.12 |
| in a Python repository, a tracked code file that is missing or does not parse leaves `functions` out, but `functions_tested` is still printed, counted over only the other files: it is left out too and named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 23 | 0.11 |
| in a Python repository where a tracked `requirements*.txt` or `requirements*.in` file is missing from the working tree, `dependencies` or `dependencies_direct` respectively is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently exits 2 with no output); one case parametrized over the two kinds of file, small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 21 | 0.11 |
| in a Go repository whose tracked root `go.mod` is missing from the working tree, each figure read from it, `dependencies`, `dependencies_direct` and `functions_tested`, is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 1/5 | structural-owed | PASS | 1 | 439 | 0.89 |
| in a Go repository whose tracked root `go.mod` is missing from the working tree and whose `CLAUDE.md` declares no fast command, `unit_tests`, `unit_seconds` and `functions_tested` are left out of the object and each named with its reason in one stderr line, exit 0 (it currently exits 2 with a `TypeError`: `go_fast_run_figures` is handed no command); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 1/5 | structural-owed | PASS | 0 | 134 | 0.24 |
| in a Python repository a tracked `requirements*.txt` or `requirements*.in` file that cannot be decoded as UTF-8, such as one in UTF-16, leaves `dependencies` or `dependencies_direct` respectively out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently exits 2 with a `UnicodeDecodeError`); one parametrized case over the two kinds of file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 48 | 0.22 |
| `build_bytes` in a Python repository counts a tracked symbolic link under the shipped folder as the link's own size, never as its target's; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.12 |
| in a Python repository where a tracked path under the shipped folder is missing from the working tree, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it is currently printed too low, with nothing on stderr); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.11 |
| in a Python repository where the parent folder of a tracked path under the shipped folder has been replaced by a file in the working tree, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently raises `NotADirectoryError`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.10 |
| in a repository where the parent folder of a tracked source file has been replaced by a file in the working tree, each figure read from that source file is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0 (`line_count` currently raises `NotADirectoryError`, exit 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.11 |
| in a Python repository where the parent folder of a tracked `requirements*.txt` or `requirements*.in` file has been replaced by a file in the working tree, `dependencies` or `dependencies_direct` respectively is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0; one parametrized case over the two kinds of file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 24 | 0.13 |
| whatever keeps a figure from being read, any `OSError` or any `ValueError` (a `UnicodeDecodeError` is one) raised while that figure is computed, in a Python and in a Go repository alike, leaves only the figures computed from that input out of the object, each named with its reason in one stderr line, every other figure still printed, exit 0: each group of figures is computed under one shared guard for these two kinds of error in place of a separate handler per file kind, and any other kind of error still ends the command; one parametrized case that makes the reading of each kind of input fail with each kind of error; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 29 | 0.15 |
| `dependencies_direct` in a Python repository counts each requirement given only as a URL, such as `git+https://example.test/a.git`, in its `requirements*.in` files as a dependency of its own, two different URLs counting two (both currently count as one package named `git`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 2 | 0/5 | nothing-left | skipped | 0 | 42 | 0.20 |
| in a Go repository with a tracked `_test.go` file that cannot be decoded as UTF-8, such as one in UTF-16, `total_tests` and `unit_tests` are left out of the object and each named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.10 |
| in a repository where a tracked source file has been replaced by a directory in the working tree, each figure read from that file is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2 with an `IsADirectoryError`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.11 |
| in a Python repository whose `veri: shipped folder:` line names a folder that holds no tracked file, such as one that does not exist, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it is currently printed as 0, with nothing on stderr); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 26 | 0.11 |
| `functions_tested` in a Python repository does not count a one-line function that is its module's first statement, whatever line it stands on, when the fast run only imports the module, and counts it when the run calls it: a module holding `# a`, `# b`, `def never(): return 1` gives 0, not today's 1: coverage records the module's own entry as an arc ending on that line and `entered` in `skills/tdd/scripts/veri/python_coverage.py` allows for it on line 1 only; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 18 | 0.10 |
| what the caller's `PYTEST_ADDOPTS` already holds still reaches the fast run and the pytest collection, beside the option that keeps pytest from writing its cache, as the caller's `GOFLAGS` does in a Go repository; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 20 | 0.09 |
| `total_tests` in a Python repository counts only the cases pytest's collection lists: a line of its warnings summary that holds `::`, such as the one of a test module whose import warns with `std::string is old`, is not counted (it is today: 3 for a module with one test); medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.14 |
| `functions_tested` in a Python repository counts a called one-line function whose decorator stands on line 1 of its file, such as `@staticmethod` above `def called(): return 1` (it is not counted today); medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 19 | 0.08 |
| `unit_tests` in a Go repository counts the tests of a `_test.go` file that has no build constraint but holds a line starting `//go:build ` after its `package` clause, inside a raw string (they are not counted today); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 32 | 0.11 |
| `unit_tests` in a Go repository does not count the tests of a `_test.go` file whose `//go:build ` line follows a `/* … */` comment that holds a line starting `package ` (they are counted today, because `count_file` ends the header at that line); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 22 | 0.19 |
| `build_bytes` in a Python repository is the same when the `veri: shipped folder:` line names the folder as `./skills` as when it names it `skills` (it is left out today); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 15 | 0.09 |
| fix the CI failure: `skills/tdd/scripts/tests/py/test_codebase_health_process.py` — 17 cases fail on CI, such as `test_total_tests_is_the_number_of_cases_pytest_collects_at_the_root_each_parametrized_case_counted` with `assert (0, None) == (0, 5)` and `total_tests left out: pytest collection exited 1`: the measured repository's `python3` is the first one on `PATH`, and on CI that one has no pytest, coverage or xdist, since `make install-dev` puts them in the `VERI_VENV` environment that CI does not put on `PATH`; every case of the file passes whatever `python3` comes first on the caller's `PATH`, the cases that need these tools giving the measured repository a `python3` that has them; reproduced here by running the file through `make test TESTS=…` with the `VERI_VENV` `bin` folder taken off `PATH`; no production code and no assertion changes ⟦ci-repair⟧ ⟦criterion 4⟧ | 1 | 0/5 | nothing-left | skipped | 0 | 13 | 0.11 |

#### Structural pass

Stopped: nothing-structural

#### Refactor totals

| step | passes | transforms | landed nothing | stopped |
| --- | ---: | ---: | ---: | --- |
| `coverage` at version 7.18.1 is a direct pin of `requirements-dev.in`, locked in `requirements-dev.txt` with a sha256 hash for each platform the lock's header lists for a package with platform wheels, by the steps that header gives; the case is small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py`; the shared development environment already holds that version, so no leaf installs anything ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `codebase-health.sh` given any argument prints its usage line on stderr and nothing on stdout, and exits 2; the step adds the script, which takes no argument, with its module `veri/codebase_health.py`, its entry in `skills/tdd/SCRIPTS.md` and its line in the group Conductors and operator tools of `skills/tdd/scripts/veri/README.md`; the case is small, in the new `skills/tdd/scripts/tests/py/unit/test_codebase_health.py`, as is every later case of this plan that names no other file ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `codebase-health.sh`, run with no argument at the root of a Python repository (one with a tracked `.py` file), prints one JSON object whose `commit` is the full sha of `HEAD` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a repository with neither a tracked `.py` file nor a tracked `go.mod` at its root, `codebase-health.sh` prints nothing on stdout, says so on stderr and exits 3 ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `code_files`, `code_lines`, `test_files` and `test_lines` are right for a Python repository and for a Go one (one with a tracked `go.mod` at its root, whether or not it also has `.py` files) alike, by CH1's definitions: tracked `.py`, `.go`, `.sh`, `.js` and `.css` files, a symbolic link and any other extension excluded, a test file being one named `test_*.py`, `*_test.go` or `conftest.py` or lying under a folder named `tests` or `testdata` at any depth, and a last line without a newline counted; one case parametrized over the two languages, each over a tree holding each kind ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `code_files_over` counts the code files longer than 400 lines and `test_files_over` the test files longer than 1,000, a file of exactly 400 or 1,000 lines not counted; one case over a tree holding a file at each limit and one a line past it ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `cores` is the number of processors in this process's CPU affinity, not the machine's count, on a platform that gives an affinity ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `cores` is the machine's processor count on a platform that gives no CPU affinity, such as macOS ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions` in a Python repository is the number of `def` and `async def` functions and methods, nested ones among them, in its `.py` code files, those in test files, in strings and in comments not counted ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository with a tracked `.py` code file that does not parse, `functions` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions` in a Go repository is the number of functions and methods declared in its `.go` code files, those in test files, in raw strings and in block comments not counted ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions` in a Go repository still counts a function declared after a quoted string or a rune literal that holds an escaped quote (`"\""`, `'\''`) and before a later such literal; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions` counts only the code files of the language measured: in a Go repository that also has `.py` code files only the functions of its `.go` files, and in a Python repository that also has `.go` code files only those of its `.py` files; one parametrized case over the two, small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `total_tests` in a Go repository is the number of top-level `Test` functions (`TestMain` is not one) in its `_test.go` files, whatever a file's `//go:build` line ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `total_tests` in a Go repository does not count a top-level function whose name only begins with `Test` and goes on with a lowercase letter, such as `func Testimony()`, which Go does not treat as a test, while `func Test(t *testing.T)`, `func Test_x(t *testing.T)` and `func Test1(t *testing.T)` are counted; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository whose pytest collection exits non-zero, `total_tests` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 ⟦criterion 4⟧ | 1 | 1 | 0 | structural-owed 1 |
| `total_tests` in a Python repository is the number of cases pytest collects at its root, each parametrized case counted; the case is medium, marked `process`, on a real git repository built with `repo_builder.new_repo` and a real pytest, in the new `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository where pytest collects no cases, its collection exiting 5, `total_tests` is 0, not left out, and no stderr line names it; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| `dependencies` and `dependencies_direct` in a Python repository are the distinct packages pinned with `==` in its tracked `requirements*.txt` files, and the distinct packages its tracked `requirements*.in` files name, comments, hashes, continuation lines and `-r`/`-c` option lines not counted ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository `dependencies` and `dependencies_direct` each count one package once when its requirements files spell its name differently, such as `Foo_bar`, `foo-bar` and `foo.bar`: Python package names ignore case and treat runs of `-`, `_` and `.` as the same; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository with no tracked `requirements*.txt` or `requirements*.in` file, `dependencies` or `dependencies_direct` respectively is left out and named on stderr, never 0, exit 0; one parametrized case over the two kinds of file ⟦criterion 4⟧ | 1 | 1 | 0 | nothing-structural 1 |
| `dependencies` and `dependencies_direct` in a Go repository are the modules its root `go.mod` requires, in the block form and the one-line form alike, and those of them without `// indirect` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository a comment at the end of a module line of a `require (` block that holds a closing parenthesis, such as `example.test/a v1.0.0 // indirect (see notes)`, does not end the block: the modules after it are counted in `dependencies`, and in `dependencies_direct` when they have no `// indirect`; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository whose root `go.mod` has a `require (` block with no closing parenthesis, `dependencies` and `dependencies_direct` are left out, each named with its reason in one stderr line, every other figure still printed, exit 0, and the command ends at once however many module lines with a `//` comment the block holds: the pattern that reads the block must not backtrack exponentially on it, as `GO_REQUIRE` does now; the fixture of the case holds at most 5 such lines, on which the present code answers 0 in under a second instead of hanging; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a repository for which `detect_test_command` resolves no command for the tier `fast`, `unit_tests`, `unit_seconds` and `functions_tested` are left out and named on stderr with that reason, and every other figure is printed, exit 0 ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `unit_tests` in a Python repository is the number of passed, skipped, xfailed and xpassed cases of a run of its fast command, the one `detect_test_command` resolves for the tier `fast`; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository whose fast command exits 0 but reports no pytest case counts, such as `python3 -m unittest`, `unit_tests` is left out and named with its reason in one stderr line, never 0, exit 0; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `unit_seconds` is the wall time of that one fast run in whole seconds, read from an injected clock ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions_tested` in a Python repository is the number of the functions `functions` counts of which some statement of the body ran during that same fast run, so a function whose module was only imported is not counted; coverage is turned on through the environment the fast command is started with, never by changing the command, and nothing put on the repository's import path may shadow one of its modules (`veri/` itself never goes there); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository whose own environment has no coverage.py, the fast command still runs and gives `unit_tests` and `unit_seconds`, and `functions_tested` alone is left out and named on stderr, exit 0 (PRD call C9); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `unit_tests` in a Go repository whose fast command succeeds is the number of top-level `Test` functions (`TestMain` is not one) in its `_test.go` files that have no `//go:build` line ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `unit_seconds` in a Go repository whose fast command succeeds is the wall time of its one fast run in whole seconds, read from the same injected clock as in a Python repository; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| a fast command that exits non-zero leaves out `unit_tests`, `unit_seconds` and `functions_tested`, all three named on stderr with its exit code, every other figure still printed, exit 0; one parametrized case over a Python and a Go repository ⟦criterion 2⟧ | 1 | 1 | 0 | structural-owed 1 |
| `functions_tested` in a Go repository is the number of the functions `functions` counts that the fast run entered, one entered only by another package's test among them; coverage is turned on through `GOFLAGS`; medium, `process`, a real `go` on a module with no dependency, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 1 | 0 | structural-owed 1 |
| what the caller's `GOFLAGS` already holds still reaches the Go fast run beside the coverage flags: with a `-tags` value there, a test file that needs that tag is run; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| the Go fast run is never answered from Go's test cache: measured twice with nothing changed, a test that appends a line to a file outside the repository has appended two; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository whose `CLAUDE.md` has no line `veri: shipped folder: <path>`, or that has no `CLAUDE.md`, `build_bytes` is left out and named on stderr, exit 0; one parametrized case ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build_bytes` in a Python repository is the bytes of the tracked files under the folder that the line `veri: shipped folder: <path>` of its `CLAUDE.md` names, backticks around the path allowed, an untracked file there not counted ⟦criterion 3⟧ | 1 | 1 | 0 | structural-owed 1 |
| `build_bytes` in a Python repository is the same when the folder its `CLAUDE.md` line `veri: shipped folder: <path>` names is written with a trailing slash, such as `skills/`, as without one, never 0 for a folder that holds tracked bytes; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository whose programs `go` cannot list or build, such as one with a `.go` file that does not compile, `build_bytes` is left out and named on stderr, every other figure still printed, exit 0; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build_bytes` in a Go repository with no `cmd/` folder is the summed size of the programs built from every main package of the module, two whose folders share a base name both counted; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build_bytes` in a Go repository with a `cmd/` folder is the summed size of the programs built from `cmd/*`, a main package elsewhere not built; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository with no main package at all, `build_bytes` is left out and named on stderr, never 0, exit 0; medium, `process`, a real `go`, in `test_codebase_health_process.py` ⟦criterion 3⟧ | 1 | 0 | 1 | nothing-left 1 |
| the working tree is the same before and after a whole measurement, ignored and untracked files included (no `.pytest_cache`, `__pycache__`, coverage data, profile or built program left, and nothing that was there removed), file for file and byte for byte; one parametrized case over a Python and a Go repository, medium, `process`, in `test_codebase_health_process.py` ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `make install-dev` installs coverage 7.18.1 from its compiled wheel on every Python `venv_builder` accepts that has its own coverage wheel, 3.12 and 3.13: `requirements-dev.txt` locks `coverage==7.18.1` with the sha256 PyPI publishes for the `cp312` and the `cp313` wheel of each of the four platforms the header lists, eight hashes, where today it holds only the four `cp312` ones and `pip install --require-hashes` refuses the package on Python 3.13; the header says a package whose wheels are built per Python version carries one hash per platform and per Python version, step 2 run once per `--python-version`; the case `test_coverage_7_18_1_is_a_direct_pin_locked_with_one_sha256_hash_per_platform_issue_6605` changes to expect the Python versions the header names times its platforms; small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix the branch checks failure of `make test PY_SELECT='-m tree_audit'`: skills/tdd/scripts/tests/py/unit/test_leaf_env_allow_list.py — FAILED skills/tdd/scripts/tests/py/unit/test_leaf_env_allow_list.py::test_3976_every_environment_variable_a_leafs_scripts_read_by_name_passes_the_allow_list_or_is_exempt_by_reason - AssertionError: assert ['PYTHONPATH'] == [] ⟦suite-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository (one with a tracked `go.mod` at its root) with no tracked `_test.go` file, `total_tests` is 0, not left out, and no stderr line names it; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦criterion 1⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository that also has a tracked `_test.go` file and whose pytest collection exits non-zero, `total_tests` is left out of the object, not given as the count of Go test functions, and named with its reason in one stderr line, every other figure still printed, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: CH4: a Go measurement with no `go` executable leaves the figures needing it out, names them and exits 0 (currently exits 2) ⟦passes-at-base⟧ ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: CH4: a tracked dangling symlink under the shipped folder does not abort the measurement (currently exits 2) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: `functions_tested` counts a function that ran and whose first statement is a decorated `def` or class (the behaviour is also wrong) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix what verify-branch rejected: UNPINNED: a tracked source file missing from the working tree leaves its figures out, names them on stderr and exits 0 (it currently crashes with exit 2) ⟦branch-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository, a tracked `_test.go` file missing from the working tree makes `count_file` raise before counting its tests, so `total_tests` and `unit_tests` are printed too low and not named on stderr: both are left out of the object and each named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository, a missing tracked file that is not a `_test.go` file must not leave `total_tests` or `unit_tests` out, since both can still be counted; `if missing:` in `repository_figures` currently drops them for any missing source file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository with a tracked non-test `.go` file missing, `functions` is left out but `functions_tested` is still printed, counted over only the other files: it is left out too and named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository, a tracked code file that is missing or does not parse leaves `functions` out, but `functions_tested` is still printed, counted over only the other files: it is left out too and named with its reason in one stderr line, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository where a tracked `requirements*.txt` or `requirements*.in` file is missing from the working tree, `dependencies` or `dependencies_direct` respectively is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently exits 2 with no output); one case parametrized over the two kinds of file, small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository whose tracked root `go.mod` is missing from the working tree, each figure read from it, `dependencies`, `dependencies_direct` and `functions_tested`, is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 1 | 0 | structural-owed 1 |
| in a Go repository whose tracked root `go.mod` is missing from the working tree and whose `CLAUDE.md` declares no fast command, `unit_tests`, `unit_seconds` and `functions_tested` are left out of the object and each named with its reason in one stderr line, exit 0 (it currently exits 2 with a `TypeError`: `go_fast_run_figures` is handed no command); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 1 | 0 | structural-owed 1 |
| in a Python repository a tracked `requirements*.txt` or `requirements*.in` file that cannot be decoded as UTF-8, such as one in UTF-16, leaves `dependencies` or `dependencies_direct` respectively out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently exits 2 with a `UnicodeDecodeError`); one parametrized case over the two kinds of file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build_bytes` in a Python repository counts a tracked symbolic link under the shipped folder as the link's own size, never as its target's; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository where a tracked path under the shipped folder is missing from the working tree, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it is currently printed too low, with nothing on stderr); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository where the parent folder of a tracked path under the shipped folder has been replaced by a file in the working tree, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it currently raises `NotADirectoryError`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a repository where the parent folder of a tracked source file has been replaced by a file in the working tree, each figure read from that source file is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0 (`line_count` currently raises `NotADirectoryError`, exit 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository where the parent folder of a tracked `requirements*.txt` or `requirements*.in` file has been replaced by a file in the working tree, `dependencies` or `dependencies_direct` respectively is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0; one parametrized case over the two kinds of file; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| whatever keeps a figure from being read, any `OSError` or any `ValueError` (a `UnicodeDecodeError` is one) raised while that figure is computed, in a Python and in a Go repository alike, leaves only the figures computed from that input out of the object, each named with its reason in one stderr line, every other figure still printed, exit 0: each group of figures is computed under one shared guard for these two kinds of error in place of a separate handler per file kind, and any other kind of error still ends the command; one parametrized case that makes the reading of each kind of input fail with each kind of error; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `dependencies_direct` in a Python repository counts each requirement given only as a URL, such as `git+https://example.test/a.git`, in its `requirements*.in` files as a dependency of its own, two different URLs counting two (both currently count as one package named `git`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Go repository with a tracked `_test.go` file that cannot be decoded as UTF-8, such as one in UTF-16, `total_tests` and `unit_tests` are left out of the object and each named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a repository where a tracked source file has been replaced by a directory in the working tree, each figure read from that file is left out of the object and named with its reason in one stderr line, every figure that can still be had printed, exit 0 (it currently exits 2 with an `IsADirectoryError`); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| in a Python repository whose `veri: shipped folder:` line names a folder that holds no tracked file, such as one that does not exist, `build_bytes` is left out of the object and named with its reason in one stderr line, every other figure still printed, exit 0 (it is currently printed as 0, with nothing on stderr); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions_tested` in a Python repository does not count a one-line function that is its module's first statement, whatever line it stands on, when the fast run only imports the module, and counts it when the run calls it: a module holding `# a`, `# b`, `def never(): return 1` gives 0, not today's 1: coverage records the module's own entry as an arc ending on that line and `entered` in `skills/tdd/scripts/veri/python_coverage.py` allows for it on line 1 only; medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| what the caller's `PYTEST_ADDOPTS` already holds still reaches the fast run and the pytest collection, beside the option that keeps pytest from writing its cache, as the caller's `GOFLAGS` does in a Go repository; small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `total_tests` in a Python repository counts only the cases pytest's collection lists: a line of its warnings summary that holds `::`, such as the one of a test module whose import warns with `std::string is old`, is not counted (it is today: 3 for a module with one test); medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `functions_tested` in a Python repository counts a called one-line function whose decorator stands on line 1 of its file, such as `@staticmethod` above `def called(): return 1` (it is not counted today); medium, `process`, in `skills/tdd/scripts/tests/py/test_codebase_health_process.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `unit_tests` in a Go repository counts the tests of a `_test.go` file that has no build constraint but holds a line starting `//go:build ` after its `package` clause, inside a raw string (they are not counted today); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| `unit_tests` in a Go repository does not count the tests of a `_test.go` file whose `//go:build ` line follows a `/* … */` comment that holds a line starting `package ` (they are counted today, because `count_file` ends the header at that line); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 2⟧ | 1 | 0 | 1 | nothing-left 1 |
| `build_bytes` in a Python repository is the same when the `veri: shipped folder:` line names the folder as `./skills` as when it names it `skills` (it is left out today); small, in `skills/tdd/scripts/tests/py/unit/test_codebase_health.py` ⟦added⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| fix the CI failure: `skills/tdd/scripts/tests/py/test_codebase_health_process.py` — 17 cases fail on CI, such as `test_total_tests_is_the_number_of_cases_pytest_collects_at_the_root_each_parametrized_case_counted` with `assert (0, None) == (0, 5)` and `total_tests left out: pytest collection exited 1`: the measured repository's `python3` is the first one on `PATH`, and on CI that one has no pytest, coverage or xdist, since `make install-dev` puts them in the `VERI_VENV` environment that CI does not put on `PATH`; every case of the file passes whatever `python3` comes first on the caller's `PATH`, the cases that need these tools giving the measured repository a `python3` that has them; reproduced here by running the file through `make test TESTS=…` with the `VERI_VENV` `bin` folder taken off `PATH`; no production code and no assertion changes ⟦ci-repair⟧ ⟦criterion 4⟧ | 1 | 0 | 1 | nothing-left 1 |
| issue | 79 | ? | ? | nothing-left 71, nothing-structural 2, structural-owed 6 |

#### Test-command seconds, by tier

| tier | run 1 s | run 2 s | run 3 s | run 4 s | run 5 s | run 6 s | run 7 s | run 8 s | run 9 s | run 10 s | run 11 s | run 12 s | run 13 s | run 14 s | run 15 s | run 16 s | run 17 s | run 18 s | run 19 s | run 20 s | run 21 s | run 22 s | run 23 s | run 24 s | run 25 s | run 26 s | run 27 s | run 28 s | run 29 s | run 30 s | run 31 s | run 32 s | run 33 s | run 34 s | run 35 s | run 36 s | run 37 s | run 38 s | run 39 s | run 40 s | run 41 s | run 42 s | run 43 s | run 44 s | run 45 s | run 46 s | run 47 s | run 48 s | run 49 s | run 50 s | run 51 s | run 52 s | run 53 s | run 54 s | run 55 s | run 56 s | run 57 s | run 58 s | run 59 s | run 60 s | run 61 s | run 62 s | run 63 s | run 64 s | run 65 s | run 66 s | run 67 s | run 68 s | run 69 s | run 70 s | run 71 s | run 72 s | run 73 s | run 74 s | run 75 s | run 76 s | run 77 s | run 78 s | run 79 s | run 80 s | run 81 s | run 82 s | run 83 s | run 84 s | run 85 s | run 86 s | run 87 s | run 88 s | run 89 s | run 90 s | run 91 s | run 92 s | run 93 s | run 94 s | run 95 s | run 96 s | run 97 s | run 98 s | run 99 s | run 100 s | run 101 s | run 102 s | run 103 s | run 104 s | run 105 s | run 106 s | run 107 s | run 108 s | run 109 s | run 110 s | run 111 s | run 112 s | run 113 s | run 114 s | run 115 s | run 116 s | run 117 s | run 118 s | run 119 s | run 120 s | run 121 s | run 122 s | run 123 s | run 124 s | run 125 s | run 126 s | run 127 s | run 128 s | run 129 s | run 130 s | run 131 s | run 132 s | run 133 s | run 134 s | run 135 s | run 136 s | run 137 s | run 138 s | run 139 s | run 140 s | run 141 s | run 142 s | run 143 s | run 144 s | run 145 s | run 146 s | run 147 s | run 148 s | run 149 s | run 150 s | run 151 s | run 152 s | run 153 s | run 154 s | run 155 s | run 156 s | run 157 s | run 158 s | run 159 s | run 160 s | run 161 s | run 162 s | run 163 s | run 164 s | run 165 s | run 166 s | run 167 s | run 168 s | run 169 s | run 170 s | run 171 s | run 172 s | run 173 s | run 174 s | run 175 s | run 176 s | run 177 s | run 178 s | run 179 s | run 180 s | run 181 s | run 182 s | run 183 s | run 184 s | run 185 s | run 186 s | run 187 s | run 188 s | run 189 s | run 190 s | run 191 s | run 192 s | run 193 s | run 194 s | run 195 s | run 196 s | run 197 s | run 198 s | run 199 s | run 200 s | run 201 s | run 202 s | run 203 s | run 204 s | run 205 s | run 206 s | run 207 s | run 208 s | run 209 s | run 210 s | run 211 s | run 212 s | run 213 s | run 214 s | run 215 s | run 216 s | run 217 s | run 218 s | run 219 s | run 220 s | run 221 s | run 222 s | run 223 s | run 224 s | run 225 s | run 226 s | run 227 s | run 228 s | run 229 s | run 230 s | run 231 s | run 232 s | run 233 s | run 234 s | run 235 s | run 236 s | run 237 s | run 238 s | run 239 s | run 240 s | run 241 s | run 242 s | run 243 s | run 244 s | run 245 s | run 246 s | run 247 s | run 248 s | run 249 s | run 250 s | run 251 s | run 252 s | run 253 s | run 254 s | run 255 s | run 256 s | run 257 s | run 258 s | run 259 s | run 260 s | run 261 s | run 262 s | run 263 s | run 264 s | run 265 s | run 266 s | run 267 s | run 268 s | run 269 s | run 270 s | run 271 s | run 272 s | run 273 s | run 274 s | run 275 s | run 276 s | run 277 s | run 278 s | run 279 s | run 280 s | run 281 s | run 282 s | run 283 s | run 284 s | run 285 s | run 286 s | run 287 s | run 288 s | run 289 s | run 290 s | run 291 s | run 292 s | run 293 s | run 294 s | run 295 s | run 296 s | run 297 s | run 298 s | run 299 s | run 300 s | run 301 s | run 302 s | run 303 s | run 304 s | run 305 s | run 306 s | run 307 s | run 308 s | run 309 s | run 310 s | run 311 s | run 312 s | run 313 s | run 314 s | run 315 s | run 316 s | run 317 s | run 318 s | run 319 s | run 320 s | run 321 s | run 322 s | run 323 s | run 324 s | run 325 s | run 326 s | run 327 s | run 328 s | run 329 s | run 330 s | run 331 s | run 332 s | run 333 s | run 334 s | run 335 s | run 336 s | run 337 s | run 338 s | run 339 s | run 340 s | run 341 s | run 342 s | run 343 s | run 344 s | run 345 s | run 346 s | run 347 s | run 348 s | run 349 s | run 350 s | run 351 s | run 352 s | run 353 s | run 354 s | run 355 s | run 356 s | run 357 s | run 358 s | run 359 s | run 360 s | run 361 s | run 362 s | run 363 s | run 364 s | run 365 s | run 366 s | run 367 s | run 368 s | run 369 s | run 370 s | run 371 s | run 372 s | run 373 s | run 374 s | run 375 s | run 376 s | run 377 s | run 378 s | run 379 s | run 380 s | run 381 s | run 382 s | run 383 s | run 384 s | run 385 s | run 386 s | run 387 s | run 388 s | run 389 s | run 390 s | run 391 s | run 392 s | run 393 s | run 394 s | run 395 s | run 396 s | run 397 s | run 398 s | run 399 s | run 400 s | run 401 s | run 402 s | run 403 s | run 404 s | run 405 s | run 406 s | run 407 s | run 408 s | run 409 s | run 410 s | run 411 s | run 412 s | run 413 s | run 414 s | run 415 s | run 416 s | run 417 s | run 418 s | run 419 s | run 420 s | run 421 s | run 422 s | run 423 s | run 424 s | run 425 s | run 426 s | run 427 s | run 428 s | run 429 s | run 430 s | run 431 s | run 432 s | run 433 s | run 434 s | run 435 s | run 436 s | run 437 s | run 438 s | run 439 s | run 440 s | run 441 s | run 442 s | run 443 s | run 444 s | run 445 s | run 446 s | run 447 s | run 448 s | run 449 s | run 450 s | run 451 s | run 452 s | run 453 s | run 454 s | run 455 s | run 456 s | run 457 s | run 458 s | run 459 s | run 460 s | run 461 s | run 462 s | run 463 s | run 464 s | run 465 s | run 466 s | run 467 s | run 468 s | run 469 s | run 470 s | run 471 s | run 472 s | run 473 s | run 474 s | run 475 s | run 476 s | run 477 s | run 478 s | run 479 s | run 480 s | run 481 s | run 482 s | run 483 s | run 484 s | run 485 s | run 486 s | run 487 s | run 488 s | run 489 s | run 490 s | run 491 s | run 492 s | run 493 s | run 494 s | run 495 s | run 496 s | run 497 s | run 498 s | run 499 s | run 500 s | run 501 s | run 502 s | run 503 s | run 504 s | run 505 s | run 506 s | run 507 s | run 508 s | run 509 s | run 510 s | run 511 s | run 512 s | run 513 s | run 514 s | run 515 s | run 516 s | run 517 s | run 518 s | run 519 s | run 520 s | run 521 s | run 522 s | run 523 s | run 524 s | run 525 s | run 526 s | run 527 s | run 528 s | run 529 s | run 530 s | run 531 s | run 532 s | run 533 s | run 534 s | run 535 s | run 536 s | run 537 s | run 538 s | run 539 s | run 540 s | run 541 s | run 542 s | run 543 s | run 544 s | run 545 s | run 546 s | run 547 s | run 548 s | run 549 s | run 550 s | run 551 s | run 552 s | run 553 s | run 554 s | run 555 s | run 556 s | run 557 s | run 558 s | run 559 s | run 560 s | run 561 s | run 562 s | run 563 s | run 564 s | run 565 s | run 566 s | run 567 s | run 568 s | run 569 s | run 570 s | run 571 s | run 572 s | run 573 s | run 574 s | run 575 s | run 576 s | run 577 s | run 578 s | run 579 s | run 580 s | run 581 s | run 582 s | run 583 s | run 584 s | run 585 s | run 586 s | run 587 s | run 588 s | run 589 s | run 590 s | run 591 s | run 592 s | run 593 s | run 594 s | run 595 s | run 596 s | run 597 s | run 598 s | run 599 s | run 600 s | run 601 s | run 602 s | run 603 s | run 604 s | run 605 s | run 606 s | run 607 s | run 608 s | run 609 s | run 610 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fast | 55 | 44 | 46 | 88 | 45 | 43 | 44 | 75 | 0 | 48 | 77 | 0 | 47 | 82 | 0 | 46 | 74 | 0 | 43 | 45 | 82 | 0 | 49 | 86 | 0 | 45 | 92 | 0 | 45 | 70 | 0 | 45 | 78 | 0 | 45 | 72 | 0 | 43 | 74 | 0 | 51 | 53 | 49 | 94 | 0 | 45 | 78 | 0 | 49 | 77 | 0 | 46 | 73 | 0 | 44 | 43 | 62 | 47 | 46 | 48 | 54 | 46 | 47 | 49 | 92 | 0 | 53 | 50 | 48 | 92 | 0 | 47 | 75 | 0 | 45 | 77 | 0 | 46 | 74 | 0 | 46 | 45 | 74 | 0 | 45 | 46 | 45 | 73 | 0 | 47 | 94 | 0 | 56 | 80 | 0 | 54 | 98 | 0 | 47 | 74 | 0 | 55 | 50 | 49 | 91 | 0 | 48 | 85 | 0 | 47 | 82 | 0 | 51 | 86 | 0 | 46 | 47 | 53 | 49 | 49 | 85 | 0 | 48 | 77 | 0 | 46 | 79 | 0 | 58 | 88 | 0 | 52 | 54 | 54 | 97 | 0 | 55 | 91 | 0 | 46 | 46 | 47 | 47 | 84 | 0 | 47 | 72 | 0 | 48 | 78 | 0 | 49 | 46 | 75 | 0 | 46 | 47 | 89 | 0 | 64 | 50 | 47 | 98 | 0 | 48 | 83 | 0 | 50 | 87 | 0 | 74 | 106 | 0 | 55 | 87 | 0 | 64 | 50 | 53 | 98 | 0 | 67 | 62 | 53 | 57 | 48 | 76 | 51 | 56 | 54 | 55 | 49 | 49 | 49 | 47 | 48 | 65 | 53 | 48 | 48 | 48 | 84 | 0 | 52 | 103 | 0 | 49 | 93 | 0 | 65 | 64 | 50 | 51 | 58 | 49 | 49 | 49 | 53 | 94 | 0 | 51 | 49 | 44 | 91 | 0 | 48 | 91 | 0 | 54 | 81 | 0 | 58 | 97 | 0 | 54 | 86 | 0 | 56 | 92 | 0 | 53 | 85 | 0 | 54 | 90 | 0 | 55 | 94 | 0 | 50 | 47 | 46 | 54 | 102 | 0 | 54 | 51 | 84 | 0 | 54 | 62 | 55 | 92 | 0 | 50 | 89 | 0 | 51 | 83 | 0 | 50 | 86 | 0 | 47 | 80 | 0 | 52 | 52 | 88 | 0 | 53 | 93 | 0 | 52 | 48 | 50 | 84 | 0 | 48 | 77 | 0 | 48 | 51 | 56 | 90 | 0 | 48 | 93 | 0 | 49 | 81 | 0 | 58 | 58 | 99 | 0 | 48 | 48 | 80 | 0 | 55 | 89 | 0 | 49 | 81 | 0 | 51 | 84 | 0 | 51 | 54 | 56 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| changed | 7 | 6 | 10 | 10 | 10 | 10 | 9 | 10 | 10 | 9 | 9 | 9 | 0 | 9 | 10 | 32 | 55 | 30 | 9 | 6 | 31 | 55 | 0 | 10 | 10 | 30 | 55 | 28 | 10 | 10 | 30 | 10 | 9 | 29 | 56 | 31 | 12 | 11 | 11 | 12 | 0 | 10 | 10 | 11 | 10 | 0 | 10 | 10 | 10 | 11 | 0 | 11 | 10 | 11 | 11 | 0 | 10 | 10 | 9 | 10 | 10 | 10 | 9 | 9 | 11 | 0 | 11 | 11 | 13 | 11 | 11 | 11 | 11 | 12 | 0 | 10 | 10 | 10 | 12 | 0 | 10 | 12 | 10 | 12 | 0 | 10 | 11 | 10 | 11 | 0 | 10 | 9 | 10 | 9 | 10 | 32 | 10 | 10 | 10 | 11 | 37 | 10 | 10 | 11 | 10 | 10 | 11 | 12 | 10 | 10 | 10 | 13 | 11 | 10 | 9 | 11 | 13 | 0 | 11 | 10 | 10 | 12 | 10 | 10 | 10 | 10 | 12 | 0 | 10 | 9 | 9 | 12 | 0 | 11 | 10 | 10 | 10 | 10 | 11 | 0 | 9 | 10 | 11 | 11 | 10 | 9 | 10 | 12 | 0 | 15 | 11 | 12 | 13 | 0 | 12 | 13 | 12 | 13 | 0 | 11 | 13 | 12 | 13 | 13 | 0 | 10 | 12 | 0 | 10 | 11 | 11 | 11 | 12 | 10 | 10 | 13 | 0 | 10 | 3 | 10 | 10 | 12 | 15 | 0 | 10 | 9 | 11 | 19 | 11 | 10 | 21 | 0 | 10 | 10 | 11 | 11 | 12 | 11 | 5 | 14 | 10 | 10 | 10 | 20 | 0 | 10 | 11 | 11 | 11 | 11 | 18 | 0 | 9 | 10 | 10 | 21 | 0 | 10 | 11 | 14 | 20 | 0 | 9 | 11 | 14 | 10 | 13 | 15 | 20 | 0 | 11 | 19 | 0 | 9 | 11 | 8 | 11 | 11 | 10 | 10 | 20 | 0 | 11 | 10 | 11 | 17 | 0 | 10 | 10 | 11 | 18 | 0 | 10 | 9 | 12 | 11 | 19 | 0 | 21 | 22 | 10 | 11 | 10 | 11 | 21 | 0 | 2 | 49 | 10 | 10 | 11 | 19 | 0 | 13 | 12 | 11 | 12 | 19 | 0 | 11 | 12 | 13 | 239 | 0 | 16 | 16 | 15 | 19 | 27 | 0 | 18 | 17 | 14 | 25 | 0 | 11 | 11 | 10 | 11 | 11 | 50 | 12 | 10 | 11 | 10 | 10 | 0 | 28 | 54 | 10 | 53 | 11 | 12 | 13 | 14 | 11 | 11 | 11 | 16 | 15 | 13 | 11 | 12 | 12 | 11 | 12 | 12 | 10 | 52 | 12 | 12 | 13 | 12 | 10 | 52 | 11 | 11 | 11 | 10 | 10 | 9 | 10 | 10 | 11 | 12 | 51 | 10 | 48 | 3 | 3 | 10 | 10 | 0 | 12 | 10 | 15 | 26 | 0 | 11 | 14 | 15 | 29 | 0 | 31 | 58 | 11 | 47 | 10 | 52 | 11 | 49 | 12 | 12 | 14 | 28 | 0 | 12 | 12 | 14 | 14 | 10 | 10 | 13 | 22 | 0 | 9 | 10 | 11 | 10 | 10 | 10 | 11 | 12 | 13 | 24 | 0 | 11 | 11 | 14 | 24 | 12 | 10 | 10 | 14 | 29 | 13 | 13 | 12 | 17 | 24 | 0 | 11 | 12 | 13 | 31 | 0 | 12 | 12 | 13 | 25 | 0 | 11 | 12 | 18 | 24 | 0 | 12 | 11 | 18 | 27 | 0 | 17 | 14 | 10 | 16 | 10 | 11 | 11 | 11 | 15 | 26 | 0 | 11 | 15 | 10 | 10 | 16 | 25 | 0 | 10 | 13 | 17 | 16 | 10 | 10 | 16 | 23 | 0 | 11 | 11 | 15 | 24 | 0 | 11 | 10 | 10 | 15 | 24 | 0 | 12 | 10 | 15 | 22 | 0 | 10 | 10 | 14 | 22 | 0 | 10 | 10 | 12 | 11 | 15 | 16 | 23 | 0 | 10 | 11 | 15 | 16 | 28 | 0 | 4 | 11 | 11 | 14 | 13 | 10 | 9 | 10 | 14 | 25 | 0 | 11 | 11 | 10 | 13 | 23 | 0 | 10 | 51 | 12 | 11 | 39 | 65 | 33 | 12 | 11 | 13 | 10 | 13 | 12 | 11 | 10 | 10 | 11 | 11 | 14 | 25 | 0 | 9 | 10 | 10 | 11 | 15 | 25 | 15 | 19 | 11 | 11 | 13 | 12 | 18 | 18 | 29 | 0 | 12 | 12 | 17 | 16 | 24 | 0 | 13 | 10 | 11 | 19 | 30 | 0 | 10 | 9 | 16 | 26 | 0 | 10 | 11 | 17 | 25 | 0 | 11 | 11 | 10 | 10 | 10 | 10 | 10 | 9 | 10 | 10 | 10 | 13 | 9 | 10 | 10 | 10 | 10 | 10 | 9 | 13 | 10 | 11 | 11 | 11 | 11 | 7 | 10 | 10 | 10 | 10 | 9 | 12 | 10 | 13 | 10 | 9 | 0 | 12 | 12 | 0 | 12 |
| target | 2 | 2 | 2 | 3 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 3 | 3 | 2 | 3 | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 2 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 4 | 3 | 3 | 3 | 4 | 4 | 3 | 4 | 0 | 3 | 4 | 3 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 4 | 4 | 3 | 4 | 3 | 3 | 3 | 4 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 4 | 2 | 3 | 3 | 4 | 2 | 3 | 2 | 2 | 3 | 3 | 3 | 0 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 2 | 3 | 0 | 3 | 2 | 3 | 3 | 2 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 0 | 2 | 3 | 3 | 2 | 3 | 2 | 3 | 3 | 3 | 2 | 2 | 3 | 2 | 2 | 3 | 3 | 2 | 3 | 3 | 0 | 3 | 3 | 3 | 2 | 2 | 2 | 3 | 3 | 2 | 2 | 2 | 3 | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 4 | 3 | 3 | 2 | 3 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |
| all | 68 | 368 |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

#### Stages

| stage | runs | ok | failed | no answer | nothing | unended | wall s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| preflight | 25 | 25 | 0 | 0 | 0 | 0 | 3883 |
| baseline | 26 | 26 | 0 | 0 | 0 | 0 | 2868 |
| plan | 1 | 1 | 0 | 0 | 0 | 0 | 197 |
| push | 237 | 237 | 0 | 0 | 0 | 0 | 507 |
| rebase | 61 | 18 | 1 | 16 | 26 | 0 | 639 |
| draft-pr | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| refactor-loop | 78 | 73 | 0 | 0 | 0 | 5 | 13237 |
| structural | 8 | 8 | 0 | 0 | 0 | 0 | 2486 |
| branch-checks | 13 | 12 | 1 | 0 | 0 | 0 | 1641 |
| ready | 1 | 1 | 0 | 0 | 0 | 0 | 2 |
| ci-wait | 4 | 0 | 1 | 1 | 2 | 0 | 1701 |

#### Total

| run | turns | input | output | cache read | cache creation | $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| total | 5965 | 9536 | 2652545 | 177017953 | 23818890 | 142.82 (estimate) |

Not counted: the CI wait after readying and `pr-finish.sh`, which run after this report is committed.

#### Green rejects

| step | attempt | route | check | reason |
| --- | ---: | --- | ---: | --- |
| `coverage` at version 7.18.1 is a direct pin of `requirements-dev.in`, locked in `requirements-dev.txt` with a sha256 hash for each platform the lock's header lists for a package with platform wheels, by the steps that header gives; the case is small, in `skills/tdd/scripts/tests/py/unit/test_requirements_lock.py`; the shared development environment already holds that version, so no leaf installs anything ⟦criterion 2⟧ | 1 | revise | 2 | The target test passes, but `make unit` (14585 passed, 1 failed) and `make test TESTS=` on the covering files (11 passed, 1 failed) are red on `test_requirements_dev_txt_locks_every_package_..._issue_3967` with `PackageNotFoundError` for `coverage`, which is not installed in the venv (`make install-dev` was not run or did not install it). |
| `unit_tests` in a Python repository is the number of passed, skipped, xfailed and xpassed cases of a run of its fast command, the one `detect_test_command` resolves for the tier `fast`; medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | revise |  | The target test, `make unit` and the covering test files are green, but `discarded-exit.sh` flags `skills/tdd/scripts/veri/codebase_health.py:75`: the fast command's exit code is never read, so a failed run would still report `unit_tests`, and the spec requires it to be left out rather than allowing the failure to be ignored. |
| `functions_tested` in a Python repository is the number of the functions `functions` counts of which some statement of the body ran during that same fast run, so a function whose module was only imported is not counted; coverage is turned on through the environment the fast command is started with, never by changing the command, and nothing put on the repository's import path may shadow one of its modules (`veri/` itself never goes there); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | revise |  | The target test, `make unit` and the affected test files pass, but `skills/tdd/scripts/veri/codebase_health.py:95` (the `subprocess.run` that reads the coverage arcs in `measured_arcs`) discards its exit code, and the spec does not say that failure is ignored; check the return code and leave `functions_tested` out, naming it on stderr, when it fails. |
| `functions_tested` in a Python repository is the number of the functions `functions` counts of which some statement of the body ran during that same fast run, so a function whose module was only imported is not counted; coverage is turned on through the environment the fast command is started with, never by changing the command, and nothing put on the repository's import path may shadow one of its modules (`veri/` itself never goes there); medium, `process`, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | revise | 3 | The target test, `make unit` and the affected test files are green, but `entered()` in `skills/tdd/scripts/veri/codebase_health.py` still counts a never-called function: an imported module containing only `def never(): return 1` gives `functions_tested` 1 instead of 0, because the module's own exit arc `(1, -1)` satisfies the new line-1 branch. |
| `functions_tested` in a Go repository is the number of the functions `functions` counts that the fast run entered, one entered only by another package's test among them; coverage is turned on through `GOFLAGS`; medium, `process`, a real `go` on a module with no dependency, in `test_codebase_health_process.py` ⟦criterion 2⟧ | 1 | revise |  | `skills/tdd/scripts/veri/codebase_health.py:211` discards the exit code of `go tool cover` (flagged by `discarded-exit.sh`), so a failed report would print a false `functions_tested` instead of leaving it out; the target test, `make unit` and the affected test files are green. |

Green rejects by route: revise 5
Green rejects by check: 2 1, 3 1, unnamed 3

#### Launch cost, by role

| role | model | leaves | first-turn cache creation | first-turn cache read | first-turn input |
| --- | --- | ---: | ---: | ---: | ---: |
| developer | claude-sonnet-5-6 | 392 | 3645439 | 2548470 | 784 |
| verifier | claude-sonnet-5-6 | 315 | 3445204 | 1999194 | 630 |
| developer | claude-opus-5-6 | 16 | 236218 | 12290 | 32 |
| adjudicator | claude-opus-5-6 | 2 | 20880 | 0 | 4 |
