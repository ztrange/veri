"""Unit cases for `veri.run_records`: what the carried records redact, and what they leave alone."""
import importlib
import json
import re
import sys

import pytest


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def _a_machine(tmp_path, monkeypatch):
    """A home, a worktree inside it, a temp directory and a host name, each recognisable in a carried byte."""
    home = tmp_path / "home-of-mario"
    run = home / "code" / "repo-of-mario"
    temp = tmp_path / "temp-of-mario"
    (run / ".tdd").mkdir(parents=True)
    temp.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(importlib.import_module("tempfile"), "tempdir", str(temp))
    monkeypatch.setattr(importlib.import_module("socket"), "gethostname", lambda: "mario-mbp.local")
    return home, run, temp


def test_no_carried_byte_holds_the_home_the_worktree_a_temp_directory_or_the_host_name(tmp_path, monkeypatch, run_records):
    home, run, temp = _a_machine(tmp_path, monkeypatch)
    lines = [
        {"issue": "7", "event": "launch", "cmd": "%s/.tdd/pinned-scripts/run-leaf.sh %s/notes" % (run, home)},
        {"issue": "7", "event": "push-failed", "error": "fatal: could not write %s/git-1/index on mario-mbp" % temp},
        {"issue": "7", "event": "test-run", "detail": {"paths": ["/private/var/folders/ab/cd12ef/T/veri-x/a.py",
                                                                  "/var/folders/ab/cd12ef/T/b", "/tmp/veri-y/c"]}},
    ]
    raw = "".join(json.dumps(line) + "\n" for line in lines) + "not json under %s\n" % home
    (run / ".tdd" / "events.jsonl").write_text(raw)
    (run / ".tdd" / "issue-7-skill-commit").write_text("abc1234\n")

    carried = b"".join(run_records.records(str(run), "7").values()).decode()

    leaked = [word for word in (str(home), str(run), str(temp), "/var/folders", "/tmp/", "mario-mbp") if word in carried]
    parsed = [json.loads(line) for line in carried.splitlines()[:3]]
    assert (leaked, parsed[0]["cmd"]) == ([], "<repo>/.tdd/pinned-scripts/run-leaf.sh ~/notes")


FOLLOWERS = [".", "`", "}", "|", ",", ";", ":", ")", "]", '"', "'", ""]


HOST = "MacBook-Pro-de-Mariox.local"


def _spellings(path):
    """A path as a journal may hold it: as is, JSON-escaped slashes, URL-encoded both ways, with lower-case hex, encoded
    two and three times, in mixed case, and under the macOS prefixes."""
    import urllib.parse
    forms = set()
    for base in {path, "/private" + path, "/System/Volumes/Data" + path}:
        once = urllib.parse.quote(base, safe="")
        forms |= {base, base.replace("/", "\\/"), once, urllib.parse.quote(base, safe="/"),
                  re.sub(r"%[0-9A-F]{2}", lambda m: m.group().lower(), once),
                  urllib.parse.quote(once, safe=""), urllib.parse.quote(urllib.parse.quote(once, safe=""), safe=""),
                  base.swapcase()}
    return sorted(forms)


def _normalized(text):
    """<text> as the fail-closed layer reads it: URL-decoded until it stops changing, escaped slashes and backslashes
    read as `/`, case-folded."""
    import urllib.parse
    for _ in range(6):
        decoded = urllib.parse.unquote(text)
        if decoded == text:
            break
        text = decoded
    return text.replace("\\\\/", "/").replace("\\/", "/").replace("\\\\", "/").casefold()


BONJOUR = ("Plum-Studio", "Studio de Pl\u00fcm")  # names that do not hold the account name, so <user> cannot mask them


def _fake_user_and_host(monkeypatch, user, host):
    monkeypatch.setattr(importlib.import_module("getpass"), "getuser", lambda: user)
    monkeypatch.setattr(importlib.import_module("socket"), "gethostname", lambda: host)
    monkeypatch.setattr(importlib.import_module("platform"), "node", lambda: host)


def _an_account(tmp_path, monkeypatch, host=HOST):
    """A home named after the account `mariox`, a worktree under it, a temp directory and a host name."""
    home = tmp_path / "Users" / "mariox"
    run = home / "code" / "repo"
    temp = tmp_path / "scratch" / "T"
    (run / ".tdd").mkdir(parents=True)
    temp.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(importlib.import_module("tempfile"), "tempdir", str(temp))
    _fake_user_and_host(monkeypatch, "mariox", host)
    import plistlib
    preferences = tmp_path / "preferences.plist"
    preferences.write_bytes(plistlib.dumps({"System": {"Network": {"HostNames": {"LocalHostName": BONJOUR[0]}},
                                                       "System": {"ComputerName": BONJOUR[1]}}}))
    run_records = importlib.import_module("veri.run_records")
    defining = sys.modules[run_records.redact_local.__module__]
    monkeypatch.setattr(defining, "PREFERENCES", str(preferences), raising=False)
    return home, run, temp


