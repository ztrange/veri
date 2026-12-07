"""suite-reported.sh's computation, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import sys

import event
import leaf_role
import paths
import report_formats
import tunables
from report import report_values

USAGE = "usage: suite-reported.sh <leaf-name>"


def _exempt_keys(leaf):
    prompts = os.path.join(paths.scripts_of(__file__), "prompts")
    name = "develop-revise-diff" if leaf.startswith("revise-diff-") else leaf
    role = leaf_role.leaf_role(leaf)
    if role and name == leaf:
        name = leaf.split("-", 1)[0] + "-" + role["VERI_PHASE"]

    def expand(text):
        def include(match):
            with open(os.path.join(prompts, match[1]), encoding="utf-8") as part:
                return expand(part.read())
        return re.sub(r"\{\{INCLUDE:([^}]*)\}\}", include, text)

    try:
        with open(os.path.join(prompts, name + ".md"), encoding="utf-8") as prompt:
            declared = report_formats.parse(expand(prompt.read()))
    except OSError:
        return None
    except ValueError:
        return []
    return [[key for key in f["keys"] if key not in f.get("optional", ())] for f in declared if f["suite"] == "exempt"]


def main(argv):
    if len(argv) != 1 or not argv[0]:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        with open(f".tdd/{argv[0]}.out", encoding="utf-8", errors="replace") as out:
            text = out.read()

        def reports(key):
            return report_values(text, key, occurrence="first", space="kept", splitlines=True) is not None

        if reports("SUITE"):
            return 0
        exempt = _exempt_keys(argv[0])
        if exempt is None:
            print(f"suite-reported.sh: no prompt file found for {argv[0]}", file=sys.stderr)
            return 2
        for keys in exempt:
            if all(reports(key.removesuffix(":")) for key in keys):
                return 0
    except OSError:
        pass
    event.mark_at(event.RunPlace("", event.context(tunables.environment())), "report-missing",
                  ["name=" + argv[0], "missing=SUITE"])
    print(f"suite-reported.sh: {argv[0]} left no SUITE: line", file=sys.stderr)
    return 2


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
