"""worktree-setup.sh's computations, run in-process.

The setup command is `setup` of `[commands]` in veri.toml, else the CLAUDE.md `veri: setup:` line, nothing inferred;
a run reads both files at its recorded branch base.
"""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import subprocess
import sys

import detect_test_command as detect
import pinned_scripts
import run_dir

MARKER = b"veri: setup:"


USAGE = "usage: worktree-setup.sh <n>"


def main(argv):
    if len(argv) != 1:
        sys.stderr.write("usage: worktree-setup.sh <n>\n")
        return 2
    command = detect.toml_command(".", "setup")
    if command is None:
        text = detect.held_at_base(".", detect.CLAUDE_MD)
        if text is None:
            text = detect.read(detect.CLAUDE_MD) if os.path.isfile(detect.CLAUDE_MD) else b""
        declared = detect.declared_in_text(text, MARKER)
        if declared is None:
            return 3
        command = declared.decode()
    done = run_dir.issue_file(".", argv[0], "-setup-done")
    if os.path.exists(done) and open(done).read() == command:
        return 3
    code = subprocess.run(command, shell=True).returncode
    if code == 0:
        os.makedirs(".tdd", exist_ok=True)
        with open(done, "w") as marker:
            marker.write(command)
        pinned_scripts.hand_to_leaf_user(".")
        return 0
    sys.stderr.write(f"setup failed: {command} exit {code}\n")
    return 1


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