def test_no_carried_byte_holds_a_path_the_account_name_or_a_host_form_in_any_spelling_or_position(
        tmp_path, monkeypatch, run_records):
    import random
    import re
    home, run, temp = _an_account(tmp_path, monkeypatch)
    sensitive = (_spellings(str(home)) + _spellings(str(run)) + _spellings(str(temp))
                 + ["mariox", "MARIOX", HOST, "MacBook-Pro-de-Mariox", "MacBook Pro de Mariox", "macbook-pro-de-mariox.local",
                    "%2Fmariox", "%2fMARIOX", "%252Fmariox", "/x/mariox%2F", *BONJOUR, "mariox-studio.local"])
    pick = random.Random(4079)

    def mixed():
        return "x " + pick.choice(sensitive) + pick.choice(FOLLOWERS) + " y"

    lines = []
    for _n in range(60):
        lines.append({"issue": "7", "event": "launch", "cmd": mixed(), mixed(): mixed(),
                      "detail": {"nested": [mixed(), {"deeper": mixed(), mixed(): "v"}]},
                      "tail": pick.choice(sensitive)})
    (run / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))

    carried = run_records.records(str(run), "7")["events.jsonl"].decode()

    seen = _normalized(carried)
    paths = [_normalized(p) for p in (str(home), str(temp), str(run))]
    leaked = sorted({p for p in paths if re.search(re.escape(p) + r"(?![a-z0-9_-])", seen)})
    words = [w for w in ("mariox", "macbook-pro-de-mariox", "macbook pro de mariox", *[b.casefold() for b in BONJOUR])
             if re.search(r"(?<![a-z0-9<])%s(?![a-z0-9>])" % re.escape(w), seen)]
    parsed = [json.loads(line) for line in carried.splitlines()]
    assert (leaked, words, len(parsed), all({"issue", "event", "cmd", "detail", "tail"} <= set(p) for p in parsed)) == (
        [], [], 60, True)


def test_another_users_path_and_paths_that_only_contain_tmp_are_left_alone(tmp_path, monkeypatch, run_records):
    home, run, temp = _an_account(tmp_path, monkeypatch)
    others = ["%s2/x" % home, "/tmpfoo/y", "/usr/tmp/z", "%s_old" % home]
    (run / ".tdd" / "events.jsonl").write_text(json.dumps({"issue": "7", "event": "note", "paths": others}) + "\n")

    carried = json.loads(run_records.records(str(run), "7")["events.jsonl"])

    assert carried["paths"][1:3] == ["/tmpfoo/y", "/usr/tmp/z"] and carried["paths"][0].endswith("mariox2/x") \
        and not carried["paths"][0].startswith("~") and carried["paths"][3].endswith("/Users/<user>_old")


def test_keys_that_redact_to_the_same_text_are_all_kept_suffixed_so_no_value_is_lost(tmp_path, monkeypatch, run_records):
    home, run, temp = _an_account(tmp_path, monkeypatch)
    line = {"issue": "7", "event": "note", "~": 1, str(home): 2, "/System/Volumes/Data" + str(home): 3}
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")

    carried = json.loads(run_records.records(str(run), "7")["events.jsonl"])

    assert sorted((k, v) for k, v in carried.items() if k not in ("issue", "event")) == [("~", 1), ("~-2", 2), ("~-3", 3)]


def test_a_value_encoded_seven_times_is_decoded_until_it_stops_changing_and_one_past_fifty_passes_is_replaced_whole(
        tmp_path, monkeypatch, run_records):
    import urllib.parse
    home, run, temp = _an_account(tmp_path, monkeypatch)
    seven = "/mariox"
    for _ in range(7):
        seven = urllib.parse.quote(seven, safe="")
    endless = "%" + "25" * 60 + "x"
    line = {"issue": "7", "event": "note", "seven": "at " + seven, "endless": endless, "plain": "plain"}
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")

    carried = json.loads(run_records.records(str(run), "7")["events.jsonl"])

    assert (carried["seven"], carried["endless"], carried["plain"]) == ("<redacted>", "<redacted>", "plain")


@pytest.mark.parametrize("spelled", ["Studio+de+Pl%C3%BCm", "Studio de Plüm", "Studio de Pl\u200Büm"])
def test_a_computer_name_form_encoded_decomposed_or_split_by_a_zero_width_character_is_replaced_whole(
        tmp_path, monkeypatch, run_records, spelled):
    home, run, temp = _an_account(tmp_path, monkeypatch)
    line = {"issue": "7", "event": "note", "where": "on " + spelled + " today", "plain": "plain"}
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")

    carried = json.loads(run_records.records(str(run), "7")["events.jsonl"])

    assert (carried["where"], carried["plain"]) == ("<redacted>", "plain")


