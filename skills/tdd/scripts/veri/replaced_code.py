"""replaced-code.sh's section of a run's pull request body, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import re
import sys

import case_history
import entry
import ledger
import replacement_proof
import run_dir

USAGE = "usage: replaced-code.sh <n>"
REGION_RE = re.compile(r"`[^`]+` in `[^`]+`|[^\s`]+:\d+-\d+")
SYMBOL_RE = re.compile(r"`([^`(]+)(?:\(\))?` in `([^`]+)`")


def old_code(region, text, n):
    """The lines of <region> at the commit that ended <text>'s Surround phase; none when they cannot be read."""
    if not REGION_RE.fullmatch(region):
        return []
    path, step = run_dir.ledger(".", n), ledger.unphased(text)
    ended = next((rev for rev in reversed(case_history.revisions(path))
                  for item in ledger.ledger_items(case_history.text_at(rev, path))
                  if ledger.unphased(item.group(2)) == step and ledger.mark("surround", "done") in item.group(2)), None)
    if ended is None:
        return []
    symbol = SYMBOL_RE.fullmatch(region)
    name, file = symbol.groups() if symbol else (None, region.rpartition(":")[0])
    lines = case_history.text_at(ended, file).splitlines()
    if not symbol:
        first, last = map(int, region.rpartition(":")[2].split("-"))
        return lines[first - 1:last]
    try:
        body = ast.parse("\n".join(lines)).body
    except SyntaxError:
        return []
    node = next((node for node in body if getattr(node, "name", None) == name), None)
    return lines[node.lineno - 1:node.end_lineno] if node else []


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    n, unknown = argv[0], "unknown"
    texts = [step.text for step in ledger.ledger_steps(ledger.read_ledger(run_dir.ledger(".", n)))]
    surrounds = [at for at, text in enumerate(texts) if ledger.listed_phases(text) == ledger.SEAM_PHASES]
    if not surrounds:
        return 3
    print("## Replaced code")
    for start, end in zip(surrounds, surrounds[1:] + [len(texts)], strict=True):
        text = texts[start]
        group = [step for step in texts[start:end] if ledger.has_kind(step, ledger.REPLACEMENT_MARK)]
        name, component = ledger.body(text), replacement_proof.files_added(group, n)
        region = REGION_RE.findall(text) or [name.removesuffix(ledger.trailing_markers(name))]
        print("\n- Old code: %s\n- New component: %s" % (", ".join(region), ", ".join(component) or unknown))
        if group:
            before = len(old_code(region[0], text, n)) or unknown
            built = [case_history.text_at("HEAD", path) for path in component]
            unread = not built or any("\0" in held for held in built)
            after = unknown if unread else sum(len(held.splitlines()) for held in built)
            print("\n| | before | after |\n|---|---|---|\n| lines | %s | %s |" % (before, after))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
