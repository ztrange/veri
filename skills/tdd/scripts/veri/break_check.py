"""break-check.sh's computations, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import sys
from pathlib import Path

import entry
from mutation_probe import run_with

USAGE = "usage: break-check.sh <breaks-file> -- <command…>"


def main(argv):
    if len(argv) < 3 or argv[1] != "--":
        return entry.refuse(usage=USAGE)
    rows = [json.loads(line) for line in Path(argv[0]).read_text().splitlines()]
    if run_with({}, argv[2:], timeout=None).returncode:
        return entry.refuse("break-check.sh: the command is red with no break applied")
    broken = {}
    for row in rows:
        path = Path(row["file"])
        content = broken.get(path) or path.read_bytes()
        broken[path] = content.replace(row["old"].encode(), row["new"].encode())
    red = run_with(broken, argv[2:], timeout=None).returncode != 0
    for row in rows:
        print(f"{row['name']}: {'caught' if red else 'unpinned'}")
    return 0 if red else 1


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
