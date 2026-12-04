"""pin-target.sh, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

USAGE = "usage: pin-target.sh <step-red-report> [<red-missing-report>…]"
AGAINST_UNMODIFIED = "AGAINST_UNMODIFIED"


def _fields(path):
    from leaf_log import last_result_text
    from report import report_read
    text = open(path, encoding="utf-8").read()
    last = last_result_text(text.splitlines())
    if last is not None:
        text = last
    fields = {}
    for line in text.splitlines():
        for key, value in report_read(line, ["TARGET_TEST", AGAINST_UNMODIFIED]).items():
            fields.setdefault(key, value)
    return fields


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    fields = _fields(argv[0])
    if fields.get(AGAINST_UNMODIFIED, "").strip() == "FAILS":
        passing = [f for f in map(_fields, argv[1:]) if f.get(AGAINST_UNMODIFIED, "").strip() == "PASSES"]
        if not passing:
            print(f"pin-target: the step red report says {AGAINST_UNMODIFIED}: FAILS and"
                  f" no red-missing report says {AGAINST_UNMODIFIED}: PASSES", file=sys.stderr)
            return 2
        fields = passing[-1]
    target = fields.get("TARGET_TEST")
    if target is not None:
        print(target.strip())
        return 0
    return 2


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
