"""The trace-answer reading of a skill-edit step: a unit's changed sentences and the verify-trace-rows answer."""
import re

from extract_result import extract

CLAIM_WORDS = TRACED, UNTRACED, NOT_CODE = ("TRACED", "UNTRACED", "NOT-CODE")


def _sentences(text):
    """The sentences of `text`: each code fence that opens a line or follows list or quote markers whole, and the text
    between fences split at each blank line and after each `.`, `!` or `?` that whitespace follows; whitespace runs
    collapsed."""
    sentences = []
    parts = re.split(r"^[ \t]*(?:(>)[ \t]*|(?:[-*+]|\d+[.)])[ \t]+)*"
                     r"((`{3,}(?![^\n]*`)|~{3,}).*?^[ \t]*(?(1)(?:>[ \t]*)+)\3(?:(?<=`)`*|(?<=~)~*)(?=[ \t]*$))",
                     text, flags=re.DOTALL | re.MULTILINE)
    del parts[1::4]
    del parts[2::3]
    for i, part in enumerate(parts):
        pieces = [part] if i % 2 else re.split(r"(?<=[.!?])\s+|\n\s*\n", part)
        sentences += [" ".join(piece.split()) for piece in pieces]
    return [s for s in sentences if s]


def changed_sentences(before, after):
    """The sentences of `after` that `before` does not hold, in `after`'s order."""
    held = set(_sentences(before))
    return [s for s in _sentences(after) if s not in held]


def _verb_first(line):
    """`line` with an id-first claim line (`<id> <VERB> ...`) turned verb-first; any other line as it is. Only a first
    word shaped like a claim id flips, so prose such as `All TRACED claims cite HEAD.` stays prose."""
    claim_id = r"[A-Za-z][A-Za-z0-9-]*\d[A-Za-z]*"
    words = line.split()
    flips = words[1:2] in [[word] for word in CLAIM_WORDS] and re.fullmatch(claim_id, words[0])
    return " ".join([words[1], words[0]] + words[2:]) if flips else line


def trace_answer(text):
    """(the line as written, the line verb-first) for each claim-word line of the trace answer `text`."""
    pairs = [(line, _verb_first(line)) for line in map(str.strip, extract(text).splitlines())]
    return [(line, verb) for line, verb in pairs if verb.split()[:1] in [[word] for word in CLAIM_WORDS]]


def trace_lines(text):
    return [verb for _, verb in trace_answer(text)]


def wanted_claims(rows, sentences):
    return [claim_id for claim_id, _ in rows] + ["S%d" % k for k in range(1, len(sentences) + 1)]


def well_formed(words):
    return ((words[0] == NOT_CODE and len(words) > 1)
            or (words[0] == TRACED and len(words) > 2 and re.fullmatch(r"\S+:\d+", words[2]))
            or (words[0] == UNTRACED and len(words) > 2))


def trace_misses(rows, sentences, text):
    """(asked claim ids more than one claim-word line names, well-formed or not; asked claim ids no well-formed line
    answers) in the trace answer `text`, each id named once."""
    wanted = wanted_claims(rows, sentences)
    lines = list(map(str.split, trace_lines(text)))
    ids = [words[1] for words in lines if well_formed(words)]
    verdicts = [(words[1], words[0]) for words in lines if words[1:]]
    return (list(dict.fromkeys(claim_id for claim_id, verb in verdicts
                               if claim_id in wanted and any(i == claim_id and v != verb for i, v in verdicts))),
            [claim_id for claim_id in wanted if claim_id not in ids])
