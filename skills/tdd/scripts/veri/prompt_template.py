"""The template mechanics the prompt builders share: reading a template, `{{INCLUDE:x}}` expansion, `{{X}}` filling.

A library module (no shim, no main). Everything is bytes: a template or spec is bytes, a path may be str or bytes.

- `read(path)`: the file's bytes with trailing newlines stripped; raises OSError when it cannot be read.
- `break_timeout(spec)`: the BREAK_TIMEOUT value, bytes: VERI_MUTATION_PROBE_TIMEOUT when set, else three times the
  larger of `baseline=` and `full=` in the `-preflight` record beside `spec` (str), never under 120 nor over 600; the
  tunable's default when there is no record or it holds neither.
- `spec_text_of(path)`: `read(path)`, or `b""` when the file cannot be read.
- `has_heading(text, heading)`: `markdown_sections.has_heading`, handed on to the prompt builders.
- `IncludeRefused`: raised by `expand_includes`; `args[0]` is the stderr line, bytes, without its newline.
- `expand_includes(text, prompts, chain=())`: `text` (bytes) with every `{{INCLUDE:x}}` replaced by the expanded
  content of `<prompts>/x` (`prompts` bytes); raises `IncludeRefused` for a missing or unreadable partial and for one
  that includes itself. A partial that is a directory expands to nothing, after `cat: <path>: Is a directory` on stderr.
- `fill(text, pairs)`: `text` with each `{{NAME}}` replaced, pair by pair in order, from `pairs` of `(name bytes,
  value)`; a value is bytes, or a callable returning bytes that is called only when its placeholder is still in
  the text at its turn (and may raise `IncludeRefused`). A later pair therefore sees what an earlier value inserted.

The verifier's blindness checks are not here: they stay in `build_verify_prompt`, which decides what its prompt is built
from.
"""
import os
import re
import sys

import run_dir
import tunables
from markdown_sections import has_heading as has_heading


def read(path):
    with open(path, "rb") as f:
        return f.read().rstrip(b"\n")


def break_timeout(spec):
    if (seconds := tunables.read(tunables.MUTATION_PROBE_TIMEOUT_KNOB, None)) is not None:
        return os.fsencode(seconds)
    try:
        record = read(spec.removesuffix(run_dir.SPEC_SUFFIX) + run_dir.PREFLIGHT_SUFFIX)
    except FileNotFoundError:
        record = b""
    seconds = [int(found) for found in re.findall(rb"(?:baseline|full)=(\d+)", record)]
    if not seconds:
        return os.fsencode(tunables.default(tunables.MUTATION_PROBE_TIMEOUT_KNOB))
    return b"%d" % min(600, max(120, 3 * max(seconds)))


def spec_text_of(path):
    try:
        return read(path)
    except OSError:
        return b""


class IncludeRefused(Exception):
    pass


def expand_includes(text, prompts, chain=()):
    out = b""
    while (match := re.search(rb"\{\{INCLUDE:([^}]*)\}\}", text)):
        part = prompts + b"/" + match[1]
        out += text[:match.start()]
        text = text[match.end():]
        if not os.access(part, os.R_OK):
            raise IncludeRefused(b"missing partial: " + part)
        if part in chain:
            raise IncludeRefused(b"partial includes itself: " + part)
        try:
            content = read(part)
        except IsADirectoryError:
            sys.stderr.buffer.write(b"cat: " + part + b": Is a directory\n")
            content = b""
        out += expand_includes(content, prompts, chain + (part,))
    return out + text


def fill(text, pairs):
    for name, value in pairs:
        placeholder = b"{{" + name + b"}}"
        if callable(value):
            if placeholder not in text:
                continue
            value = value()
        text = text.replace(placeholder, value)
    return text
