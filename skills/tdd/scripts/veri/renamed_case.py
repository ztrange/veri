"""Decides whether a pytest case was renamed: same text, another name on its def line."""
import re

from case_reader import unescaped
from js_tests import CALL

DEF = re.compile(r"^([ \t]*)(?:async[ \t]+)?def[ \t]+(test_\w+)")
GO_FUNC = re.compile(r"^()func[ \t]+(Test\w+)")
JS_CASE = re.compile(r"^([ \t]*)" + CALL + r"""(["'`])((?:\\.|.)+?)\2""")


def case_texts(source):
    lines = source.splitlines()
    joined = "\n".join(lines)
    texts, at = {}, 0
    for start, line in enumerate(lines):
        js = JS_CASE.match(joined[at:])
        at += len(line) + 1
        found = DEF.match(line) or GO_FUNC.match(line) or js
        if not found:
            continue
        named = start + found.group(0).count("\n")
        end = named + 1
        while end < len(lines) and (not lines[end].strip()
                                    or len(lines[end]) - len(lines[end].lstrip()) > len(found.group(1))):
            end += 1
        if found is js and end < len(lines) and lines[end].lstrip()[:1] in ("}", ")") \
                and len(lines[end]) - len(lines[end].lstrip()) == len(found.group(1)):
            end += 1
        first = start
        while first and lines[first - 1].lstrip().startswith("@"):
            first -= 1
        raw = found.group(found.lastindex)
        title = unescaped(raw)
        texts[title] = ("\n".join(lines[start:named + 1]).replace(raw, title, 1),
                        "\n".join(lines[first:start] + lines[named + 1:end]).rstrip())
    return texts


def _counterpart(name, old_source, new_source, taken, same_body):
    old = case_texts(old_source).get(name)
    if old is None:
        return None
    for other, (head, body) in sorted(case_texts(new_source).items()):
        if other not in taken and (body == old[1]) == same_body \
                and head.replace(other, name, 1) == old[0]:
            return other
    return None


def renamed_to(name, old_source, new_source, taken):
    """The case of new_source, not in `taken`, whose text is old_source's `name` case but for its name."""
    other = _counterpart(name, old_source, new_source, taken, True)
    if other is not None:
        taken.add(other)
    return other


def renamed_and_changed_to(name, old_source, new_source, taken):
    """The case of new_source, not in `taken`, whose def line is old_source's `name` case's but for its name, body
    differing."""
    return _counterpart(name, old_source, new_source, taken, False)
