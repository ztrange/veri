"""Whether the leaf an owner file names is alive."""
import os
import re
import time

import run_dir
from pid_file import ps_field

OWNER_EXIT_WAIT = 30.0


def ends_in_time(alive):
    """True once `alive()` is false, asked at once and then every 0.1 s.
    False if it is still true at the first ask OWNER_EXIT_WAIT seconds or more after the start."""
    deadline = time.monotonic() + OWNER_EXIT_WAIT
    while alive():
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)
    return True


def live_leaf(ownerfile, root=""):
    """(pid, name), both text, from line 1 of <ownerfile>: pid as written, name the rest.
    None if it cannot be read, `<root>/.tdd/<name>.exit` exists, pid is not a positive decimal number,
    `kill 0` fails or line 2, when there is one, is not the start time ps gives for pid."""
    try:
        with open(ownerfile, errors="replace") as f:
            pid, *rest = f.readline().split(None, 1) or [""]
            started = f.readline().strip()
    except OSError:
        return None
    name = "".join(rest).strip()
    if os.path.exists(run_dir.run_file(root, f"{name}.exit")):
        return None
    if not re.fullmatch(r"0*[1-9][0-9]*", pid):
        return None
    try:
        os.kill(int(pid), 0)
    except OSError:
        return None
    if started and (live := ps_field("lstart", pid)) and live != started:
        return None
    return pid, name
