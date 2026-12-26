#!/bin/sh
# run-conductor.sh — build and run one CONDUCTOR as a `claude -p` subprocess: a shim over veri/run_conductor.py.
#
# The conductor-level counterpart of run-leaf.sh. A conductor typed as `/tdd <n>` into an
# interactive session IS an interactive chat session, and pays for a harness surface it
# never touches: the skills roster, the full tool schemas, the interactive system prompt —
# ~25,000 tokens on every request, re-sent and re-billed each turn. Everything
# a conductor does is Bash, Read, Write, Edit and `gh`; it invokes no skill, because it is
# the skill. Running it in print mode buys that surface back.
#
# usage: run-conductor.sh <issue>
# Exit:    2 a refusal (bash or Python below its floor, no argument, a failed fetch, an
#          unresolvable pin); otherwise the conductor's own status, whatever it is.
#
# The conductor runs on `--model opus` unless VERI_MODEL_CONDUCTOR is set and non-empty, then on that value.
#
# A launch from outside takes the newest skill over a commit recorded in .tdd/issue-<issue>-skill-commit or carried
# on origin's refs/veri/runs/<issue>. VERI_NEW_SKILL=0 keeps that commit for this one launch, and alone meets the
# refusal (exit 2) of a recorded commit the clone does not hold; restart-conductor.sh's relaunch sets it. While git
# cannot reach origin, a recorded commit the clone holds is kept, with one stderr line saying so.
# A carried commit counts only when it is an ancestor of the skill clone's origin default; with that pin accepted the
# launch also restores the carried timeout pin into the run's worktree when the run has none and the value is one
# leaf_timeout accepts.
#
# The prompt is the `/tdd` procedure itself — SKILL.md, verbatim, beside this script — with
# the issue number appended, because print mode loads no skills roster: a conductor launched
# this way cannot be handed the procedure by name, so it is handed the procedure.
#
# `--output-format stream-json --verbose`, the same pair run-leaf.sh:44 passes and for the
# same reason: print mode's default format stays SILENT until the process finishes, so a run
# that takes an hour is indistinguishable from one that died in its first minute. The flags
# turn the launch into a continuous event stream the caller can watch.
#
# `--permission-mode bypassPermissions` because print mode has nobody to approve a tool
# call: without it the `gh`, the `make` and the nested `claude` a leaf needs are all denied,
# and the conductor is a process that can read but cannot act.
#
# The child is handed the session's `VERI_*` tunables and none of its handles. A nested
# `claude` otherwise inherits the parent's messaging socket and auth token, which is a
# second session wired into the first one's IPC channel; the rest of the eight name the
# parent's session, host session, pid, entrypoint and child-session flag, all of them
# answers to "which session am I" that belong to a session this one is not. Unsetting them
# here is enough: the child inherits this script's environment, so a name gone from it is a
# name gone from the child's. The `VERI_*` tunables are left alone, because a conductor
# launched in print mode must resolve VERI_MODEL_VERIFIER, REVISE_BUDGET, VERI_STUCK_RETRIES
# and the rest exactly as one started from a chat session does. VERI_NEW_SKILL is the one
# exception: it is not a tunable but this launch's instruction about the pin, spent by the pin
# decision before any conductor exists. Handed on, it would reach every process the
# conductor spawns, a leaf's `make test` among them.
#
# The procedure goes in on STDIN, not as the argument to `-p`. SKILL.md's first line is the
# YAML frontmatter fence `---`, and the CLI parses a leading-dash argument as an option, so
# passing it by argv died on `unknown option '---` before any conductor existed.
# Nothing parses options on stdin, so the fence — and any future first line — arrives intact.
#
# TMPDIR: the conductor, and so every leaf and test command it starts, gets a fresh
# `veri-run-<n>-…` directory made inside the inherited TMPDIR. Its path and this launcher's pid
# are recorded under the run's `.tdd/` (`issue-<n>-tmpdir-skill-commit`); the directory is removed when the
# conductor exits and on SIGTERM/SIGINT/SIGHUP. Each start sweeps the recorded `veri-run-*`
# directories whose pid no longer answers `kill -0`; a live owner, a missing record or a
# directory outside the inherited TMPDIR is left alone, and an unreadable record is named on stderr.
#
# VERI_MIN_FREE_GB (default 20, `0` disables; a whole number >= 0, else exit 2): before launching,
# the filesystems holding the inherited TMPDIR and the repository must each have at least this
# many GB free, else exit 2 naming the path, the free GB and the variable.
#
# The child `claude` is handed SHELL and CLAUDE_CODE_SHELL naming the bash 5+ on PATH, whatever the
# user's login shell: SKILL.md's blocks are bash, and zsh splits words, sources and ends pipelines differently.
#
# CLAUDE_BIN overrides the `claude` binary (used by the tests to inject a stub).
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/run_conductor.py" "$@"
