"""deny-ask-user.sh's logic, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

import entry

USAGE = "usage: deny-ask-user.sh < <PreToolUse hook payload>"
REASON = ("AskUserQuestion is forbidden here (P21): put the decision as plain text, "
          "or in a question session when start_session exists.")


def main(argv):
    sys.stderr.write(REASON + "\n")
    return 2


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
