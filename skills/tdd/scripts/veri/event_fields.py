"""The field helpers of an event's line: byte escaping, the structural-pass check and the journal readers."""
import json
import os

import tunables

STOPPED = (b"candidates-done", b"budget-spent", b"nothing-structural")
REASONS = b", ".join(STOPPED)
TS, AWAKE, EVENT = "ts", "awake", "event"
CONDUCTOR_START = "conductor-start"


def structural_pass_refusal(args):
    transforms = budget = stopped = b""
    for arg in args:
        key, sep, value = arg.partition(b"=")
        if not sep:
            continue
        if key == b"transforms":
            transforms = value
        elif key == b"budget":
            budget = value
        elif key == b"stopped":
            stopped = value
            if stopped not in STOPPED:
                return b"event.sh: structural-pass stopped=" + stopped + b" is not one of " + REASONS
    if not stopped:
        return b"event.sh: structural-pass needs stopped=, one of " + REASONS
    if stopped == b"budget-spent" and transforms != budget:
        return (b"event.sh: structural-pass stopped=budget-spent needs transforms equal to budget, got transforms="
                + transforms + b" budget=" + budget)
    return None


ESCAPES = {0x22: b'\\"', 0x5c: b"\\\\", 0x08: b"\\b", 0x0c: b"\\f", 0x0a: b"\\n", 0x0d: b"\\r",
           0x09: b"\\t"}
LEADS = ((0xE0, 0xC0, 2, 0x1F), (0xF0, 0xE0, 3, 0x0F), (0xF8, 0xF0, 4, 0x07))


def escape(value):
    out = bytearray()
    i = 0
    while i < len(value):
        byte = value[i]
        if byte in ESCAPES:
            out += ESCAPES[byte]
        elif 0x20 <= byte < 0x7f:
            out.append(byte)
        else:
            nbytes, cp = next(((n, byte & m) for mask, lead, n, m in LEADS if byte & mask == lead), (1, byte))
            for k in range(1, nbytes):
                cont = value[i + k] if i + k < len(value) else 0
                cp = (cp << 6) | (cont & 0x3F)
            if cp <= 0xFFFF:
                out += b"\\u%04x" % cp
            else:
                cp -= 0x10000
                out += b"\\u%04x\\u%04x" % (0xD800 | (cp >> 10), 0xDC00 | (cp & 0x3FF))
            i += nbytes - 1
        i += 1
    return bytes(out)


def read_bytes(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError:
        return b""


def journal_marks(path):
    marks = []
    for text in read_bytes(path).decode(errors="replace").splitlines():
        try:
            mark = json.loads(text)
        except ValueError:
            continue
        if isinstance(mark, dict):
            marks.append(mark)
    return marks


def launch_times(launch, closing):
    opening = launch[0]
    clocked = all(AWAKE in m for m in launch[:launch.index(closing)] if TS in m)
    clock = closing[TS] - opening[TS] if TS in opening.keys() & closing.keys() else None
    awakes = opening.get(AWAKE), closing.get(AWAKE)
    span = awakes[1] - awakes[0] if clocked and None not in awakes and awakes[0] <= awakes[1] else None
    wall = clock
    if wall is None:
        wall = span
    elif span is not None and span < wall:
        wall = span
    return wall, span, clock


def launch_sums(marks):
    """(wall seconds, awake seconds, wall-clock seconds) summed over the journal's launches, each None when one cannot
    be read."""
    from run_end import MARKS
    launches = [[]]
    last_start = max((i for i, m in enumerate(marks) if m.get(EVENT) == CONDUCTOR_START), default=-1)
    names = [m.get(EVENT) for m in marks]
    for index, mark in enumerate(marks):
        starts = names[index:index + 2] == ["skill-repin", CONDUCTOR_START] or (
            names[index] == CONDUCTOR_START and names[:index][-1:] != ["skill-repin"])
        resumed = (index > last_start and mark.get(EVENT) == "resume"
                   and any(m.get(EVENT) in MARKS for m in launches[-1]))
        if launches[-1] and (starts or resumed):
            launches.append([])
        launches[-1].append(mark)
    closings = (next((m for m in launch if m.get(EVENT) in MARKS),
                     [launch[0], *(m for m in launch if TS in m)][-1]) for launch in launches)
    times = zip(*(launch_times(launch, closing) for launch, closing in zip(launches, closings, strict=True)),
                strict=True)
    return tuple(None if None in each else sum(each) for each in times)


def done_fields(path, ts, awake):
    ending = {TS: ts, AWAKE: int(awake) if awake.isdigit() else None}
    wall, span, _ = launch_sums([*journal_marks(path), ending])
    fields = []
    if wall is not None:
        fields.append(b"wall_seconds=%d" % wall)
    if span is not None:
        fields.append(b"awake_seconds=%d" % span)
    fields.append(b"lane=" + os.fsencode(tunables.get("VERI_LABEL", unless_empty=True)))
    return fields
