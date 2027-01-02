#!/bin/sh
# file-length.sh — the source files added or changed since <base> that are over their length limit (--unrecorded: less the existing files a run recorded as left long), or with --idle <days> the default branch's long source files unchanged for that many days: a shim over veri/file_length.py.
#
# usage: file-length.sh --idle <days> | [--unrecorded] <base>
# Exit:  2 bad arguments or no answer
. "$(dirname "$0")/lib/shim-python.sh"
exec "$py" "$(dirname "$0")/veri/file_length.py" "$@"
