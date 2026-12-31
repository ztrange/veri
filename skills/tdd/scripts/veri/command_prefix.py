"""Skip the words that run another command.

Interface:
  without(words)   `words` from the name of the command they run, past leading prefixes, `VAR=` and `xargs` options
"""

XARGS_VALUED = ("-n", "-I", "-L", "-P", "-s", "-d", "-E", "-a")


def without(words):
    prefixes = ("sudo", "env", "command", "exec", "nohup", "time", "nice")
    while words and (words[0] in prefixes or "=" in words[0]):
        words = words[1:]
    if words[:1] == ["xargs"]:
        words = words[1:]
        while "".join(words[:1]).startswith("-"):
            words = words[2 if words[0] in XARGS_VALUED else 1:]
        return without(words)
    return words
