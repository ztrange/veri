"""In-process cases for veri/worktree_setup.py, the module worktree-setup.sh is a shim over."""
import builtins

import pytest

import worktree_setup


def test_6701_main_raises_the_permission_error_of_a_claude_md_that_cannot_be_read(tmp_path, monkeypatch):
    (tmp_path / "CLAUDE.md").write_text("# notes\n")
    monkeypatch.chdir(tmp_path)
    real_open = builtins.open

    def refusing_open(path, *args, **kwargs):
        if path == "CLAUDE.md":
            raise PermissionError(13, "Permission denied", path)
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", refusing_open)

    with pytest.raises(PermissionError):
        worktree_setup.main(["7"])
