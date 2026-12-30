"""One claim line of a trace answer."""


def normalised(line, claim_words):
    """`line` with its first two words swapped if the second is in `claim_words`, else as given."""
    words = line.split()
    if len(words) > 1 and words[1] in claim_words:
        return " ".join([words[1], words[0]] + words[2:])
    return line
