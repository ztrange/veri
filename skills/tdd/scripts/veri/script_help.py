"""script-help.sh's lookup, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import pathlib
import re
import sys

USAGE = "usage: script-help.sh <name>"


def entry_for(name):
    catalogue = pathlib.Path(__file__).resolve().parents[2] / "SCRIPTS.md"
    lines = catalogue.read_text().splitlines(keepends=True)
    prefix = f"- `$S/{name}"
    start = next((i for i, line in enumerate(lines)
                  if line.startswith(prefix) and line[len(prefix):][:1] in (" ", "`")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i][:1] != " "), len(lines))
    return "".join(lines[start:end]).rstrip("\n")


def states_exit_code(sentence):
    number = r"(?<!\w)[0-3](?!\w|\.\d)"
    if re.search(number, re.sub(r"`[^`]*`", " ", sentence)):
        return True
    return bool(re.search(r"[Ee]xit", sentence) and re.search(f"{number}|non-zero", sentence))


def short_form(entry_text):
    first, *later = re.split(r"(?:(?<=\.)|(?<=\.\*)|(?<=\.\*\*))\s+", entry_text)
    return " ".join([first, *filter(states_exit_code, later)])


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    entry_text = entry_for(argv[0])
    if entry_text is None:
        return 3
    short = f"{short_form(entry_text)}\nWhole entry: script-help.sh {argv[0]} --full"
    print(entry_text if "--full" in argv or len(entry_text) < len(short) else short)
    if argv[0] == "seam-settle.sh":
        import seam_contract
        print("\n" + seam_contract.table(), end="")
    return 0



if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
