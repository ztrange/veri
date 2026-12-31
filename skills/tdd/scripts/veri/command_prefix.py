"""Skip the words that run another command.

Interface:
  without(words)   `words` from the name of the command they run, past any leading prefixes
"""

PREFIXES = ("sudo", "env", "command", "exec", "nohup", "time", "nice")


def without(words):
    while words and words[0] in PREFIXES:
        words = words[1:]
    return words
