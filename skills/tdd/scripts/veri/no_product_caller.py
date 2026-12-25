"""no-product-caller.sh's caller scan, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import sys

import stem_walk

USAGE = "usage: no-product-caller.sh <name>.sh"
PRODUCT_FILES = [
    "skills/tdd/SKILL.md",
    "Makefile",
]
VERI_DIR = "skills/tdd/scripts/veri"
PRODUCT_DIRS = ["docs/hooks", VERI_DIR]


def product_paths():
    paths = [path for path in PRODUCT_FILES if os.path.isfile(path)]
    for top in PRODUCT_DIRS:
        for root, dirs, files in os.walk(top):
            dirs[:] = sorted(d for d in dirs if d not in ("tests", "__pycache__"))
            paths.extend(
                os.path.join(root, name)
                for name in sorted(files)
                if not name.endswith(".pyc")
            )
    return paths


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    name = argv[0]
    own = (
        os.path.join(VERI_DIR, stem_walk.underscored(name[:-3]) + ".py")
        if name.endswith(".sh")
        else None
    )
    callers = []
    for path in product_paths():
        if path == own:
            continue
        with open(path, encoding="utf-8", errors="replace") as product:
            for number, line in enumerate(product, 1):
                if name in line:
                    callers.append(f"{path}:{number}")
    if not callers:
        return 0
    print("\n".join(callers))
    return 1


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
