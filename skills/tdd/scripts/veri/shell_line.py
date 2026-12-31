"""Read a shell line.

Interface:
  commands(line)   the commands of the line, each a list of words; ValueError if it does not parse
"""
import shlex


def commands(line):
    separators = "();<>|&\n"
    lexer = shlex.shlex(line, posix=True, punctuation_chars=separators)
    lexer.whitespace = " \t"
    lexer.whitespace_split, lexer.commenters = True, ""
    found = [[]]
    try:
        for word in lexer:
            if word.strip(separators):
                found[-1].append(word)
            else:
                found.append([])
    except ValueError as error:
        raise ValueError("the command does not parse") from error
    return found
