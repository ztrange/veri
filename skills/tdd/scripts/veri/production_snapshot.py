"""The production files a red leaf may not change: their contents before the leaf, and their restore."""
import os

from case_reader import is_test_path


def take(listed):
    """{path: bytes} of the files among `listed` (paths as bytes) that are not test files."""
    out = {}
    for raw in listed:
        path = os.fsdecode(raw)
        if raw and not is_test_path(path) and os.path.isfile(path):
            with open(path, "rb") as f:
                out[path] = f.read()
    return out


def restore(before):
    """Writes back each file of `before` that differs, yielding its path once written."""
    for path, content in sorted(before.items()):
        if os.path.isfile(path):
            with open(path, "rb") as f:
                if f.read() == content:
                    continue
        with open(path, "wb") as f:
            f.write(content)
        yield path
