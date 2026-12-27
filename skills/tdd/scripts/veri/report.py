"""The reader of KEY: value lines off a leaf report.

Each reader keeps its own rule (PRD 017.2): which occurrence wins, whether a space must follow
the colon, whether a `- ` or `* ` bullet may precede the key, how the text splits into lines and
whether a line is stripped first. The text may be str or bytes; a key is always str.
"""

_REQUIRED = "required"
_OPTIONAL = "optional"
_EVERY = "every"
_SPACES = (_REQUIRED, _OPTIONAL, "kept")
_OCCURRENCES = ("first", "last", _EVERY)


def _typed(text, s):
    return s.encode() if isinstance(text, bytes) else s


def _value(line, key, space, bullet):
    """The value of `line` as a `key:` line under the rule, or None when it is not one.

    space: "required" — one space must follow the colon and is removed; "optional" — at most one is
    removed; "kept" — anything may follow and nothing is removed.
    """
    if bullet:
        for mark in ("- ", "* "):
            mark = _typed(line, mark)
            if line.startswith(mark):
                line = line[len(mark):]
                break
    prefix = _typed(line, key + ":")
    if not line.startswith(prefix):
        return None
    value = line[len(prefix):]
    if space == "kept":
        return value
    if value.startswith(_typed(line, " ")):
        return value[1:]
    return value if space == _OPTIONAL else None


def report_values(text, key, *, occurrence=_EVERY, space=_REQUIRED, bullet=False, splitlines=False, strip=False):
    """The values of the `key:` lines of `text`: a list for "every", else the first or last value or None.

    Lines split on "\\n" only unless `splitlines`; `strip` strips each line's surrounding whitespace first.
    """
    if occurrence not in _OCCURRENCES or space not in _SPACES:
        raise ValueError(f"occurrence {occurrence!r}, space {space!r}")
    lines = text.splitlines() if splitlines else text.split(_typed(text, "\n"))
    if strip:
        lines = [line.strip() for line in lines]
    candidates = [_value(line, key, space, bullet) for line in lines]
    values = [value for value in candidates if value is not None]
    if occurrence == _EVERY:
        return values
    if not values:
        return None
    return values[0] if occurrence == "first" else values[-1]


def report_read(text, keys, *, optional_space=False, terminated_only=False):
    fields = {}
    lines = text.replace("\0", "").split("\n")
    if terminated_only:
        lines.pop()
    space = _OPTIONAL if optional_space else _REQUIRED
    for line in lines:
        for key in keys:
            value = _value(line, key, space, False)
            if value is not None:
                fields[key] = value
                break
    return fields


def read_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def red_test_id(test_path, target):
    """The Red case's id: <target> when it names its file (`::`), else <test_path>::<target>."""
    return target if "::" in target else test_path + "::" + target
