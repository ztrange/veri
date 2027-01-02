"""info/exclude listing for install-links.sh."""
import os
import sys


def common_dir(answer, root):
    if answer.returncode != 0:
        print("install-links: not a git repository: " + root, file=sys.stderr)
        raise SystemExit(2)
    return answer.stdout.strip()


def list_entries(common, wanted, dropped=()):
    exclude = os.path.join(common, "info", "exclude")
    os.makedirs(os.path.dirname(exclude), exist_ok=True)
    with open(exclude, "a+") as out:
        out.seek(0)
        text = out.read()
        listed = text.splitlines()
        added = "".join(line + "\n" for line in wanted if line not in listed)
        kept = [line for line in listed if line not in dropped]
        if kept != listed:
            out.seek(0)
            out.truncate()
            body = "".join(line + "\n" for line in kept)
            if not added and not text.endswith("\n") and listed[-1] not in dropped:
                body = body[:-1]
            out.write(body)
        out.write(added)
