"""The PreToolUse hook command that refuses a Bash `find` searching from a filesystem-wide root.

Reads the tool call Claude Code hands it as JSON on stdin; exit 2 with one stderr line for such a find, else 0.

Interface:
  ROOTS        the words a find may not start from
  main(argv)   reads the call on stdin; 2 for a wide find, else 0
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import shlex
import sys

from entry import write

ROOTS = ("/", "~", "$HOME", "/Users", "/System", "/private", "/Volumes")


def main(argv):
    call = json.loads(sys.stdin.read())
    words = shlex.split(call["tool_input"]["command"])
    wide_find = "find" in words and words[words.index("find") + 1:][:1] in [[root] for root in ROOTS]
    wide_fd = words[:1] == ["fd"] and words[-1] in ROOTS
    if wide_find or wide_fd or words[:1] in (["locate"], ["mdfind"]):
        write(sys.stderr, "leaf-search-ban: the script paths are in your prompt; bail rather than search the disk")
        return 2
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
