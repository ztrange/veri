"""pin-target.sh, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import sys

USAGE = "usage: pin-target.sh <step-red-report>"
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


def target(step_report):
    """The verify-pin target, <step_report>'s TARGET_TEST, a bare one joined to its TEST_PATH; None when the report
    has no TARGET_TEST: or only a bare one with no TEST_PATH: (#5055). ValueError, its message the reason, when the
    report says AGAINST_UNMODIFIED: FAILS."""
    fields = _fields(step_report)
    if fields.get(AGAINST_UNMODIFIED, "").strip() == "FAILS":
        raise ValueError(f"pin-target: the step red report says {AGAINST_UNMODIFIED}: FAILS")
    found = fields.get("TARGET_TEST")
    if found is not None:
        found, test_path = found.strip(), fields.get("TEST_PATH")
        if "::" not in found and test_path is None:
            found = None
        else:
            from report import red_test_id
            found = red_test_id(test_path, found)
    return found


def main(argv):
    if len(argv) != 1:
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
