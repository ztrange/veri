#!/bin/sh
# run-verdict.sh — launch one verification, taking the step title through argv rather than
# through a shell command string: a shim over veri/run_verdict.py.
#
# Usage:  run-verdict.sh [--step '<STEP>'] [--fast-cmd '<CMD>'] [--frozen-edit <sha>] [--step-green <sha>] --branch-base <sha> <phase> <issue-spec-file> <test-path> [<target-test-id>]
#         run-verdict.sh [--step '<STEP>'] --branch-base <sha> pin <issue-spec-file> <test-id>...
#         run-verdict.sh --branch-base <sha> test-change <issue-spec-file> <file>::<case>...
#         run-verdict.sh --fast-cmd '<CMD>' --branch-base <sha> branch <issue-spec-file>
#         --step-green is required for refactor and refused for every other phase (exit 2, from verify.sh) (#4544)
#         --frozen-edit is passed through to verify.sh, diff only (#4730)
#
# With a <phase> and a .tdd/ directory, verify.sh's stderr is appended to .tdd/verify-<phase>.stderr.
#
# The call is verify.sh's own, argument for argument, because this script stands exactly where
# verify.sh used to stand on a conductor's command line: under `supervise.sh verdict-<phase>`,
# in place of the `bash -c "…"` string SKILL.md spelled out. That string inlined the step's own
# title into a single-quoted argument inside a double-quoted one, so a title carrying an
# apostrophe — `that shell's own job spec` — closed the `'…'` early and the launch died with
#
#     bash: -c: unexpected EOF while looking for matching `''
#
# The title never becomes shell text here. It arrives as one element of this script's argv and
# is handed on as one element of verify.sh's, where an apostrophe is a character like any
# other: no second shell parses it on the way.
#
# Arguments are passed through unexamined — which phase, spec and test path are valid is
# verify.sh's judgement, spelled there once, and a copy of it here would be a second guard to
# keep in step. A call missing an argument therefore gets verify.sh's own usage line and its
# exit 2, the code CLAUDE.md reserves for "no answer could be obtained".
if [ -z "${PYTHONCOERCECLOCALE+set}" ]; then
  PYTHONCOERCECLOCALE=0 VERI_SHIM_SET_COERCE=1
  export PYTHONCOERCECLOCALE VERI_SHIM_SET_COERCE
fi
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/run_verdict.py" "$@"
