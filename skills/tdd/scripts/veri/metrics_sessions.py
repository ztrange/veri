"""The report's session reading: the conductor's log, its sessions and what they cost."""
import contextlib
import datetime
import json
import os
import re
import shlex

import run_pins
from metrics_pricing import usage_dollars
from prices import PRICES, family

COST_KEY = "total_cost_usd"
OUTPUT_KEY = "output_tokens"
NUM_TURNS_KEY = "num_turns"
SESSION_ID_KEY = "session_id"
TURNS_OF_KEY = "turns_of"
TYPE_KEY = "type"
PRICED_KEY = "priced"
OPEN_KEY = "open"
ID_KEY = "id"
FAMILIES_KEY = "families"
USAGE_KEY = "usage"
TURNS_KEY = "turns"
MESSAGE_KEY = "message"
CONTEXTS_KEY = "contexts"
INPUT_KEY = "input"
COMMAND_KEY = "command"
CONTENT_KEY = "content"
NAME_KEY = "name"
EXITED_3_KEY = "exited_3"
FAILED_KEY = "failed"

BASH_TOOL = "Bash"

DOLLARS = "$"
DOLLAR_FIGURE = "$%.2f"
UNPRICED = "unpriced"


COMMENT_FAMILIES = [
    ("✅ Step done", "✅ Step done"),
    ("✅ Done", "✅ Done"),
    ("🔴 Red", "🔴 Red|🔎 verify-red"),
    ("🟢 Green", "🟢 Green"),
    ("🛠️ Refactor", "🛠️ Refactor"),
    ("🔎 verify-green", "🔎 verify-green(?! \\(revised\\))"),
    ("🔎 verify-refactor", "🔎 verify-refactor(?! \\(revised\\))"),
    ("🔎 verify-<phase> (revised)", "🔎 verify-[\\w-]+ \\(revised\\)"),
    ("🗺️ Plan", "🗺️ Plan"),
    ("🗺️ verify-plan", "🗺️ verify-plan"),
    ("▶️ Resuming", "▶️ Resuming"),
    ("⛔ Bailed", "⛔ Bailed"),
    ("⏹️ Stopped", "⏹️ Stopped"),
]

FAMILIES_TOTAL = "Total"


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
        call_kind(inner) == "next" for inner in substituted) and all(
        re.fullmatch(BESIDE_VERI_SCRIPT, part) and only_reads(part) for part in beside)
    return runs_nothing and len(beside) < len(parts)


def call_kind(block):
    """`next`, `read` or `other`: the kind a turn making only calls like this one is of."""
    READING_TOOLS = {"Read", "Grep", "Glob"}
    if block.get(NAME_KEY) == BASH_TOOL:
        command = (block.get(INPUT_KEY) or {}).get(COMMAND_KEY) or ""
        if only_reads(command):
            return "read"
        return "next" if runs_only_veri_scripts(command) else "other"
    return "read" if block.get(NAME_KEY) in READING_TOOLS else "other"


class TurnRows(list):
    estimated = False

    def __init__(self):
        super().__init__()
        self.session_contexts = []
        self.turns = []         # [epoch seconds or None, output tokens, dollars or None] per turn, for by_phase
        self.unseen = set()
        self.calls = {}         # position in turns -> the kind of each of that turn's tool calls, for by_kind
        self.not_next = set()
        self.families = {name: [0, 0, 0.0] for name in [n for n, _ in COMMENT_FAMILIES] + [FAMILIES_TOTAL]}


def main_checkout_file(path, name):
    found = os.path.join(os.path.dirname(path), name)
    if not os.path.exists(found):
        found = os.path.join(os.path.dirname(path), "..", "..", "..", name)
    return found


def count_families(turn_rows, open_turn_rows, result_output):
    for names, model_family, own_tokens in open_turn_rows:
        output_tokens = own_tokens if result_output is None else result_output // len(open_turn_rows)
        for name in names + ([FAMILIES_TOTAL] if names else []):
            turn_rows.families[name][0] += 1
            turn_rows.families[name][1] += output_tokens
            if model_family:
                turn_rows.families[name][2] += output_tokens * PRICES[model_family]["output"] / 1e6
    open_turn_rows.clear()


def start_session(opened):
    opened.update(rows=[], turns=0, cost=0.0, priced=True, contexts=[], turns_of=[], families=[], answered=False,
                  exited_3=set(), **{FAILED_KEY: False})


