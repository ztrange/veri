"""The comments comment.sh renders from the step's leaf reports, held back for the next comment the run posts."""
import os
import sys

from held_comments import hold
from report import report_values


def read_or_empty(path):
    try:
        with open(path) as f:
            return f.read()
    except FileNotFoundError:
        return ""


def with_note(body, note_file):
    if note_file:
        with open(note_file) as f:
            body += f"\n{f.read()}"
    return body


def read_report(path, keys):
    """{key: value} of each key's last `KEY: value` line; a key with none is absent."""
    text = read_or_empty(path)
    found = {key: report_values(text, key, occurrence="last", splitlines=True) for key in keys}
    return {key: value for key, value in found.items() if value is not None}


def missing_line(path, key):
    print(f"comment.sh: {path} has no {key}: line", file=sys.stderr)
    return 2


def missing_file(path):
    print(f"comment.sh: {path} is missing", file=sys.stderr)
    return 2


def load_report(path, keys, optional=()):
    if not os.path.exists(path):
        return None, missing_file(path)
    report = read_report(path, keys + optional)
    for key in keys:
        if key not in report:
            return None, missing_line(path, key)
    return report, 0


def post_red(issue, note_file=None):
    red_out = ".tdd/develop-red.out"
    report, code = load_report(red_out, ("TEST_PATH", "TARGET_TEST", "FAIL_OUTPUT", "PREDICTED_FAILURE"),
                               ("PREDICTION", "PREDICTION_NOTE"))
    if report is None:
        return code
    verdict = "prediction matched"
    prediction = report.get("PREDICTION", "").partition(" ")[0]
    if prediction[-1:] in (",", "."):
        prediction = prediction[:-1]
    if prediction == "DIVERGED":
        if "PREDICTION_NOTE" not in report:
            return missing_line(red_out, "PREDICTION_NOTE")
        verdict = f"prediction diverged\n\n{report['PREDICTION_NOTE']}"
    body = (f"### 🔴 Red\n\nTest: {report['TEST_PATH']} :: {report['TARGET_TEST']}\n\n"
            f"Failing output: {report['FAIL_OUTPUT']}\n\n"
            f"PREDICTED_FAILURE: {report['PREDICTED_FAILURE']}\n\n{verdict}\n")
    return hold("red", with_note(body, note_file))


def post_green(issue, note_file=None):
    green_out = ".tdd/develop-green.out"
    report, code = load_report(green_out, ("IMPL_PATH", "SUITE"))
    if report is None:
        return code
    body = f"### 🟢 Green\n\nImplementation: {report['IMPL_PATH']}\n\nSuite: {report['SUITE']}\n"
    return hold("green", with_note(body, note_file))


def post_refactor(issue, note_file=None):
    refactor_out = ".tdd/develop-refactor.out"
    if not os.path.exists(refactor_out):
        return missing_file(refactor_out)
    report = read_or_empty(refactor_out)
    transforms = report_values(report, "RESULT", splitlines=True)
    flagged = "".join(f"triangulation flagged: {flags}\n" for flags in report_values(report, "FLAGS", splitlines=True)
                      if flags.startswith(("overfit:", "overfit |")))
    if transforms == ["nothing left to tidy"]:
        content = "no refactor warranted\n"
    else:
        content = "".join(f"- {t}\n" for t in transforms)
    body = with_note(f"### 🛠️ Refactor\n\n{content}{flagged}", note_file)
    return hold("refactor", body)
