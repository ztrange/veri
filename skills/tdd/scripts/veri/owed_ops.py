"""owed-ops.sh's work, run in-process: replays the operations a cloud session recorded owed."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

USAGE = "usage: owed-ops.sh drain\n"


def main(argv):
    if argv != ["drain"]:
        sys.stderr.write(USAGE)
        return 2
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
