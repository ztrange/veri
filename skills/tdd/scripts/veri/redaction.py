"""Redacting secrets from text veri hands GitHub: token shapes and the values of the variables VERI_REDACT_VARS names,
replaced by [redacted]. github passes every gh argument through `redact`, run_records every string it pushes."""
import base64
import binascii
import getpass
import json
import os
import platform
import plistlib
import re
import socket
import tempfile
import unicodedata
import urllib.parse

import run_dir
import tunables

REDACTED = "[redacted]"
OAUTH_TOKEN_FILE = "VERI_OAUTH_TOKEN_FILE"
_TOKEN_SHAPES = re.compile(
    r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,}|sk-ant-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}")
# The same shapes read in two parts, so a token glued to the next one is two tokens: a prefix, then the shape at its
# minimum length, then the characters it may run on in.
_PREFIX = re.compile(r"gh[pousr]_|github_pat_|sk-ant-|AKIA")
_AT_LEAST = {"github_pat_": (re.compile(r"[A-Za-z0-9_]{22}"), re.compile(r"[A-Za-z0-9_]*")),
             "sk-ant-": (re.compile(r"[A-Za-z0-9_-]{20}"), re.compile(r"[A-Za-z0-9_-]*")),
             "AKIA": (re.compile(r"[0-9A-Z]{16}"), re.compile("")),
             **{"gh%s_" % kind: (re.compile(r"[A-Za-z0-9]{36}"), re.compile(r"[A-Za-z0-9]*")) for kind in "pousr"}}
# A token's documented length after its prefix. A run-on that crosses a split point stops there, so a token ending a
# line takes no more of the next line than that: none for a full-length one. sk-ant- keys vary in length; 101 is the
# longest documented, so a shorter one ending a line may take up to 101 minus its length of the next line with it.
_DOCUMENTED = {"github_pat_": 82, "sk-ant-": 101, "AKIA": 16, **{"gh%s_" % kind: 36 for kind in "pousr"}}
# Where a secret may be split: a line break or its JSON string escape, or a zero-width character (ZWSP, ZWNJ, ZWJ, BOM,
# soft hyphen). A line break takes with it the blanks and one backslash before it, and the next line's indent and any
# run of markdown prefixes (`> `, `>`, `- `, `* `, `+ `, `# `), so a secret wrapped into a quote or a list is still one.
_BREAK = re.compile(r"\r\n|\r|\n|\\r\\n|\\r|\\n|[\u200b\u200c\u200d\ufeff\u00ad]")
_ZERO_WIDTH = "\u200b\u200c\u200d\ufeff\u00ad"
# A continuation line may also start with a gh CI log's prefix, `<job>\t<step>\t<ISO timestamp>Z `, or a bare ISO
# timestamp and a space: a token folded across two log lines is still one.
# Each field is read at most 256 characters deep, so a break costs a bounded read and the pass stays linear.
_LINE_START = re.compile(
    r"(?:(?:[^\t\r\n]{0,256}\t[^\t\r\n]{0,256}\t)?\d{4}-\d\d-\d\dT[\d:.]{1,32}Z )?"
    r"[ \t]*(?:(?:>[ \t]?|[-*+#][ \t])[ \t]*)*")
# A base64 or base64url run long enough to encode the shortest secret (an 8-character value).
_BASE64 = re.compile(r"[A-Za-z0-9+/_-]{12,}={0,2}")
_URLSAFE = str.maketrans("-_", "+/")


def _joined(text):
    """<text> with every split point _BREAK finds removed (a line break with what goes with it), and where each piece
    of it starts in <text>: [(joined start, text start)]. One pass: each character is read a bounded number of times."""
    pieces, starts, at, joined = [], [], 0, 0
    for found in _BREAK.finditer(text):
        start, end = found.start(), found.end()
        if end <= at:
            continue
        if found.group() not in _ZERO_WIDTH:
            while start > at and text[start - 1] in " \t":
                start -= 1
            if start > at and text[start - 1] == "\\":
                start -= 1
                while start > at and text[start - 1] in " \t":
                    start -= 1
            end = _LINE_START.match(text, end).end()
        if start > at:
            pieces.append(text[at:start])
            starts.append((joined, at))
            joined += start - at
        at = max(at, end)
    pieces.append(text[at:])
    starts.append((joined, at))
    return "".join(pieces), starts


def _piece_index(starts, index):
    """Which piece of the joined text holds character <index>."""
    low, high = 0, len(starts) - 1
    while low < high:
        middle = (low + high + 1) // 2
        if starts[middle][0] <= index:
            low = middle
        else:
            high = middle - 1
    return low


def _in_text(starts, index):
    """Where character <index> of the unbroken text sits in the text."""
    low = _piece_index(starts, index)
    return starts[low][1] + index - starts[low][0]


