# veri — maintaining notes

Notes no leaf needs, kept out of the root `CLAUDE.md`, which every leaf loads; they serve whoever changes how veri
runs, and the operator.

## Invariants

Each is stated in full in the file named; `SCRIPTS.md` is `skills/tdd/SCRIPTS.md`.

- One skill snapshot per run, pinned in `.tdd/issue-<n>-skill-commit`: `SCRIPTS.md` (`run-conductor.sh`).
- A run's branch base is the conductor's record, `.tdd/issue-<n>-branch-base`, never recomputed: `SCRIPTS.md` (`preflight.sh`).
- Every leaf is launched through `supervise.sh`, never `run-leaf.sh` or `claude`: `SCRIPTS.md`.
- The verifier is blind; no input may carry the developer's rationale: `SCRIPTS.md` (`build-verify-prompt.sh`).
- The committed ledger is the source of truth for done steps; the issue only mirrors it: `skills/tdd/SKILL.md`.
- Fifteen budgets on fifteen axes, never merged: `skills/tdd/scripts/veri/README.md`, `docs/adr/0020-a-clean-exit-with-no-verdict-is-relaunched.md`.
- The developer's and the verifier's models are separate knobs: `SCRIPTS.md` (`run-leaf.sh`).
- Selection is four bands, one sort key: `SCRIPTS.md` (`solvable-issues.sh`).
- A candidates issue (`Refactor candidates left by #<n>`) is never taken itself; a run's follow-up, the issue `/vgroom --follow-up` makes of it, is launched next in the same lane: `skills/vgroom/SKILL.md`.
- An issue labelled `legacy` pins its region, replaces it by TDD, drops the pins: `skills/tdd/LEGACY.md`.

## Versions are tags, and nothing else

A version is an annotated tag `vN.M` whose message is the capability, in the issue's words —
no `VERSION` file, no changelog. One merged feature/fix issue is one minor bump, cut by the
`vmerge` skill; docs, test and refactor PRs get no tag.

- **`git tag --sort=-v:refname`, never plain `sort`** — lexically `v0.9` outranks `v0.10`.
- **Backfilling needs `GIT_COMMITTER_DATE`**, or retro-cut tags claim today's date.

## Operator `make` targets

| | |
|---|---|
| `make profile` | Per-case timings at or above `VERI_PROFILE_THRESHOLD`; nothing gates on it. |
| `make ceiling` | Ramps `make test`'s workers to the highest with no timeout (`test-ceiling.sh`); hours, never in CI. |

## `make test` on the development Mac

- Suite stubs are `#!/bin/sh`, and per-leaf helpers are functions sourced from `scripts/lib/`
  (#322, #323): Homebrew bash starts slowly.
- The `test` recipe gives every suite `LC_ALL=C`, `< /dev/null` and a symlink to the real
  `git` first on PATH; remote git is refused by
  `protocol.allow=never`, `gh`/`curl` by the plugin `pytest_leg.py` loads.
- The pytest leg pins `TMPDIR` to `/tmp` before it starts, so a local run's scratch matches CI's
  rather than the Mac's `/var/folders/…` (#2354): the leg's `veri-pytest-*` run dir, `--basetemp`
  and so every case's `tmp_path` live under `/tmp`, whatever `TMPDIR` the caller set. The pycache
  prefix is unaffected (the Makefile computes it from the host `TMPDIR` before
  the leg starts), as are the full-run lock and `~/.veri-pytest-legs`.
- macOS checks each new executable on its first run (~330 ms). Fix:
  `sudo spctl developer-mode enable-terminal`, enable the terminal under Privacy & Security →
  Developer Tools, restart it. A Claude desktop session is not covered; launch conductors
  from the enabled terminal.
- A speed issue states its acceptance criteria as behaviours only; quote `make profile`
  before and after in the PR body. CI's `timeout-minutes` is the only wall-clock gate.

## CI

CI runs `make test` only, on Linux only, with `timeout-minutes` on every job; never on a draft PR,
and a newer push cancels a PR's in-progress run (never on `main`). It restores the bytecode cache the
last push to `main` saved; only such a push saves it.

## Graded prose

A `GRADED` file holds one line per graded unit, its fields split on a single space: the unit
path, the signature, the date, the grading id and the grader-template prefix. `grade-prose.sh`
writes the line when a grade PASSes; it is never written by hand. Since the fields are split on
single spaces, a heading unit's field writes each `%` as `%25` and each space as `%20`, and every
reader decodes it.

The signature is a sha256 over the unit's text, its requirement rows and the grader model (plus
the grader's effort level when `skills/tdd/grader.conf` sets one), so a change to any of them
makes the unit owe a grade, however unrelated the edit looks.

A unit's rows live under `## <unit path>` in whichever tracked `REQUIREMENTS.md` lists it, not
beside its `GRADED` file: usually beside the unit's file, the only place a `⟦skill-edit⟧` step and
`grade-prose.sh --signed` read. A unit under `skills/<x>/` is signed in `skills/<x>/GRADED`; any
other unit in its own directory's `GRADED`.

A unit may be one section of a file, a heading unit named `<file>#<heading>`, with its rows under
`## <file>#<heading>` in the `REQUIREMENTS.md` beside the file. Its text is its own text: its
heading line and the lines after it, up to the next unfenced heading line of any level, so its
subsections are not in it. Once any tracked `REQUIREMENTS.md` lists a heading unit of a file, that
file's whole-file unit is split: it is shown to the grader and signed over its view instead of the
file's text. The view is the file's heading lines in order, then the text above the first heading
and the own text of every section no heading unit claims. So an edit inside a claimed section owes
only that section's unit, and an edit to a heading line still owes the whole-file unit.
