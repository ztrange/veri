"""replaced-code.sh's section of a run's pull request body, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys

import entry
import ledger
import replacement_proof
import run_dir

USAGE = "usage: replaced-code.sh <n>"
REGION_RE = re.compile(r"`[^`]+` in `[^`]+`|[^\s`]+:\d+-\d+")


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    n = argv[0]
    texts = [step.text for step in ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(".", n)))]
    group = [text for text in texts if ledger.has_kind(text, ledger.REPLACEMENT_MARK)]
    surrounds = [text for text in texts if ledger.listed_phases(text) == ledger.SEAM_PHASES]
    if not surrounds:
        return 3
    print("## Replaced code")
    for text in surrounds:
        name, component = ledger.body(text), replacement_proof.files_added(group, n)
        region = REGION_RE.findall(text) or [name.removesuffix(ledger.trailing_markers(name))]
        print("\n- Old code: %s\n- New component: %s" % (", ".join(region), ", ".join(component) or "unknown"))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
