"""The PreToolUse hook command that refuses a Bash command that searches the whole disk.

Reads the tool call Claude Code hands it as JSON on stdin; exit 2 with one stderr line for a `find` or `fd` from a root, or a `locate` or `mdfind`, in any
segment of the line and behind a path, `sudo` or `VAR=`; else 0.

Interface:
  ROOTS        the words a find may not take as a path operand
  main(argv)   reads the call on stdin; 2 for a wide find, else 0
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import shlex
import sys

from entry import write

ROOTS = ("/", "~", "$HOME", "/Users", "/System", "/private", "/Volumes")
PREFIXES = ("sudo", "env", "command", "exec", "nohup", "time", "nice")
SEPARATORS = "();<>|&"
MESSAGE = "leaf-search-ban: the script paths are in your prompt; bail rather than search the disk"


def segments(command):
    """The commands of a shell line as word lists, split at `;`, `&&`, `||`, `|` and `&` even when glued to a word."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split, lexer.commenters = True, ""
    parts = [[]]
    for word in lexer:
        if word.strip(SEPARATORS) == "":
            parts.append([])
        else:
            parts[-1].append(word)
    return parts


def is_root(word):
    return (word.rstrip("/") or word[:1]) in ROOTS


def find_paths(args):
    """The path operands of a find's arguments: after its leading options, up to the first expression word."""
    args = list(args)
    while args and args[0] in ("-L", "-H", "-P"):
        args.pop(0)
    paths = []
    for word in args:
        if word[:1] in ("-", "!", "(", ","):
            break
        paths.append(word)
    return paths


def wide(words):
    while words and (words[0] in PREFIXES or "=" in words[0]):
        words = words[1:]
    if not words:
        return False
    name, args = os.path.basename(words[0]), words[1:]
    if name in ("locate", "mdfind"):
        return True
    if name == "find":
        return any(is_root(path) for path in find_paths(args))
    return name == "fd" and bool(args) and is_root(args[-1])


def main(argv):
    call = json.loads(sys.stdin.read())
    try:
        parts = segments(call["tool_input"]["command"])
    except ValueError:
        write(sys.stderr, MESSAGE + " (the command does not parse)")
        return 2
    if any(wide(words) for words in parts):
        write(sys.stderr, MESSAGE)
        return 2
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
