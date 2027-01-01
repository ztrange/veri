"""script-help.sh's lookup, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import pathlib
import re
import sys

USAGE = "usage: script-help.sh <name> [--full]"
CODE_SPAN = re.compile(r"`[^`]*`")
NUMBER = r"(?<!\w)[0-3](?!\w|\.\d)"
EXIT_WORD = r"[Ee]xit"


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
    if re.search(NUMBER, CODE_SPAN.sub(" ", sentence)):
        return True
    return bool("non-zero" in sentence or re.search(EXIT_WORD, sentence) and re.search(NUMBER, sentence))


def candidate_sentences(entry_text):
    masked = CODE_SPAN.sub(lambda span: "`" * len(span[0]), entry_text)
    gaps = [gap.span() for gap in re.finditer(r"(?:(?<=\.)|(?<=\.\*)|(?<=\.\*\*))\s+", masked)
            if not masked[gap.end():gap.end() + 1].islower()]
    starts = [0, *(end for _, end in gaps)]
    ends = [*(start for start, _ in gaps), len(entry_text)]
    first, *later = [entry_text[start:end] for start, end in zip(starts, ends, strict=True)]
    return [first, *filter(states_exit_code, later)]


def main(argv):
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    entry_text = entry_for(argv[0])
    if entry_text is None:
        return 3
    short_limit = 3000
    sentences = dict(enumerate(candidate_sentences(entry_text)))
    exit_word_last = sorted(sentences.items(), key=lambda item: bool(re.search(EXIT_WORD, item[1])))
    last = {code: index for index, sentence in exit_word_last
            for code in re.findall(
                NUMBER, sentence if re.search(EXIT_WORD, sentence) else CODE_SPAN.sub(" ", sentence))}
    droppable = [index for index in sentences if index not in {0, *last.values()}]
    closing = f"Whole entry: script-help.sh {argv[0]} --full"
    short = "\n".join(sentences.values()) + "\n" + closing
    if len(short) >= short_limit:
        short = "\n".join(sentences.values()) + "\nText left out. " + closing
    while len(short) >= short_limit and droppable:
        del sentences[droppable.pop(0)]
        short = "\n".join(sentences.values()) + "\nText left out. " + closing
    print(entry_text if "--full" in argv or len(entry_text) < len(short) else short)
    if argv[0] == "seam-settle.sh":
        import seam_contract
        print("\n" + seam_contract.table(), end="")
    return 0



if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
