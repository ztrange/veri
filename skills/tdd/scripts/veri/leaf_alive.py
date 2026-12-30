"""Whether the leaf an owner file names is alive."""


def live_leaf(ownerfile):
    """(pid, name), both text, from line 1 of <ownerfile>: pid as written, name the rest; None if it cannot be read."""
    try:
        with open(ownerfile) as f:
            pid, *rest = f.readline().split(None, 1)
    except OSError:
        return None
    return pid, "".join(rest).strip()
