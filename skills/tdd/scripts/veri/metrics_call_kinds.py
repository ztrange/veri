"""The sorting of a conductor's tool calls: the kind of each, and the exit status a command printed."""
import re
import shlex

INPUT_KEY = "input"
COMMAND_KEY = "command"
NAME_KEY = "name"

BASH_TOOL = "Bash"

NEXT = "next"
READ = "read"
OTHER = "other"


def printed_status(command, output):
    """None when `command` echoes no `$?`; else the code ending `output` when the echo ends `command`, or ""."""
    ECHOES_STATUS = r"\becho\s.*\$\?"
    if not re.search(ECHOES_STATUS, command or ""):
        return None
    code = re.search(ECHOES_STATUS + r"\"?$", command) and re.search(r"\d+$", output)
    return code[0] if code else ""


def only_reads(command):
    """Whether `command` runs only READING_COMMANDS and assignments, joined by JOINERS, redirected by REDIRECTS."""
    PUNCTUATION = "();<>|&\n"
    if "`" in command or "$(" in command:
        return False
    lexer = shlex.shlex(command, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t", True, ""
    try:
        words = list(lexer)
    except ValueError:
        return False
    return words_only_read(words, PUNCTUATION)


def words_only_read(words, punctuation):
    """only_reads over a command's lexed `words`, `punctuation` being the characters its operators are made of."""
    READING_COMMANDS = {"cat", "head", "tail", "sed", "grep", "ls", "wc", "cut", "cd", "echo", "printf"}
    JOINERS = {"", "|", ";", "&&", "||"}
    REDIRECTS = {">": "/dev/null", ">&": r"\d"}
    name, target, previous = None, None, ""
    for word in words:
        if target:
            if not re.fullmatch(target, word):
                return False
            target = None
            continue
        elif word in REDIRECTS:
            target = REDIRECTS[word]
            continue
        elif not word.strip(punctuation):
            if word.replace("\n", "") not in JOINERS:
                return False
            name = None
        elif not may_follow(name, previous, word, READING_COMMANDS):
            return False
        elif name is None and word in READING_COMMANDS:
            name = word
        previous = previous if word == "--" or word.isdigit() else word
    return True


def may_follow(name, previous, word, reading_commands):
    """Whether only_reads accepts `word`, after `previous`, in the command named `name`, None while none is read."""
    if name is None:
        return word in reading_commands or bool(re.match(r"[A-Za-z_]\w*=", word))
    SED_WRITES = r"\bw |\dw|^/[^/]*/w|(?:^|[;$\d/{!\n] ?)s(\W)(?:(?!\1).)*\1(?:(?!\1).)*\1[a-z]*w"
    script = re.match(r"-|sed$", previous) and re.search(SED_WRITES, word)
    return not (name == "sed" and (re.match(r"-[nErsuz]*i|--in-place", word) or script))


def runs_only_veri_scripts(command):
    """Whether `command` runs a veri script and, beside those, only what picks no command of its own."""
    QUOTED = r"'[^']*'|\"(?:\\.|[^\"\\])*\""
    JOINED = r"\s*(?:;|&&|(?<!>)&(?!>)|\|\|?|\n)\s*"
    SCRIPTS_DIR = r"(?:\S*veri-snapshot-[^/\s]*/scripts|\"?\$S|\"\$S\"|\$\{S\})"
    VERI_SCRIPT = rf"(?:\w+=(?:{QUOTED}|[^\s\"'])*\s+)*{SCRIPTS_DIR}/[\w-]+\.sh(?![\w.~-])"
    BESIDE_VERI_SCRIPT = rf"(?:cd|echo)(?:\s.*)?|\w+=(?:{QUOTED}|[^\s\"'])*"
    joined = re.sub(r"(?<!\\)\\\n", "", command)
    COMMENT = r"(?<![^\s;|&])#.*"
    bare = re.sub(rf"\\.|{QUOTED}|{COMMENT}", lambda found: re.sub("[;|&\n]", "_", found[0]), joined).rstrip(";\n")
    parts = re.split(JOINED, bare)
    beside = [part for part in parts if not re.match(VERI_SCRIPT, part)]
    substituted = [{NAME_KEY: BASH_TOOL, INPUT_KEY: {COMMAND_KEY: inner}}
                   for inner in re.findall(r"\$\(([^()]*)\)", command)]
    runs_nothing = "`" not in command and len(re.findall(r"[$<>]\(", command)) == len(substituted) and all(
        call_kind(inner) == NEXT for inner in substituted) and all(
        re.fullmatch(BESIDE_VERI_SCRIPT, part) and only_reads(part) for part in beside)
    return runs_nothing and len(beside) < len(parts)


def call_kind(block):
    """`next`, `read` or `other`: the kind a turn making only calls like this one is of."""
    READING_TOOLS = {"Read", "Grep", "Glob"}
    if block.get(NAME_KEY) == BASH_TOOL:
        command = (block.get(INPUT_KEY) or {}).get(COMMAND_KEY) or ""
        if only_reads(command):
            return READ
        return NEXT if runs_only_veri_scripts(command) else OTHER
    return READ if block.get(NAME_KEY) in READING_TOOLS else OTHER
