"""Who owns the worktree's leaf: whether the leaf `.tdd/leaf.owner` names is alive, and the wait for it to end."""
import os
import re
import time

import run_dir
from pid_file import ps_field

OWNER_EXIT_WAIT = 30.0


def owner_ended(alive):
    """Whether `alive()` turns false within OWNER_EXIT_WAIT seconds, asked every 0.1 s."""
    deadline = time.monotonic() + OWNER_EXIT_WAIT
    while alive():
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.1)
    return True


def still_alive_owner(ownerfile, root=""):
    """(pid, name) of the leaf <ownerfile> names while it is alive: its pid answers `kill 0` under the start time on
    line 2, when there is one, and `<root>/.tdd/<name>.exit` does not exist; None otherwise."""
    try:
        with open(ownerfile) as f:
            line, started = f.readline(), f.readline().strip()
    except OSError:
        return None
    fields = line.split(None, 1)
    owner_pid = fields[0] if fields else ""
    owner_name = fields[1].strip() if len(fields) > 1 else ""
    if os.path.exists(run_dir.run_file(root, f"{owner_name}.exit")) or not re.fullmatch(r"0*[1-9][0-9]*", owner_pid):
        return None
    try:
        os.kill(int(owner_pid), 0)
    except OSError:
        return None
    if started and (live := ps_field("lstart", owner_pid)) and live != started:
        return None
    return owner_pid, owner_name
