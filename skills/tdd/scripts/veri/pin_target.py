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
        for key, value in report_read(line, ["TEST_PATH", "TARGET_TEST", AGAINST_UNMODIFIED]).items():
            fields.setdefault(key, value)
    return fields


def choose(step_report, *missing_reports):
    """(target, from_red_missing): the verify-pin target, <step_report>'s TARGET_TEST, or, when it says
    AGAINST_UNMODIFIED: FAILS, the last <missing_reports> one saying PASSES, a bare one joined to that report's
    TEST_PATH, the target None when that report has no TARGET_TEST: or only a bare one with no TEST_PATH: (#5055),
    so revise's missing_pin stops instead of crashing; from_red_missing True only in that second case, the case a
    `missing` reroute added. ValueError, its message the reason, when the step's report FAILS and no red-missing
    report PASSES."""
    fields = _fields(step_report)
    from_red_missing = fields.get(AGAINST_UNMODIFIED, "").strip() == "FAILS"
    if from_red_missing:
        passing = [f for f in map(_fields, missing_reports) if f.get(AGAINST_UNMODIFIED, "").strip() == "PASSES"]
        if not passing:
            raise ValueError(f"pin-target: the step red report says {AGAINST_UNMODIFIED}: FAILS and"
                             f" no red-missing report says {AGAINST_UNMODIFIED}: PASSES")
        fields = passing[-1]
    found = fields.get("TARGET_TEST")
    if found is not None:
        found, test_path = found.strip(), fields.get("TEST_PATH")
        if "::" not in found and test_path is None:
            found = None
        else:
            from report import red_test_id
            found = red_test_id(test_path, found)
    return found, from_red_missing


def target(step_report, *missing_reports):
    """choose()'s target alone."""
    return choose(step_report, *missing_reports)[0]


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
        print("pin-target: no TARGET_TEST: line, or a bare one whose report has no TEST_PATH:", file=sys.stderr)
        return 2
    print(found)
    return 0


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
