"""cover-outcome.sh's answer, read off a cover leaf's report on stdin."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry
from report import report_read

USAGE = "usage: cover-outcome.sh (the cover leaf's report on stdin)"


def main(argv):
    refused = entry.no_arguments(argv, USAGE)
    if refused is not None:
        return refused
    report = sys.stdin.buffer.read().decode("utf-8", "surrogateescape")
    fields = report_read(report, ("COVERED", "CAUGHT_BY", "PROOF"))
    covered = fields.get("COVERED", "")
    if covered == "yes":
        entry.write(sys.stdout, fields.get("CAUGHT_BY", ""), before=False, after=False)
        return 0
    if covered == "no":
        return 1
    if covered in ("unreachable", "type-only"):
        proof = fields.get("PROOF", "")
        if proof in ("", "NONE"):
            entry.write(
                sys.stderr, "cover-outcome: COVERED: %s without a PROOF: line" % covered, before=False, after=False)
            return 2
        entry.write(sys.stdout, "%s: %s" % (covered, proof), before=False, after=False)
        return 3
    entry.write(sys.stderr, "cover-outcome: no COVERED: line found", before=False, after=False)
    return 2


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