def result_session(record, sessions, shown_turns):
    """(the session a `result` record closes, the record with this session's own cost). A wake of the last of
    `sessions` takes that one out of the list and into the session returned."""
    counted_turns = record.get(NUM_TURNS_KEY)
    # a session's turns: the more of those its result counts and those the log shows, so no
    # turn by_phase attributes is missing from the per-run count
    turns = max(counted_turns, shown_turns) if isinstance(counted_turns, int) else shown_turns
    session = record if turns == counted_turns else dict(record, num_turns=turns)
    woken = record.get(SESSION_ID_KEY)
    if woken is not None and sessions and sessions[-1].get(SESSION_ID_KEY) == woken:
        # a wake of the same session (#4599): its total is cumulative, its turns its own
        earlier = sessions.pop()
        session = dict(session, num_turns=turns + (earlier.get(NUM_TURNS_KEY) or 0))
        if isinstance(record.get(COST_KEY), (int, float)) and \
                isinstance(earlier.get(COST_KEY), (int, float)):
            record = {**record, COST_KEY: record[COST_KEY] - earlier[COST_KEY]}
    return session, record


def share_session_cost(turn_rows, opened, total):
    open_rows = opened["rows"]
    if open_rows and opened[PRICED_KEY] and total is not None:
        share = (total - sum(base for _, base in open_rows)) / len(open_rows)
        running, shown = 0.0, 0
        for position, base in open_rows:
            running += base + share
            cents = round(running * 100) - shown
            shown += cents
            turn_rows[position][1] = DOLLAR_FIGURE % (cents / 100)
        turn_rows.estimated = True


def content_blocks(record, block_type):
    return [block for block in (record.get(MESSAGE_KEY) or {}).get(CONTENT_KEY) or []
            if isinstance(block, dict) and block.get(TYPE_KEY) == block_type]


