"""Skip the words that run another command.

Interface:
  without(words)   `words` from the name of the command they run, past leading prefixes, `VAR=` and `xargs` options
"""


def without(words):
    def past_prefixes(words):
        prefixes = ("sudo", "env", "command", "exec", "nohup", "time", "nice")
        while words and (words[0] in prefixes or "=" in words[0]):
            words = words[1:]
        return words

    xargs_valued = ("-n", "-I", "-L", "-P", "-s", "-d", "-E", "-a")
    words = past_prefixes(words)
    while words[:1] == ["xargs"]:
        words = words[1:]
        while words and words[0].startswith("-"):
            words = words[2 if words[0] in xargs_valued else 1:]
        words = past_prefixes(words)
    return words
