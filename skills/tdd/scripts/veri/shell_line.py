"""Read a shell line.

Interface:
  commands(line)   the commands of the line, each a list of words; ValueError if it does not parse
"""
import shlex

SEPARATORS = "();<>|&\n"


def commands(line):
    lexer = shlex.shlex(line, posix=True, punctuation_chars=SEPARATORS)
    lexer.whitespace = lexer.whitespace.replace("\n", "")
    lexer.whitespace_split, lexer.commenters = True, ""
    found = [[]]
    try:
        for word in lexer:
            if word.strip(SEPARATORS):
                found[-1].append(word)
            else:
                found.append([])
    except ValueError as error:
        raise ValueError("the command does not parse") from error
    return found