class ConductorLog:
    """The sessions a conductor's stream log has closed so far, its turns as `TurnRows`, the session it is in, and
    the message ids it has seen with their families."""

    def __init__(self):
        self.sessions, self.turn_rows, self.opened, self.seen_ids = [], TurnRows(), {}, {}
        self.calls, self.commands = {}, {}
        start_session(self.opened)

    def take_line(self, text):
        with contextlib.suppress(ValueError):
            record = json.loads(text)
            if isinstance(record, dict):
                self.take_record(record)

    def take_record(self, record):
        if record.get(TYPE_KEY) == "system" and record.get("subtype") == "init":
            self.close_unended()
        elif record.get(TYPE_KEY) == "result":
            self.take_result(record)
        elif record.get(TYPE_KEY) == "assistant":
            self.take_assistant(record)
        elif record.get(TYPE_KEY) == "user":
            self.take_user(record)

    def close_unended(self):
        opened, turn_rows = self.opened, self.turn_rows
        count_families(turn_rows, opened[FAMILIES_KEY], None)
        turn_rows.turns += [[at, own, dollars if opened[PRICED_KEY] else None]
                            for at, own, dollars, _base in opened[TURNS_OF_KEY]]
        if opened[TURNS_KEY]:
            self.sessions.append({COST_KEY: opened["cost"] if opened[PRICED_KEY] else None,
                                  NUM_TURNS_KEY: opened[TURNS_KEY], OPEN_KEY: True,
                                  SESSION_ID_KEY: opened[SESSION_ID_KEY]})
        self.end_session()

    def take_result(self, record):
        opened, turn_rows = self.opened, self.turn_rows
        session, record = result_session(record, self.sessions, len(opened[TURNS_OF_KEY]))
        self.sessions.append(session)
        count_families(turn_rows, opened[FAMILIES_KEY], (record.get(USAGE_KEY) or {}).get(OUTPUT_KEY))
        share_session_cost(turn_rows, opened, record.get(COST_KEY))
        first_unseen = len(turn_rows.turns) + len(opened[TURNS_OF_KEY])
        turn_rows.turns += closed_turns(opened[TURNS_OF_KEY], record, opened[PRICED_KEY])
        turn_rows.unseen.update(range(first_unseen, len(turn_rows.turns)))
        self.end_session()
        self.seen_ids = {key: kept for key, kept in self.seen_ids.items() if kept}

    def end_session(self):
        if self.opened[CONTEXTS_KEY]:
            self.turn_rows.session_contexts.append(self.opened[CONTEXTS_KEY])
        start_session(self.opened)

    def take_assistant(self, record):
        message = record.get(MESSAGE_KEY) or {}
        used = content_blocks(record, "tool_use")
        if message.get(ID_KEY) not in self.calls:
            self.opened["results_over"] = True
        exited_3, called = self.calls.setdefault(message.get(ID_KEY), (self.opened[EXITED_3_KEY], []))
        for block in used:
            command = self.commands[block.get(ID_KEY)] = (block.get(INPUT_KEY) or {}).get(COMMAND_KEY)
            called.append("wait" if command in exited_3 else call_kind(block))
        calls = json.dumps([block.get(INPUT_KEY) for block in used], ensure_ascii=False)
        names = [name for name, pattern in COMMENT_FAMILIES if re.search(pattern, calls)]
        if message.get(ID_KEY) is not None:
            if repeated_message(names, self.seen_ids.get(message[ID_KEY]), self.turn_rows, self.opened[FAMILIES_KEY]):
                return
            self.seen_ids[message[ID_KEY]] = names
        self.add_turn(record, names, called)

    def next_position(self):
        return len(self.turn_rows.turns) + len(self.opened[TURNS_OF_KEY])

    def take_user(self, record):
        TOOL_USE_ID_KEY = "tool_use_id"
        results = content_blocks(record, "tool_result")
        if results:
            self.opened["answered"] = True
            if self.opened.pop("results_over", False):
                self.opened[EXITED_3_KEY], self.opened[FAILED_KEY] = set(), False
            self.opened[EXITED_3_KEY] |= {self.commands.get(block.get(TOOL_USE_ID_KEY)) for block in results
                                        if (block.get("is_error")
                                            and str(block.get(CONTENT_KEY)).split("\n")[0] == "Exit code 3")
                                        or printed_status(self.commands.get(block.get(TOOL_USE_ID_KEY)),
                                                          str(block.get(CONTENT_KEY))) == "3"}
        if any(block.get("is_error")
               or printed_status(self.commands.get(block.get(TOOL_USE_ID_KEY)),
                                 str(block.get(CONTENT_KEY))) not in (None, "0")
               for block in results):
            self.opened[FAILED_KEY] = True

    def add_turn(self, record, names, called):
        CONTEXT_KEYS = ["input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"]
        opened, turn_rows = self.opened, self.turn_rows
        message = record.get(MESSAGE_KEY) or {}
        usage = message.get(USAGE_KEY) or {}
        turn_rows.calls[self.next_position()] = called
        if opened[FAILED_KEY] or not opened["answered"]:
            turn_rows.not_next.add(self.next_position())
        opened[TURNS_KEY] += 1
        opened[SESSION_ID_KEY] = record.get(SESSION_ID_KEY)
        model_name = message.get("model") or ""
        model_family = family(model_name)
        opened[FAMILIES_KEY].append((names, model_family, usage.get(OUTPUT_KEY) or 0))
        context = sum((usage.get(key) or 0) for key in CONTEXT_KEYS)
        opened[CONTEXTS_KEY].append(context)
        own_output = usage.get(OUTPUT_KEY) or 0
        if model_family is None:
            opened[TURNS_OF_KEY].append([moment(record.get("timestamp")), own_output, None, None])
            opened[PRICED_KEY] = False
            turn_rows.append([str(len(turn_rows) + 1), UNPRICED, str(context)])
            return
        prices = PRICES[model_family]
        output_dollars = (usage.get(OUTPUT_KEY) or 0) * prices["output"] / 1e6
        turn_dollars = usage_dollars(usage, prices)
        opened["cost"] += turn_dollars
        base_dollars = turn_dollars - output_dollars
        opened[TURNS_OF_KEY].append([moment(record.get("timestamp")), own_output, turn_dollars, base_dollars])
        opened["rows"].append((len(turn_rows), base_dollars))
        turn_rows.append([str(len(turn_rows) + 1), DOLLAR_FIGURE % base_dollars, str(context)])


def repeated_message(names, earlier, turn_rows, open_family_rows):
    """Whether a record of a message already seen, `earlier` its families, is no turn of its own; the families it
    adds to that message are recorded."""
    flushed = not any(row[0] is earlier for row in open_family_rows)
    if earlier is None or (names and flushed and (not set(names) & set(earlier) or set(names) == set(earlier))):
        return False
    added = [n for n in names if n not in earlier]
    earlier.extend(added)
    if flushed:
        count_families(turn_rows, [(added, None, 0)], None)
    return True


def conductor_sessions(issue, path):
    """The conductor's sessions read off its stream log, and its turns as `TurnRows`. A session ends at its `result`
    record; one a `system` `init` record or the log's end finds without one (killed, or still going) is kept as an
    open session priced from its own turns' usage."""
    log = ConductorLog()
    with contextlib.suppress(OSError):
        with open(main_checkout_file(path, "conductor-%s.log" % issue)) as stream_log:
            for text in stream_log:
                log.take_line(text)
        log.close_unended()
    return log.sessions, log.turn_rows


