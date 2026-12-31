"""Skip the words that run another command.

Interface:
  without(words)   `words` from the name of the command they run, past leading prefixes, `VAR=` and `xargs` options
"""

from itertools import dropwhile

PREFIXES = ("sudo", "env", "command", "exec", "nohup", "time", "nice")


def without(words):
    while words and (words[0] in PREFIXES or "=" in words[0]):
        words = words[1:]
    if words[:1] == ["xargs"]:
        return without(list(dropwhile(lambda word: word.startswith("-"), words[1:])))
    return words
