"""legacy-functions.sh's reading of the develop-legacy leaf's report, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys

import entry
import extract_result
import fused

USAGE = "usage: legacy-functions.sh <n>"
REPORT = ".tdd/develop-legacy.out"
LINE = re.compile(r"^(FUNCTION|MUTATION):[ \t]*(.*?)[ \t\r]*$", re.MULTILINE)


def fields(value):
    """The three ` | ` fields of a report line's value, else None."""
    found = value.split(" | ")
    return found if len(found) == 3 else None


def read_report(text):
    """(value, MUTATION: values) of each FUNCTION: line; None unless there is one, each is `none` or names a watched
    or legacy function, and each legacy one is followed by a readable MUTATION: line."""
    functions = []
    for key, value in LINE.findall(text):
        if key == "FUNCTION":
            functions.append((value, []))
        elif functions and fields(value):
            functions[-1][1].append(fields(value))
    good = all(value == "none" or (row := fields(value)) and (row[2] == "watched" or row[2] == "legacy" and mutations)
               for value, mutations in functions)
    return functions if functions and good else None


def killed(mutations):
    """True when the all-tier command goes red under one of <mutations>, each run through mutation-probe.sh."""
    command = fused.run_script(fused.script("detect-test-command.sh"), "--tier", "all")[1]
    codes = [fused.run_script(fused.script("mutation-probe.sh"), *mutation, "--", "sh", "-c", command)[0]
             for mutation in mutations]
    return 0 in codes


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    with open(REPORT, encoding="utf-8") as handle:
        text = extract_result.extract(handle.read())
    functions = read_report(text)
    if functions is None:
        return entry.refuse(f"legacy-functions.sh: cannot read the report {REPORT}")
    legacy = [value.removesuffix(" | legacy") for value, mutations in functions
              if value.endswith(" | legacy") and not killed(mutations)]
    with open(f".tdd/issue-{argv[0]}-legacy", "w", encoding="utf-8") as handle:
        handle.writelines(f"{function}\n" for function in legacy)
    return 0 if legacy else 3


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
