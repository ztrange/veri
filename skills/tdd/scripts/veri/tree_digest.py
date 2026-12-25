"""The digest of a directory tree, and the first entry that differs from a recorded one."""
import errno
import hashlib
import json
import os
import stat
import unicodedata


def snapshot_digest(snapshot):
    """Every entry of <snapshot>, the marker included (deleting it must show), as a list of (path relative to it,
    token) tuples sorted by path: a directory's token is `directory`; a file's, the sha256 of its content and its
    owner executable bit; a symlink's, the sha256 of its target, never followed. Raises OSError on what it cannot
    read and on a name holding a line break or a control character."""
    lines = []
    for root, dirs, files in os.walk(snapshot, onerror=raise_error):
        for name in files + dirs:
            path = os.path.join(root, name)
            relative = os.path.relpath(path, snapshot)
            if not plain_name(name):
                raise OSError(errno.EINVAL, "a name holding a line break or a control character", path)
            found = plain_entry(path)
            mode = found.st_mode
            if stat.S_ISREG(mode) and found.st_nlink > 1:
                raise OSError(errno.EMLINK, "a file with a second hard link, which may lie outside the snapshot", path)
            if stat.S_ISDIR(mode):
                lines.append((relative, "directory"))
                continue
            if stat.S_ISLNK(mode):
                token = hashlib.sha256(b"symlink " + os.fsencode(os.readlink(path))).hexdigest()
            else:
                token = regular_sha256(path, b" x" if mode & stat.S_IXUSR else b" -")
            lines.append((relative, token))
    return sorted(lines)


def digest_text(entries):
    """The file form of a digest: one JSON list of [path, token] pairs, then a newline."""
    return json.dumps([[path, token] for path, token in entries]) + "\n"


def parse_digest(text):
    """The entries of the file form <text>; ValueError for any text digest_text does not write."""
    pairs = json.loads(text)
    if not isinstance(pairs, list) or not all(
            isinstance(pair, list) and len(pair) == 2 and all(isinstance(part, str) for part in pair)
            for pair in pairs):
        raise ValueError("not a snapshot digest")
    return [tuple(pair) for pair in pairs]


def first_change(recorded, snapshot):
    """The first path under <snapshot>, sorted, whose token differs from the one the entries <recorded> hold, an
    entry added or removed included, or that <recorded> names twice, joined to <snapshot>; None when none does.
    OSError propagates."""
    paths = [path for path, _ in recorded]
    twice = sorted(path for path in set(paths) if paths.count(path) > 1)
    if twice:
        return os.path.join(snapshot, twice[0])
    before, now = dict(recorded), dict(snapshot_digest(snapshot))
    for path in sorted(set(before) | set(now)):
        if before.get(path) != now.get(path):
            return os.path.join(snapshot, path)
    return None


def plain_name(name):
    """Whether <name> holds no character str.splitlines breaks on and no control character."""
    return len(name.splitlines()) == 1 and not any(unicodedata.category(c) in ("Cc", "Zl", "Zp") for c in name)


def plain_entry(path):
    """os.lstat(<path>), or OSError when it is neither a regular file, a directory nor a symlink (a FIFO, a socket,
    a device), which is never opened."""
    found = os.lstat(path)
    if not (stat.S_ISREG(found.st_mode) or stat.S_ISDIR(found.st_mode) or stat.S_ISLNK(found.st_mode)):
        raise OSError(errno.EINVAL, "neither a file, a directory nor a symlink", path)
    return found


def regular_sha256(path, trailer):
    """The sha256 hex of the regular file <path>'s bytes then <trailer>, read in chunks, opened without following a
    symlink or blocking; OSError otherwise."""
    handle = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise OSError(errno.EINVAL, "not a regular file", path)
        digest = hashlib.sha256()
        while chunk := os.read(handle, 1 << 20):
            digest.update(chunk)
    finally:
        os.close(handle)
    digest.update(trailer)
    return digest.hexdigest()


def raise_error(error):
    raise error
