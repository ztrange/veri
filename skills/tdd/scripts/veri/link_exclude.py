"""info/exclude listing for install-links.sh."""
import os
import sys


def common_dir(answer, root):
    if answer.returncode != 0:
        print("install-links: not a git repository: " + root, file=sys.stderr)
        raise SystemExit(2)
    return answer.stdout.strip()


def list_entries(common, wanted):
    with open(os.path.join(common, "info", "exclude"), "a") as out:
        out.write("".join(line + "\n" for line in wanted))
