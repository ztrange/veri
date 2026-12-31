"""The PreToolUse hook command that refuses a Bash command that searches the whole disk or a slow grep.

Reads the tool call Claude Code hands it as JSON on stdin;
exit 2 with one stderr line for a `find` or `fd` from a root, or a `locate` or `mdfind`,
in any segment of the line, behind a path, `sudo` or `VAR=`; exit 2 too for a `grep` or `egrep`
whose pattern has a repeat count over 500, unless it runs under `LC_ALL=C` or with `-P` or `-F`,
the one line saying to use `-P` or a repeat count of 100 or less; else 0.

Interface:
  ROOTS        the words a find may not take as a path operand
  main(argv)   reads the call on stdin; 2 for a wide find or a slow grep, else 0
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import json
import os
import re
import shlex
import sys

import entry

ROOTS = ("/", "~", "$HOME", "/Users", "/System", "/private", "/Volumes")
REPEAT_LIMIT = 100
MESSAGE = "leaf-search-ban: the script paths are in your prompt; bail rather than search the disk"
SLOW_MESSAGE = (f"leaf-search-ban: a repeat count over {REPEAT_LIMIT} can take minutes on long lines; "
                f"use grep -P or a repeat count of {REPEAT_LIMIT} or less")


def segments(command):
    """The commands of a shell line as word lists, split at `;`, `&&`, `||`, `|` and `&` even when glued to a word."""
    separators = "();<>|&\n"
    lexer = shlex.shlex(command, posix=True, punctuation_chars=separators)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t", True, ""
    parts = [[]]
    for word in lexer:
        if word.strip(separators) == "":
            parts.append([])
        else:
            parts[-1].append(word)
    return parts


def unbroken(command):
    """`command` with its backslash-continued lines joined."""
    return re.sub(r"(\\\\)|\\\n", r"\1", command)


def is_root(word):
    return (os.path.normpath(word).rstrip("/") or "/") in ROOTS


def after_xargs(args):
    """`args` without xargs's leading options, and the value of those that take one."""
    valued = ("-n", "-I", "-L", "-P", "-s", "-d", "-E", "-a")
    i = 0
    while i < len(args) and args[i].startswith("-"):
        i += 2 if args[i] in valued else 1
    return args[i:]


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


def unprefixed(words):
    """`words` from the name of the command they run, past prefixes, `VAR=` and `xargs`."""
    prefixes = ("sudo", "env", "command", "exec", "nohup", "time", "nice")
    while words and (words[0] in prefixes or "=" in words[0] or words[0] == "xargs"):
        words = after_xargs(words[1:]) if words[0] == "xargs" else words[1:]
    return words


def slow_grep(words):
    repeat = r"\{(?:\d*,)?(\d+),?\\?\}"
    command = unprefixed(words)
    if not any(os.path.basename(word) in ("grep", "egrep") for word in command[:1]):
        return False
    if "LC_ALL=C" in words[:-len(command)]:
        return False
    args = command[1:]
    if any(arg == "--perl-regexp" or re.match(r"-[^-e]*[FP]", arg) for arg in args):
        return False
    return any(int(count) > REPEAT_LIMIT for arg in args for count in re.findall(repeat, arg))


def wide(words):
    words = unprefixed(words)
    if not words:
        return False
    name, args = os.path.basename(words[0]), words[1:]
    if name in ("locate", "mdfind"):
        return True
    if name == "find":
        return any(is_root(path) for path in find_paths(args))
    return name == "fd" and bool(args) and is_root(args[-1])


def refuse(message):
    entry.write(sys.stderr, message)
    return 2


def main(argv):
    call = json.loads(sys.stdin.read())
    try:
        parts = segments(unbroken(call["tool_input"]["command"]))
    except ValueError:
        return refuse(MESSAGE + " (the command does not parse)")
    if any(wide(words) for words in parts):
        return refuse(MESSAGE)
    if any(slow_grep(words) for words in parts):
        return refuse(SLOW_MESSAGE)
    return 0


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
