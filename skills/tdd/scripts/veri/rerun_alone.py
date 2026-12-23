"""rerun-alone.sh's rerun of the test targets a red run names, each alone."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import glob
import os
import re
import subprocess
import sys

import event

USAGE = "usage: rerun-alone.sh <alone-cmd> <red-output-file>"


def named_targets(text):
    """The test targets a red run's output names, in order, each once: its `FAILED `/`ERROR ` pytest node ids, its
    `FAIL ` lines' `*.test.<ext>` and `*.spec.<ext>` files and its numbered Playwright failures' files, else its
    `*.test.<ext>` names, else its bare `test_*.py` lines. Its `✓` and `PASS ` lines name none."""
    text = re.sub(r"^\s*(?:✓|PASS\s).*", "", text, flags=re.M)
    targets = (re.findall(r"^(?:FAILED|ERROR) (\S+?\.py::.+?)(?: - .*)?$", text, re.M)
               + re.findall(r"^\s*FAIL\s+([\w./-]+\.(?:test|spec)\.\w+)", text, re.M)
               +re.findall(r"^\s*\d+\) (?:\[[^\]]+\] › )?([\w./-]+):\d+:\d+", text, re.M)
               or re.findall(r"[\w./-]+\.test\.\w+", text)
               or re.findall(r"^[\w./-]*test_\w+\.py$", text, re.M))
    targets = [t.partition("::")[0] if re.search(r"\s", t) else t for t in targets]
    return list(dict.fromkeys(targets))


def resolved_targets(target):
    path, separator, case = target.partition("::")
    if os.path.exists(path):
        return [target]
    matches = glob.glob(os.path.join("**", path), recursive=True)
    found = [match for match in matches if "node_modules" not in match.split("/")]
    return [match + separator + case for match in found or [path]]


def rerun(alone_cmd, red_file):
    """Rerun each test target the red output at `red_file` names alone, through `alone_cmd`.

    Answers 0 after appending a suite-flake event when every target passes alone, 1 when
    none is named or one stays red, 2 when a red one's output says "no runner owns", else
    the event append's own nonzero code. Each target's output is passed on to stdout and
    stderr once its run ends; this function prints nothing of its own.
    Raises OSError when `red_file` cannot be opened.
    """
    with open(red_file, errors="replace") as red:
        text = red.read()
    targets = named_targets(text)
    if not targets:
        return 1
    cmd = alone_cmd if '"$1"' in alone_cmd else alone_cmd + ' "$1"'
    still_red = []
    for resolved in [r for target in targets for r in resolved_targets(target)]:
        alone = subprocess.run(["sh", "-c", cmd, "sh", resolved], capture_output=True)
        sys.stdout.buffer.write(alone.stdout)
        sys.stderr.buffer.write(alone.stderr)
        if alone.returncode:
            still_red.append(alone.stdout + alone.stderr)
    if any(b"no runner owns" in output for output in still_red):
        return 2
    if still_red:
        return 1
    return event.append_at(event.RunPlace("", {}), "suite-flake", ["files=" + ",".join(targets)])


def main(argv):
    if not argv:
        sys.stderr.write("usage: rerun-alone.sh <alone-cmd> <red-output-file>\n")
        return 2
    return rerun(argv[0], argv[1])


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