def _piece_end(starts, index, length):
    """Where the piece of the joined text holding character <index> ends: the next piece's start, else <length>."""
    low = _piece_index(starts, index)
    return starts[low + 1][0] if low + 1 < len(starts) else length


def _decodes_to_secret(run, values):
    """Whether the base64 (or base64url) <run>, read from each of its four alignments, decodes to text holding a token
    shape or a listed variable's value."""
    run = run.rstrip("=").translate(_URLSAFE)
    for skip in range(4):
        aligned = run[skip:]
        aligned = aligned[:-1] if len(aligned) % 4 == 1 else aligned
        aligned += "=" * (-len(aligned) % 4)
        try:
            decoded = base64.b64decode(aligned).decode("latin-1")
        except binascii.Error:
            continue
        decoded = _joined(decoded)[0]
        if _TOKEN_SHAPES.search(decoded) or any(value in decoded for value in values):
            return True
    return False


def listed_names():
    """The names VERI_REDACT_VARS lists (its default when it names none: there is no turning value redaction off)."""
    return tunables.get("VERI_REDACT_VARS").split() or tunables.default("VERI_REDACT_VARS").split()


def oauth_token_in_file(environ):
    """The content of the file `VERI_OAUTH_TOKEN_FILE` names in <environ>, "" when it names none that can be read."""
    if environ.get(OAUTH_TOKEN_FILE):
        try:
            with open(environ[OAUTH_TOKEN_FILE]) as token_file:
                return token_file.read()
        except OSError:
            pass
    return ""


def redact_listed(raw):
    """The bytes <raw> with every listed value (`_listed_values`) replaced by [redacted], every other byte kept."""
    for value in sorted(_listed_values(), key=len, reverse=True):
        raw = raw.replace(value.encode(), REDACTED.encode())
    return raw


def settled_length(raw):
    """How many bytes at the start of <raw> can be redacted before the bytes after it are known: up to an unfinished
    listed value, and never into a complete one."""
    values = [value.encode() for value in _listed_values()]
    unfinished = max((size for value in values for size in range(1, len(value)) if raw.endswith(value[:size])),
                     default=0)
    cut = len(raw) - unfinished
    spans = [(found.start(), found.start() + len(value)) for value in values
             for found in re.finditer(b"(?=%s)" % re.escape(value), raw)]
    for start, end in sorted(spans, key=lambda span: span[1], reverse=True):
        if start < cut < end:
            cut = start
    return cut


def _listed_values():
    """The values, 8 characters or more, of the variables VERI_REDACT_VARS names (`listed_names`) and of the token
    `VERI_OAUTH_TOKEN_FILE` holds, each also as a JSON string escapes it, non-ASCII characters as `\\u` escapes or
    raw."""
    values = [tunables.read(name) for name in listed_names()] + [oauth_token_in_file(tunables.environment())]
    values = [value for value in values if len(value) >= 8]
    escaped = [json.dumps(value, ensure_ascii=ascii_only)[1:-1] for value in values for ascii_only in (True, False)]
    return values + [form for form in escaped]


def _secret_spans(text, values):
    """The (start, end) spans of <text> holding a token shape or one of <values>, or a base64 run that decodes to one,
    each found in <text> joined across its split points."""
    joined, starts = _joined(text)
    found = [(run.start(), run.end()) for run in _BASE64.finditer(joined) if _decodes_to_secret(run.group(), values)]
    reached = 0
    for prefix in _PREFIX.finditer(joined):
        least, run_on = _AT_LEAST[prefix.group()]
        shape = least.match(joined, prefix.end())
        if shape:
            # A shape starting inside the last one runs on from where that one ended, never back over it: one pass.
            # A run-on reads on to the end of its own piece of the text; past a split point it reads only up to the
            # token's documented length. Both reads are bounded, so the pass stays linear.
            at = max(shape.end(), reached)
            piece_end = _piece_end(starts, at - 1, len(joined))
            reached = run_on.match(joined, at, piece_end).end()
            if reached == piece_end:
                reached = run_on.match(joined, reached, max(reached, prefix.end() + _DOCUMENTED[prefix.group()])).end()
            found.append((prefix.start(), reached))
    for value in values:
        at = joined.find(value)
        while at != -1:
            found.append((at, at + len(value)))
            at = joined.find(value, at + len(value))
    # Each match, made on the joined text only, covers the text from its first character to its last, whatever split
    # points lie between.
    return [(_in_text(starts, first), _in_text(starts, last - 1) + 1) for first, last in found]


def redact(text):
    """<text> with every token-shaped string, and every value (8 characters or more) of a variable VERI_REDACT_VARS
    names, replaced by [redacted]; no split point (_BREAK and what goes with it) inside one hides it, and a base64 run
    that decodes to one is replaced whole. What a token ending a line may take of the next: nothing at its documented
    length (gh[pousr]_ 36, github_pat_ 82, AKIA 16 after the prefix; a listed value exactly), and for an sk-ant- key,
    whose length varies, up to 101 minus its own length of the next line's first characters."""
    return _redact(text, _listed_values())


