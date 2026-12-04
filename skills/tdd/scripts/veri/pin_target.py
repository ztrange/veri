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


def target(step_report, *missing_reports):
    """The verify-pin target: <step_report>'s TARGET_TEST, or, when it says AGAINST_UNMODIFIED: FAILS, the last
    <missing_reports> one saying PASSES; None when that report has none. ValueError, its message the reason, when the
    step's report FAILS and no red-missing report PASSES."""
    fields = _fields(step_report)
    if fields.get(AGAINST_UNMODIFIED, "").strip() == "FAILS":
        passing = [f for f in map(_fields, missing_reports) if f.get(AGAINST_UNMODIFIED, "").strip() == "PASSES"]
        if not passing:
            raise ValueError(f"pin-target: the step red report says {AGAINST_UNMODIFIED}: FAILS and"
                             f" no red-missing report says {AGAINST_UNMODIFIED}: PASSES")
        fields = passing[-1]
    found = fields.get("TARGET_TEST")
    return None if found is None else found.strip()


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        found = target(*argv)
    except ValueError as why:
        print(why, file=sys.stderr)
        return 2
    if found is None:
        return 2
    print(found)
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
