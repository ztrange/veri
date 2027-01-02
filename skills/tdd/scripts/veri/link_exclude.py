"""info/exclude listing for install-links.sh."""
import sys


def common_dir(answer, root):
    if answer.returncode != 0:
        print("install-links: not a git repository: " + root, file=sys.stderr)
        raise SystemExit(2)
    return answer.stdout.strip()
