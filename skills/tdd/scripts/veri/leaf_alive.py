"""Whether the leaf an owner file names is alive."""
import os
import re

from pid_file import ps_field


def live_leaf(ownerfile):
    """(pid, name), both text, from line 1 of <ownerfile>: pid as written, name the rest.
    None if it cannot be read, pid is not a positive decimal number, `kill 0` fails or line 2, when
    there is one, is not the start time ps gives for pid."""
    try:
        with open(ownerfile) as f:
            pid, *rest = f.readline().split(None, 1) or [""]
            started = f.readline().strip()
    except OSError:
        return None
    if not re.fullmatch(r"0*[1-9][0-9]*", pid):
        return None
    try:
        os.kill(int(pid), 0)
    except OSError:
        return None
    if started and (live := ps_field("lstart", pid)) and live != started:
        return None
    return pid, "".join(rest).strip()
