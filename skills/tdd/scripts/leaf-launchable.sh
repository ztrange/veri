#!/bin/sh
# leaf-launchable.sh — preflight's check that a leaf can actually be LAUNCHED: a shim over veri/leaf_launchable.py.
#
# It holds preflight step 2's `claude auth status` check (PREFLIGHT.md), and its launch probe is
# there for the same reason: every leaf is a `claude -p` subprocess, so a fault
# that makes the binary refuse to start kills each of them at launch — `supervise.sh` exit 1
# before any work — which is neither a verdict nor a hang and therefore has no bail
# classification. A conductor cannot tell it from a leaf that failed on its own merits, so it
# has to be caught before a cycle starts. What a run pays for missing it is not one leaf but
# the whole prologue: the baseline suite, a worktree, the spec, and a `### ▶️ Resuming`
# comment posted to the issue thread for a run that cannot take a single step.
#
# The question is asked of the CAPABILITY, not of one variable's name: the script launches the
# binary and reads what happened. `CLAUDECODE` set by an interactive session was the known
# cause on 2026-09-14 and as of 2026-09-15 the binary no longer refuses on it — so a check
# spelled as "is CLAUDECODE set" would today refuse a working configuration, and would still
# miss the next guard of the same kind. Launching is the only question that survives both.
#
# Once the probe launches, it asks the same binary `claude auth status` and refuses unless the
# JSON it prints reports "loggedIn": true: a leaf that launches signed out dies at its first turn
# just as surely as one that cannot launch. It runs with the CLAUDE_CODE_OAUTH_TOKEN a leaf would
# be given when none is set (VERI_OAUTH_TOKEN's value, else the token that travels in the owner-only file
# VERI_OAUTH_TOKEN_FILE names: run-conductor.sh writes and deletes it, this check and run-leaf.sh read it, as does
# veri's redaction, and a leaf gets neither name). A cloud session with no token from either, and no
# CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY, is told to store a `claude setup-token` token as VERI_OAUTH_TOKEN.
#
# Usage:   leaf-launchable.sh
# Exit 2, with a diagnostic on stderr, when the probe launch failed or the sign-in check did not
# report "loggedIn": true — "no answer could be
# obtained", the plumbing speaking, not a clean negative a caller could act on. Nothing is
# printed on stdout, so a conductor reading this in a command substitution captures nothing.
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/leaf_launchable.py" "$@"
