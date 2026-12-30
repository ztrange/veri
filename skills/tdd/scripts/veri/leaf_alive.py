"""Whether the leaf an owner file names is alive."""


def live_leaf(ownerfile):
    """(pid, name), both text, from line 1 of <ownerfile>: the pid as written, the name the rest of the line."""
    with open(ownerfile) as f:
        pid, *rest = f.readline().split(None, 1)
    return pid, "".join(rest).strip()
