"""A gh command line redacted, the files it hands gh included, for github.bounded."""
import os
import shutil
import tempfile

from redaction import redact

# The ways a gh command line names a file whose contents gh sends: an option and its value (`--input f`), a long
# option glued with `=` (`--input=f`), and a typed field read from a file (`-F body=@f`, `-Fbody=@f`, `--field body=@f`,
# `--field=body=@f`).
_FILE_OPTIONS = ("--input", "--body-file")
_FIELD_OPTIONS = ("-F", "--field")


def redacted_argv(argv, cleanup):
    """<argv>, a gh command line, with every argument redacted, and every file it hands gh whose contents hold
    something to redact replaced by a redacted copy in a private directory removed when <cleanup> closes; the files
    themselves are left as they were."""
    copies = _Copies(cleanup)
    out = []
    for flag, arg in zip([None] + list(argv), argv, strict=False):
        if flag in _FILE_OPTIONS:
            out.append(copies.of(arg) or redact(arg))
            continue
        head, path = _named_file(arg, typed=flag in _FIELD_OPTIONS)
        copy = copies.of(path) if path is not None else None
        out.append(redact(head) + copy if copy else redact(arg))
    return out


def _named_file(arg, typed):
    """(what precedes the file, the file) a single argument names, or (arg, None)."""
    for option in _FILE_OPTIONS:
        if arg.startswith(option + "="):
            return option + "=", arg[len(option) + 1:]
    for option in ("-F", "--field="):
        if arg.startswith(option) and "=@" in arg[len(option):]:
            field, _, path = arg[len(option):].partition("=@")
            return option + field + "=@", path
    if typed and "=@" in arg:
        field, _, path = arg.partition("=@")
        return field + "=@", path
    return arg, None


class _Copies:
    """Redacted copies of files, in one directory of their own (mode 0700, made by mkdtemp), removed with it."""

    def __init__(self, cleanup):
        self.cleanup, self.directory = cleanup, None

    def of(self, path):
        """A redacted copy of <path>, or None when it is not a file or holds nothing to redact."""
        if path == "-" or not os.path.isfile(path):
            return None
        with open(path, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
        redacted = redact(text)
        if redacted == text:
            return None
        if self.directory is None:
            self.directory = tempfile.mkdtemp(prefix="veri-redacted-")
            self.cleanup.callback(shutil.rmtree, self.directory, True)
        copy = os.path.join(self.directory, "%d-%s" % (len(os.listdir(self.directory)), os.path.basename(path)))
        with open(copy, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(redacted)
        return copy
