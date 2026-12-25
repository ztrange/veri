"""The production files a red leaf must leave as it found them: snapshot them, then put them back."""
import os

import git
from case_reader import is_test_path


class ProductionSnapshot:
    """The contents of the modified tracked files that are not test files."""

    def __init__(self):
        ran = git.git("ls-files", "-m", "-z", capture_output=True)
        self.contents = {}
        for raw in (ran.stdout or b"").split(b"\0") if ran.returncode == 0 else []:
            path = os.fsdecode(raw)
            if raw and not is_test_path(path) and os.path.isfile(path):
                with open(path, "rb") as f:
                    self.contents[path] = f.read()

    def restore(self):
        """Writes back each file that differs or is gone, yielding its path once written."""
        for path, content in sorted(self.contents.items()):
            if os.path.isfile(path):
                with open(path, "rb") as f:
                    if f.read() == content:
                        continue
            with open(path, "wb") as f:
                f.write(content)
            yield path
