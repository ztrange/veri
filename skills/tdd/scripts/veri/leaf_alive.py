"""Whether the leaf an owner file names is alive."""
import os
import re


def live_leaf(ownerfile):
    """(pid, name), both text, from line 1 of <ownerfile>: pid as written, name the rest.
    None if it cannot be read, pid is not a positive decimal number or `kill 0` fails."""
    try:
        with open(ownerfile) as f:
            pid, *rest = f.readline().split(None, 1) or [""]
    except OSError:
        return None
    if not re.fullmatch(r"0*[1-9][0-9]*", pid):
        return None
    try:
        os.kill(int(pid), 0)
    except OSError:
        return None
    return pid, "".join(rest).strip()
