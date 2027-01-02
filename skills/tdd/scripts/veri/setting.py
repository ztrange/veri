"""setting.sh's entry point: the one reader of a project's veri.toml.

A run reads the file at its recorded branch base.
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import sys
import tomllib

import entry

FILE = "veri.toml"
USAGE = "usage: setting.sh <table>.<key> [repo-root]"


def value_of(root, table, key):
    try:
        with open(os.path.join(root, FILE), "rb") as source:
            text = source.read()
    except FileNotFoundError:
        return None
    return value_in(text, table, key)


def value_in(text, table, key):
    section = tomllib.loads(text.decode()).get(table)
    return section.get(key) if isinstance(section, dict) else None


def main(argv):
    name = argv[0].split(".") if len(argv) in (1, 2) else []
    if len(name) != 2 or not all(name):
        return entry.refuse(usage=USAGE)
    table, key = name
    root = argv[1] if len(argv) > 1 else "."
    try:
        import detect_test_command

        text = detect_test_command.held_at_base(root, FILE)
        value = value_of(root, table, key) if text is None else value_in(text, table, key)
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        return entry.refuse(f"{FILE}: {exc}")
    if value is None:
        return 3
    print(value if isinstance(value, str) else json.dumps(value))
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