def _redact(text, values):
    """`redact` with the listed values <values>."""
    merged = []
    for start, end in sorted(_secret_spans(text, values)):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    out, at = [], 0
    for start, end in merged:
        out += [text[at:start], REDACTED]
        at = end
    out.append(text[at:])
    return "".join(out)


MAC_PREFIXES = ("/System/Volumes/Data", "/private")
PREFERENCES = "/Library/Preferences/SystemConfiguration/preferences.plist"
# A path ends where a path component cannot go on: a sensitive path followed by a letter, digit, `_` or `-` is another
# path (`/Users/<name>2`), left alone.
PATH_END = r"(?![A-Za-z0-9_-])"
PATH_START = r"(?<![A-Za-z0-9_.-])"
GENERIC_TEMP = re.compile(PATH_START + r"(?:/System/Volumes/Data)?(?:/private)?"
                          r"(?:/var/folders/[^/\s\"'`]+/[^/\s\"'`]+/[A-Z]"
                          r"|/tmp)" + PATH_END)
# A whole word: no letter or digit on either side, and not the inside of a placeholder (`<user>`), so a second pass
# finds nothing new; a preceding encoded slash (`%2F`, `%2f`) also starts a word.
WORD = r"(?:(?<![A-Za-z0-9<])|(?<=%%2[Ff]))%s(?![A-Za-z0-9>])"
LOCAL_REDACTED = "<redacted>"


def _path_bases(path):
    """<path> as given and resolved, with and without the macOS prefixes (`/private`, `/System/Volumes/Data`)."""
    bases = set()
    for spelled in {path, os.path.realpath(path)}:
        bare = spelled
        for prefix in MAC_PREFIXES:
            bare = bare.removeprefix(prefix)
        if not bare.strip("/"):
            continue
        bases |= {bare, "/private" + bare, "/System/Volumes/Data" + bare, "/System/Volumes/Data/private" + bare}
    return bases


def _path_spellings(path):
    """The spellings the readable layer replaces: each base, with `/` written as an escaped slash, and URL-encoded
    (`safe=""` and `safe="/"`); matched ignoring case, so lower-case hex is the same spelling."""
    forms = set()
    for base in _path_bases(path):
        forms |= {base, base.replace("/", "\\/"), urllib.parse.quote(base, safe=""), urllib.parse.quote(base, safe="/")}
    return forms


def _plist_names():
    """The Bonjour LocalHostName and the ComputerName from the system preferences, read with plistlib (no process);
    none when the file or a key is absent or unreadable."""
    try:
        with open(PREFERENCES, "rb") as f:
            prefs = plistlib.load(f)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return set()
    found = set()
    for keys in (("System", "Network", "HostNames", "LocalHostName"), ("System", "System", "ComputerName")):
        value = prefs
        for key in keys:
            value = value.get(key) if isinstance(value, dict) else None
        if isinstance(value, str) and value:
            found.add(value)
    return found


def _host_forms():
    """The names this machine goes by, learnt with no process: socket.gethostname(), platform.node() and the plist's
    LocalHostName and ComputerName; each with its first DNS label, each also with `.local` and with `-` and space
    written either way. An IP-looking name is kept whole, never split; a form that is all digits or under 3
    characters is left out."""
    forms = set()
    for name in ({socket.gethostname(), platform.node()} | _plist_names()) - {""}:
        if re.fullmatch(r"[0-9.]+|[0-9A-Fa-f:]*:[0-9A-Fa-f:.]*", name):
            forms.add(name)
            continue
        names = {name, name.split(".")[0]}
        for each in names:
            forms |= {each, each + ".local", each.replace("-", " "), each.replace(" ", "-"),
                      each.replace("-", " ") + ".local", each.replace(" ", "-") + ".local"}
    return {form for form in forms if len(form) >= 3 and not form.replace(".", "").isdigit()
            or re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}", form)}


def _account_names():
    """The account's name: the home directory's last component, and getpass.getuser() when it differs; a name under
    3 characters, or veri's own, is left out."""
    names = {os.path.basename(os.path.expanduser("~").rstrip("/"))}
    try:
        names.add(getpass.getuser())
    except (KeyError, OSError):
        pass
    return {name for name in names if len(name) >= 3 and name != "veri"}


def _sensitive(run):
    """(paths by placeholder, host forms, account names) for the run at <run>."""
    run = os.path.abspath(run)
    paths = (("<repo>", [p for p in (run, run_dir.main_of_worktree(run)) if p]),
             ("<tmp>", [p for p in (tempfile.gettempdir(), os.environ.get("TMPDIR", "").rstrip("/")) if p]),
             ("~", [os.path.expanduser("~")]))
    return paths, _host_forms(), _account_names()