def unmatched_sessions(sessions, lines):
    """The `sessions` no conductor `usage` line accounts for: each line matches at most one session of its cost."""
    unclaimed = [line[COST_KEY] for line in lines]
    unmatched = []
    for session in sessions:
        if not session.get(OPEN_KEY) and session.get(COST_KEY) in unclaimed:
            unclaimed.remove(session[COST_KEY])
        else:
            unmatched.append(session)
    return unmatched


def moment(stamp):
    """An ISO `timestamp` as epoch seconds, a zoneless one read as UTC; None when it is missing or unreadable."""
    try:
        at = datetime.datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return None
    return (at if at.tzinfo else at.replace(tzinfo=datetime.timezone.utc)).timestamp()


def closed_turns(seen, result, priced):
    """[at, output tokens, dollars] per turn of a session its `result` record closes: `seen` holds each turn the log
    showed as [at, own output tokens, dollars, non-output dollars]. A turn's output is the result's output split evenly,
    the last turn taking the remainder (its own when the result carries none) and its dollars its non-output usage plus
    an even share of the rest of the result's cost, None when the session carries no price. A turn the result counts but
    no record showed is untimed, with no output or cost of its own (both shared over the turns shown), or all of them
    when none was shown."""
    total, output = result.get(COST_KEY), (result.get(USAGE_KEY) or {}).get(OUTPUT_KEY)
    priced = priced and isinstance(total, (int, float))
    share = (total - sum(base for *_, base in seen)) / len(seen) if priced and seen else 0.0
    turns = [[at, own if output is None else output // len(seen), base + share if priced else None]
             for at, own, _dollars, base in seen]
    if turns and output is not None:
        turns[-1][1] += output % len(seen)
    counted_turns = result.get(NUM_TURNS_KEY) if isinstance(result.get(NUM_TURNS_KEY), int) else 0
    for extra in range(counted_turns - len(seen)):
        alone = not seen and not extra
        turns.append([None, (output or 0) if alone else 0, (total if alone else 0.0) if priced else None])
    return turns


START_KEYS = ("first_turn_cache_read_input_tokens", "first_turn_cache_creation_input_tokens")


def conductor_figures(sessions, lines, last_turn_lines):
    """The conductor's `Fold` spend fields over its `usage` `lines`, the `sessions` none of them matches and each
    session's `last_turn_lines` entry, and the dollars of the latter two, which no `usage` line has put in the total."""
    turn_sessions = [{COST_KEY: float(line[COST_KEY]), NUM_TURNS_KEY: line[NUM_TURNS_KEY], OPEN_KEY: True}
                     for session_id, line in last_turn_lines.items()
                     if session_id not in {session.get(SESSION_ID_KEY) for session in sessions}]
    unlined = unmatched_sessions(sessions, lines) + turn_sessions
    billed = lines + unlined
    figures = {"conductor_spend": sum(r.get(COST_KEY) or 0 for r in billed),
               "conductor_turns": sum(int(r.get(NUM_TURNS_KEY) or 0) for r in billed),
               "conductor_session_count": len(billed),
               "conductor_starts": [{key: int(r[key]) if key in r else None for key in START_KEYS} for r in lines],
               "conductor_priced": bool(billed) and not any(r.get(COST_KEY, 0) is None for r in billed),
               "conductor_some_priced": any(r.get(COST_KEY) is not None for r in billed),
               "conductor_estimated": any(r.get(OPEN_KEY) for r in unlined)}
    return figures, sum(r.get(COST_KEY) or 0 for r in unlined)


def read_conductor(issue, beside, roots, tally):
    """The conductor's `Fold` fields: its sessions and turns, read beside the events file `beside` (none when that is
    None), its model pinned under `roots`, and its spend, the unmatched sessions' dollars added to `tally`'s total."""
    sessions, turn_rows = [], []
    if beside is not None:
        sessions, turn_rows = conductor_sessions(issue, beside)
    figures, unlined_dollars = conductor_figures(sessions, tally.conductor_lines, tally.last_turn_lines)
    tally.total[DOLLARS] += unlined_dollars
    model = (run_pins.conductor_model(issue, *roots) or "") if sessions else ""
    return dict(figures, sessions=sessions, turn_rows=turn_rows, conductor_model=model)
