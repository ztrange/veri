"""surround-mutants.sh's mutant table run, in-process: every `MUTANT:` row of the reports through mutation-probe.sh."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import os
import re
import subprocess
import sys

import entry
import paths
import tunables

USAGE = "usage: surround-mutants.sh <report-file>… -- <command…>"
MUTANT = re.compile(r"^MUTANT:[ \t]*(.*?)[ \t\r]*$((?:\n(?![ \t\r]*$)(?![A-Z][A-Za-z_]*:).*)*)", re.MULTILINE)
SURVIVED = "survived"
RESULTS = {0: "red", 1: SURVIVED}
UNAPPLIED = "unapplied"


def rows(text):
    """The (file, old, new) of every `MUTANT: <file> | <old> | <new>` line of a report's text; a line without three
    non-empty fields is kept as its text."""
    found = []
    for head, rest in MUTANT.findall(text):
        line = (head + rest).replace("\r", "")
        fields = tuple(field.strip() for field in line.split(" | "))
        if len(fields) != 3 or not all(fields):
            found.append(line)
        else:
            found.append(fields)
    return found


def refuse(message):
    entry.write(sys.stderr, f"surround-mutants: {message}", before=False, after=False)
    return 2


def as_in_file(row):
    """The row with every `\\|` of <old> and <new> read as `|`, unless <file> holds <old> as written and a `\\|`."""
    file, old, new = row
    escaped = r"\|"
    try:
        with open(file, "rb") as handle:
            held = handle.read()
    except OSError:
        return row
    if old.encode() in held and escaped.encode() in held:
        return row
    return file, old.replace(escaped, "|"), new.replace(escaped, "|")


def unapplicable(row):
    file, old, _ = row
    try:
        with open(file, "rb") as handle:
            return handle.read().count(old.encode()) != 1
    except OSError:
        return False


def probe(row, command):
    """'red', 'survived' or 'no-answer': mutation-probe.sh's answer for one row, its stderr relayed."""
    ran = subprocess.run([os.path.join(paths.scripts_of(__file__), "mutation-probe.sh"), *row, "--", *command],
                         stdin=subprocess.DEVNULL, capture_output=True)
    if ran.returncode not in RESULTS and ran.stderr:
        entry.write(sys.stderr, ran.stderr.decode("utf-8", "replace").rstrip("\n"), before=False, after=False)
    return RESULTS.get(ran.returncode, "no-answer")


def table_of(reports):
    """The reports' rows, each once; None, the refusal written, when a report cannot be read."""
    table = []
    for report in reports:
        try:
            with open(report, "rb") as handle:
                table += rows(handle.read().decode("utf-8", "replace"))
        except OSError as error:
            refuse(f"cannot read the report {report}: {error.strerror}")
            return None
    return list(dict.fromkeys(table))


def verdicts(table, command):
    """Each row's verdict, in order, each printed as it is reached."""
    results = []
    for row in table:
        if isinstance(row, str):
            refuse(f"a MUTANT: line needs three non-empty fields, <file> | <old> | <new>: MUTANT: {row}")
            shown, result = row, UNAPPLIED
        else:
            read = as_in_file(row)
            shown, result = " | ".join(row), UNAPPLIED if unapplicable(read) else probe(read, command)
        results.append(result)
        entry.write(sys.stdout, f"{shown} {result}", before=False, after=False)
    return results


def short(results, owed):
    """Whether fewer than <owed> of the rows were applied, the `short <k> of <N>` line then printed."""
    applied = sum(result != UNAPPLIED for result in results)
    if applied >= owed:
        return False
    entry.write(sys.stdout, f"short {applied} of {owed}", before=False, after=False)
    return True


def exit_code(results, owed):
    """2 no answer, 1 a row survived or fewer than <owed> applied, else 0."""
    if "no-answer" in results or (results and all(result == UNAPPLIED for result in results)):
        return 2
    return 1 if SURVIVED in results or short(results, owed) else 0


def main(argv):
    split = argv.index("--") if "--" in argv else len(argv)
    reports, command = argv[:split], argv[split + 1:]
    if not reports or not command:
        entry.write(sys.stderr, USAGE, before=False, after=False)
        return 2
    owed, bad = tunables.resolve("VERI_SURROUND_MUTANTS")
    if bad:
        return refuse(f"VERI_SURROUND_MUTANTS must be {bad[1]}, got '{bad[0]}'")
    table = table_of(reports)
    if table is None:
        return 2
    return exit_code(verdicts(table, command), owed)


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
