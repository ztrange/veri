"""legacy-functions.sh's reading of the develop-legacy leaf's report, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import re
import sys

import entry
import extract_result

USAGE = "usage: legacy-functions.sh <n>"
REPORT = ".tdd/develop-legacy.out"
LINE = re.compile(r"^(FUNCTION|MUTATION):[ \t]*(.*?)[ \t\r]*$", re.MULTILINE)


def fields(value):
    """The three ` | ` fields of a report line's value, else None."""
    found = value.split(" | ")
    return found if len(found) == 3 else None


def readable(text):
    """True when <text> has a FUNCTION: line, each one is `none` or names a watched or legacy function, and
    each legacy one is followed by a readable MUTATION: line."""
    functions = []
    for key, value in LINE.findall(text):
        if key == "FUNCTION":
            functions.append((value, []))
        elif functions and fields(value):
            functions[-1][1].append(value)
    return bool(functions) and all(
        value == "none" or (row := fields(value)) and (row[2] == "watched" or row[2] == "legacy" and mutations)
        for value, mutations in functions)


def main(argv):
    if len(argv) != 1:
        return entry.refuse(usage=USAGE)
    with open(REPORT, encoding="utf-8") as handle:
        text = extract_result.extract(handle.read())
    if not readable(text):
        return entry.refuse(f"legacy-functions.sh: cannot read the report {REPORT}")
    legacy = [value.removesuffix(" | legacy") for key, value in LINE.findall(text)
              if key == "FUNCTION" and value.endswith(" | legacy")]
    with open(f".tdd/issue-{argv[0]}-legacy", "w", encoding="utf-8") as handle:
        handle.writelines(f"{function}\n" for function in legacy)
    return 0 if legacy else 3


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