def test_a_value_only_the_fail_closed_layer_catches_is_replaced_whole_while_its_siblings_survive(tmp_path, monkeypatch,
                                                                                               run_records):
    home, run, temp = _an_account(tmp_path, monkeypatch)
    hidden = "see %25252F" + "mariox" + " there"
    line = {"issue": "7", "event": "note", "a": hidden, "b": "plain words", "c": 3, hidden: "keyed", "<redacted>": "kept"}
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")

    carried = json.loads(run_records.records(str(run), "7")["events.jsonl"])

    assert carried == {"issue": "7", "event": "note", "a": "<redacted>", "b": "plain words", "c": 3,
                       "<redacted-2>": "keyed", "<redacted>": "kept"}


def test_redacting_twice_equals_redacting_once_even_for_an_account_named_user_on_a_host_named_host(tmp_path, monkeypatch,
                                                                                                    run_records):
    home, run, temp = _an_account(tmp_path, monkeypatch, host="host")
    monkeypatch.setattr(importlib.import_module("getpass"), "getuser", lambda: "user")
    line = {"issue": "7", "event": "note", "who": "user on host in %s/x and %s" % (home, temp), "user": "host"}
    (run / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")
    once = run_records.records(str(run), "7")["events.jsonl"]
    (run / ".tdd" / "events.jsonl").write_bytes(once)

    twice = run_records.records(str(run), "7")["events.jsonl"]

    assert (twice, b"<<" in once) == (once, False)


def test_an_account_named_veri_leaves_veris_own_name_refs_and_knobs_unredacted_5995(tmp_path, monkeypatch):
    redaction = importlib.import_module("veri.redaction")
    monkeypatch.setenv("HOME", "/home/veri")
    _fake_user_and_host(monkeypatch, "veri", "faked-host")
    monkeypatch.setattr(redaction, "PREFERENCES", str(tmp_path / "no-preferences.plist"))
    text = "veri refs/veri/runs/7 VERI_TIMEOUT"

    assert redaction.redact_local(text, str(tmp_path)) == text


def test_an_ip_form_host_is_never_split_so_metrics_over_the_carried_records_equals_metrics_over_the_originals(
        tmp_path, monkeypatch, run_records):
    home, run, temp = _an_account(tmp_path, monkeypatch, host="192.168.68.55")
    metrics = importlib.import_module("veri.metrics")
    monkeypatch.setattr(importlib.import_module("veri.run_ref"), "read", lambda issue, name, cwd, fetch=True: None)
    mark = {"issue": "7", "actor": "developer", "phase": "green", "step": "s", "attempt": "1"}
    events = [dict(mark, actor="conductor", attempt="", ts=1000, event="step-start"),
              dict(mark, ts=1010, event="launch", name="develop-green"),
              dict(mark, ts=1202, event="exit", status="0", secs="192"),
              dict(mark, ts=1202, event="usage", input_tokens=192, output_tokens=168, cache_read_input_tokens=55,
                   cache_creation_input_tokens=68, cost_usd="1.92"),
              dict(mark, actor="conductor", attempt="", ts=1300, event="step-done")]
    (run / ".tdd" / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    carried = tmp_path / "carried"
    (carried / ".tdd").mkdir(parents=True)
    (carried / ".tdd" / "events.jsonl").write_bytes(run_records.records(str(run), "7")["events.jsonl"])

    original = metrics.report("7", str(run / ".tdd" / "events.jsonl"), str(run / ".tdd" / "issue-7.md"))
    redacted = metrics.report("7", str(carried / ".tdd" / "events.jsonl"), str(carried / ".tdd" / "issue-7.md"))

    assert redacted == original


def test_the_local_journal_and_pin_are_byte_identical_after_a_push_of_their_redacted_records(tmp_path, monkeypatch,
                                                                                             fake_processes, run_records):
    home, run, temp = _a_machine(tmp_path, monkeypatch)
    journal = run / ".tdd" / "events.jsonl"
    journal.write_bytes(b'{"issue":"7","event":"launch","cmd":"%s/x"}\nnot json %s\n' % (str(run).encode(), str(home).encode()))
    pin = run / ".tdd" / "issue-7-skill-commit"
    pin.write_bytes(b"abc1234\n")
    before = (journal.read_bytes(), pin.read_bytes())
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.chdir(run)
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
    })

    run_records.after_push()

    pushed = [argv[-1] for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert (pushed, (journal.read_bytes(), pin.read_bytes())) == (["d" * 40 + ":refs/veri/runs/7"], before)