def redactions_for(run, also=()):
    """The two layers a carried string goes through.

    readable: (regex, replacement) steps, in order: the paths as plain substrings ending at a path boundary, the longest
    first within each kind (the worktree and main clone roots `<repo>`, then the temp directories `<tmp>`, then the
    home directory `~`, each in every spelling _path_spellings gives, ignoring case); then any other temp path at a path
    boundary `<tmp>`; then each host form `<host>` and the account name `<user>`, whole words ignoring case.
    fail-closed: (normalized paths, word regex) that a normalized copy of a string must not hold after the first layer;
    one that still does is replaced whole by `<redacted>`."""
    paths, hosts, accounts = _sensitive(run)
    # <also>'s roots join the `<repo>` paths, which _sensitive (one argument, the seam tests fake) gives first.
    paths = tuple((repl, kind + [os.path.abspath(p) for p in also] if repl == "<repo>" else kind)
                  for repl, kind in paths)
    steps = []
    for repl, kind in paths:
        forms = set().union(*(_path_spellings(path) for path in kind))
        steps += [(re.compile(re.escape(form) + PATH_END, re.I), repl) for form in sorted(forms, key=len, reverse=True)]
    steps.append((GENERIC_TEMP, "<tmp>"))
    for names, repl in ((hosts, "<host>"), (accounts, "<user>")):
        steps += [(re.compile(WORD % re.escape(name), re.I), repl) for name in sorted(names, key=len, reverse=True)]
    normalized_paths = {_normalized(base) for _, kind in paths for path in kind for base in _path_bases(path)} - {None}
    words = sorted({_normalized(name) for name in hosts | accounts} - {None}, key=len, reverse=True)
    pattern = "|".join([re.escape(p) + PATH_END for p in sorted(normalized_paths, key=len, reverse=True)]
                       + [r"(?<![a-z0-9<])%s(?![a-z0-9>])" % re.escape(w) for w in words])
    return steps, re.compile(pattern) if pattern else None


ZERO_WIDTH = dict.fromkeys(map(ord, "\u200B‌‍⁠﻿­"))
DECODE_PASSES = 50


def _normalized(text):
    """A copy of <text> as the fail-closed layer reads it, or None when it never stops decoding: URL-decoded (`+` read
    as a space, the form encoding) until it stops changing, each pass shrinking it or leaving it, at most DECODE_PASSES
    passes; then NFKC, with the zero-width characters and the soft hyphen dropped, an escaped slash or a backslash read
    as `/`, case-folded."""
    for _ in range(DECODE_PASSES):
        decoded = urllib.parse.unquote_plus(text)
        if decoded == text:
            break
        text = decoded
    else:
        if urllib.parse.unquote_plus(text) != text:
            return None
    text = unicodedata.normalize("NFKC", text).translate(ZERO_WIDTH)
    return text.replace("\\/", "/").replace("\\", "/").casefold()


def redact_text(text, redactions):
    return _redact_text(text, redactions, _listed_values())


def _redact_text(text, redactions, values):
    """`redact_text` with the listed values <values>."""
    steps, leak = redactions
    text = _redact(text, values)
    for pattern, repl in steps:
        text = pattern.sub(repl, text)
    seen = _normalized(text)
    if seen is None or leak is not None and leak.search(seen):
        return LOCAL_REDACTED
    return text


def redact_local(text, run, also=()):
    """<text> with every local path, host name and account name of the run at <run> replaced, line by line, as a carried
    string is (the two layers redactions_for describes, after the token redaction; <also> names more roots written
    `<repo>`): a line still holding one after the
    first layer is replaced whole by `<redacted>`, so one leak costs one line, never the rest."""
    redactions = redactions_for(run, also)
    values = _listed_values()
    return "\n".join(_redact_text(line, redactions, values if at else ())
                     for at, line in enumerate(text.split("\n")))


def redact_value(value, redactions):
    """<value> (decoded JSON) with every string in it, keys included, redacted; the structure is kept as it is. A key
    whose redacted name another key already holds (an original one or one redacted before it) is suffixed, `~-2`,
    `<redacted-2>`…, so no value is lost."""
    if isinstance(value, str):
        return redact_text(value, redactions)
    if isinstance(value, list):
        return [redact_value(item, redactions) for item in value]
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            name = redact_text(key, redactions)
            if name != key:
                # A redacted key never takes the place of another: suffix it until it names no key, so no value is lost.
                base, n = name, 1
                while name in value or name in out:
                    n += 1
                    name = ("%s-%d" % (base[:-1], n) + ">" if base.startswith("<") and base.endswith(">")
                            else "%s-%d" % (base, n))
            out[name] = redact_value(item, redactions)
        return out
    return value
