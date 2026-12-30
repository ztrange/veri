"""legacy-functions.sh's reading of the develop-legacy leaf's report, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import entry
import extract_result
import fused
import tunables
from mutation_probe import latest_green_seconds

SCRIPT = "legacy-functions.sh"
USAGE = "usage: legacy-functions.sh <n>"
REPORT = ".tdd/develop-legacy.out"
DEFAULT_PROBE_SECONDS = 1800
LINE = re.compile(r"^(FUNCTION|MUTATION|PROOF):[ \t]*(.*?)[ \t\r]*$", re.MULTILINE)


def fields(value):
    """The three ` | ` fields of a report line's value, else None."""
    found = value.split(" | ")
    return found if len(found) == 3 else None


def read_report(text):
    """(value, MUTATION: values, PROOF: texts) of each FUNCTION: line; None unless there is one, each is `none` or names
    a watched, uncalled or legacy function, each uncalled one is followed by a PROOF: line with text, and each legacy
    one by a readable MUTATION: line."""
    functions = []
    for key, value in LINE.findall(text):
        if key == "FUNCTION":
            functions.append((value, [], []))
        elif functions and key == "MUTATION":
            functions[-1][1].append(fields(value))
        elif functions:
            functions[-1][2].append(value)
    good = all(value == "none" or (row := fields(value))
               and (row[2] == "watched"
                    or row[2] == "uncalled" and any(proofs)
                    or row[2] == "legacy" and mutations and all(mutations))
               for value, mutations, proofs in functions)
    return functions if functions and good else None


def probe_seconds(issue):
    """The default limit, raised to twice the seconds of the baseline's or the journal's latest green all-tier run."""
    try:
        with open(f".tdd/issue-{issue}-preflight") as handle:
            recorded = re.search(r"^full=(\d+)$", handle.read(), re.MULTILINE)
        baseline = int(recorded[1])
    except FileNotFoundError:
        baseline = 0
    return max(DEFAULT_PROBE_SECONDS, 2 * baseline, 2 * latest_green_seconds("all"))


def probe(command, mutations, seconds):
    """The exit codes of <mutations>, each run through mutation-probe.sh with <command>."""
    env = None
    if tunables.read(tunables.MUTATION_PROBE_TIMEOUT_KNOB, None) is None:
        env = {**os.environ, tunables.MUTATION_PROBE_TIMEOUT_KNOB: str(seconds)}
    return [fused.run_script(fused.script("mutation-probe.sh"), *mutation, "--", "sh", "-c", command, env=env)[0]
            for mutation in mutations]


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    with open(REPORT, encoding="utf-8") as handle:
        text = extract_result.extract(handle.read())
    functions = read_report(text)
    if functions is None:
        return entry.refuse(f"{SCRIPT}: cannot read the report {REPORT}")
    changed = fused.changed_paths(SCRIPT, ".")
    if changed:
        return entry.refuse(f"{SCRIPT}: the leaf left the working tree changed: {', '.join(changed)}")
    claimed = [(value.removesuffix(" | legacy"), mutations) for value, mutations, _ in functions
               if value.endswith(" | legacy")]
    command = fused.run_script(fused.script("detect-test-command.sh"), "--tier", "all")[1] if claimed else ""
    if claimed and not command:
        return entry.refuse(f"{SCRIPT}: detect-test-command.sh gives no all-tier command")
    seconds = probe_seconds(argv[0])
    probed = [(function, probe(command, mutations, seconds)) for function, mutations in claimed]
    if any(2 in codes for _, codes in probed):
        return entry.refuse(f"{SCRIPT}: a break got no answer from mutation-probe.sh")
    legacy = [function for function, codes in probed if 0 not in codes]
    with open(f".tdd/issue-{argv[0]}-legacy", "w", encoding="utf-8") as handle:
        handle.writelines(f"{function}\n" for function in legacy)
    return 0 if legacy else 3


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
