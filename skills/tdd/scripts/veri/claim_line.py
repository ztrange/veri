"""One claim line of a trace answer."""
import re


def normalised(line, claim_words):
    """`line` with its first two words swapped if the first is a claim id and the second is a claim word,
    else as given."""
    words = line.split()
    if (len(words) > 1 and words[1] in ("TRACED", "UNTRACED", "NOT-CODE")
            and re.fullmatch(r"[A-Za-z][A-Za-z0-9-]*\d[A-Za-z]*", words[0])):
        return " ".join([words[1], words[0]] + words[2:])
    return line
