"""In-process cases for veri/run_records.py: a run's records on origin's refs/veri/runs/<n>, every git call faked."""
import importlib
import json
import os
import re
import sys
from pathlib import Path

import pytest

from process_fakes import HANGS


@pytest.fixture
def run_records():
    return importlib.import_module("veri.run_records")


def _kill_reaches(monkeypatch, fake):
    """os.killpg forwards the bound's kill to the fake children by pid, never to a real group."""
    monkeypatch.setattr(os, "killpg", lambda group, sig: [c.send_signal(sig) for c in fake.popens if c.pid == group])


def test_the_carried_journal_keeps_the_issues_lines_and_those_naming_no_issue_as_the_report_counts_them(tmp_path, run_records):
    (tmp_path / ".tdd").mkdir()
    lines = [{"issue": "7", "event": "start"}, {"issue": "", "event": "usage"}, {"event": "test-run"},
             {"issue": "8", "event": "start"}]
    (tmp_path / ".tdd" / "events.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines))

    carried = run_records.records(str(tmp_path), "7")["events.jsonl"].decode().splitlines()

    assert [json.loads(line) for line in carried] == lines[:3]


def test_a_token_or_a_listed_value_in_a_journal_value_or_key_is_carried_redacted_issue_3960(tmp_path, monkeypatch, run_records):
    token = "ghp_" + "FAKEfake0123" * 3
    monkeypatch.setenv("GH_TOKEN", "fake-gh-token-value")
    (tmp_path / ".tdd").mkdir()
    line = {"issue": "7", "event": "bail", "failed": "leaf said %s\\n and fake-gh-token-value" % token, token: "k"}
    (tmp_path / ".tdd" / "events.jsonl").write_text(json.dumps(line) + "\n")

    carried = run_records.records(str(tmp_path), "7")["events.jsonl"].decode()

    assert json.loads(carried) == {"issue": "7", "event": "bail", "failed": "leaf said [redacted]\\n and [redacted]",
                                   "[redacted]": "k"}


def test_the_ref_carries_what_a_reader_restores_the_journal_lines_the_skill_pin_and_the_timeout_pin(tmp_path, run_records):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    (tmp_path / ".tdd" / "issue-7-skill-commit").write_text("abc1234\n")
    (tmp_path / ".tdd" / "issue-7-timeout").write_text("3600\n")

    (tmp_path / ".tdd" / "issue-7-preflight").write_text("ok\n")

    assert sorted(run_records.records(str(tmp_path), "7")) == ["events.jsonl", "issue-7-skill-commit", "issue-7-timeout"]


def test_the_ref_carries_the_branch_base_the_main_working_tree_recorded_byte_for_byte_4374(tmp_path, run_records):
    run = tmp_path / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    sha = "0123456789abcdef0123456789abcdef01234567"
    (tmp_path / ".tdd" / "issue-7-branch-base").write_text(sha + "\n")

    assert run_records.records(str(run), "7").get("issue-7-branch-base") == (sha + "\n").encode()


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


def test_the_records_commit_is_made_by_veri_with_author_and_committer_dates_in_utc(tmp_path, monkeypatch, fake_processes,
                                                                                    run_records):
    (tmp_path / ".tdd").mkdir()
    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
    })

    run_records.commit(str(tmp_path), "7")

    env = next(kwargs.get("env") or {} for argv, kwargs in fake.seen if argv[1:2] == ["commit-tree"])
    assert ({k: env.get(k) for k in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL")},
            env.get("GIT_AUTHOR_DATE", "").endswith(" +0000"), env.get("GIT_COMMITTER_DATE", "").endswith(" +0000")) == (
        {"GIT_AUTHOR_NAME": "veri", "GIT_AUTHOR_EMAIL": "veri@localhost", "GIT_COMMITTER_NAME": "veri",
         "GIT_COMMITTER_EMAIL": "veri@localhost"}, True, True)


def test_the_local_journal_and_pin_are_byte_identical_after_a_push_of_their_redacted_records(tmp_path, monkeypatch,
                                                                                             fake_processes, run_records):
    home, run, temp = _a_machine(tmp_path, monkeypatch)
    journal = run / ".tdd" / "events.jsonl"
    journal.write_bytes(b'{"issue":"7","event":"launch","cmd":"%s/x"}\nnot json %s\n' % (str(run).encode(), str(home).encode()))
    pin = run / ".tdd" / "issue-7-skill-commit"
    pin.write_bytes(b"abc1234\n")
    before = (journal.read_bytes(), pin.read_bytes())
    monkeypatch.chdir(run)
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
    })

    run_records.after_push()

    assert (journal.read_bytes(), pin.read_bytes()) == before


def test_a_records_push_and_fetch_that_never_answer_end_after_veri_git_network_timeout_as_no_answer_on_one_stderr_line(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GIT_NETWORK_TIMEOUT", "5")
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push": HANGS,
        "git fetch": HANGS,
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })
    _kill_reaches(monkeypatch, fake)

    run_records.after_push()
    pushed = capsys.readouterr().err.splitlines()
    read = run_records.read("7", "events.jsonl", str(tmp_path))
    fetched = capsys.readouterr().err.splitlines()

    assert (len(pushed), "VERI_GIT_NETWORK_TIMEOUT" in "".join(pushed), read, len(fetched),
            "VERI_GIT_NETWORK_TIMEOUT" in "".join(fetched)) == (1, True, None, 1, True)


def test_a_records_ref_push_ended_at_veri_git_network_timeout_is_not_followed_by_a_veri_runs_branch_push_6135(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.setenv("VERI_GIT_NETWORK_TIMEOUT", "5")
    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": HANGS,
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })
    _kill_reaches(monkeypatch, fake)

    with pytest.raises(importlib.import_module("git").GitFailed) as failed:
        run_records.push(str(tmp_path), "7")

    pushes = [argv[-1] for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert ("VERI_GIT_NETWORK_TIMEOUT" in failed.value.stderr, pushes) == (True, ["d" * 40 + ":refs/veri/runs/7"])


def test_push_raises_git_failed_when_origin_refuses_both_the_veri_ref_and_the_veri_runs_branch_6135(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (1, "", "remote: denied\n"),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    with pytest.raises(importlib.import_module("git").GitFailed):
        run_records.push(str(tmp_path), "7")


def test_outside_a_cloud_session_a_push_refused_on_both_refs_is_one_stderr_line_naming_both_6135(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (1, "", "remote: denied\n"),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    err = capsys.readouterr().err.splitlines()
    said = "".join(err)
    assert (len(err), "refs/veri/runs/7" in said, "refs/heads/veri-runs/7" in said) == (1, True, True)


def test_the_records_commit_holds_the_metrics_object_of_the_events_it_carries_as_metrics_json_rr1(tmp_path, fake_processes,
                                                                                                  run_records):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    (tmp_path / ".tdd" / "issue-7.md").write_text("- [ ] a step\n")
    figures = {"run": {"issue": "7"}, "total": {"dollars": 1.5}}
    folded = []

    def metrics_sh(line, cwd=None, **kwargs):
        folded.append((cwd, (Path(cwd) / ".tdd" / "events.jsonl").read_bytes(),
                       (Path(cwd) / ".tdd" / "issue-7.md").read_text()))
        return (0, json.dumps(figures) + "\n", "")

    fake = fake_processes.answers({
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "metrics.sh 7 --json": metrics_sh,
    }, exact=False)

    run_records.commit(str(tmp_path), "7")

    listed = next(kwargs["input"].decode() for argv, kwargs in fake.seen
                  if argv[1:2] == ["mktree"] and b"events.jsonl" in (kwargs.get("input") or b""))
    blobs = [kwargs["input"] for argv, kwargs in fake.seen if argv[1:2] == ["hash-object"]]
    carried = next(b for b in blobs if b'"event": "start"' in b)
    held = [json.loads(b) for b in blobs if b'"total"' in b]
    assert ("metrics.json" in listed, held, [(journal, ledger) for _, journal, ledger in folded]) == (
        True, [figures], [(carried, "- [ ] a step\n")])


def test_the_records_commit_leaves_metrics_json_out_with_one_stderr_line_and_the_push_goes_on_when_the_object_cannot_be_built_rr1(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (2, "", "no figures\n"),
    })

    run_records.after_push()

    listed = next(kwargs["input"].decode() for argv, kwargs in fake.seen
                  if argv[1:2] == ["mktree"] and b"events.jsonl" in (kwargs.get("input") or b""))
    pushed = [argv for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    err = capsys.readouterr().err.splitlines()
    assert ("metrics.json" in listed, len(pushed), len(err), "metrics.sh 7 --json exited 2: no figures" in "".join(err)) == (
        False, 1, 1, True)
    assert pushed[0][-1] == "d" * 40 + ":refs/veri/runs/7"


def test_the_records_commit_leaves_metrics_json_out_with_one_stderr_line_and_the_push_goes_on_when_metrics_prints_no_json_object_rr1(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "[]\n", ""),
    })

    run_records.after_push()

    listed = next(kwargs["input"].decode() for argv, kwargs in fake.seen
                  if argv[1:2] == ["mktree"] and b"events.jsonl" in (kwargs.get("input") or b""))
    pushed = [argv for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    err = capsys.readouterr().err.splitlines()
    assert ("metrics.json" in listed, len(pushed), len(err), "printed no JSON object" in "".join(err)) == (
        False, 1, 1, True)


def test_in_a_cloud_session_the_records_commit_is_pushed_to_the_veri_runs_branch_and_not_to_the_veri_ref(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    pushes = [argv for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert [argv[-1] for argv in pushes] == ["d" * 40 + ":refs/heads/veri-runs/7"]
    assert all("--force" in argv for argv in pushes)
    assert ("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7") in writes_made
    assert ("label", "7", "veri-owed") in writes_made


def test_in_a_cloud_session_a_landed_push_records_the_move_owed_on_the_issue_as_a_comment_and_a_label(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: [])
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert ("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7") in writes_made
    assert ("label", "7", "veri-owed") in writes_made


def test_outside_a_cloud_session_a_landed_push_records_no_veri_owed_comment_and_adds_no_label(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    pushed = [argv[-1] for argv, kwargs in fake.seen if argv[1:2] == ["push"]]
    assert (len(pushed), writes_made) == (1, [])


def test_outside_a_cloud_session_a_landed_push_that_fell_back_to_the_veri_runs_branch_records_the_move_owed_6135(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: [])
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": lambda line, **kwargs: (1, "", "remote: denied\n") if line.endswith(":refs/veri/runs/7") else (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert writes_made == [("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7"),
                           ("label", "7", "veri-owed")]


def test_in_a_cloud_session_a_second_landed_push_of_the_run_records_no_second_move_owed_comment(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    posted = []

    def post(number, body):
        writes_made.append(("comment", number, body.split("\n")[0]))
        posted.append({"body": body, "author_association": "OWNER", "user": {"login": "owner"}})

    monkeypatch.setattr(github, "gh_comment_post", post)
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(posted))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()
    run_records.after_push()

    owed = [w for w in writes_made if w[0] == "comment"]
    assert owed == [("comment", "7", "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7")]


def test_in_a_cloud_session_a_landed_push_with_a_move_owed_line_unanswered_on_the_issue_records_no_new_move_5601(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"
    comments = [{"body": "veri-owed: " + move, "author_association": "OWNER", "user": {"login": "owner"}}]
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(comments))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert [w for w in writes_made if w[0] in ("comment", "label")] == []


def test_in_a_cloud_session_a_landed_push_with_the_only_move_owed_line_answered_and_the_marker_present_records_a_new_move_5601(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    (tmp_path / ".tdd" / "issue-7-move-owed").write_text("")
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"
    comments = [{"body": "veri-owed: " + move, "author_association": "OWNER", "user": {"login": "owner"}},
                {"body": "veri-owed-done: " + move, "author_association": "OWNER", "user": {"login": "owner"}}]
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(comments))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert ("comment", "7", "veri-owed: " + move) in writes_made
    assert ("label", "7", "veri-owed") in writes_made


def test_in_a_cloud_session_a_landed_push_with_a_done_line_only_before_the_move_owed_line_records_no_new_move_5601(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    github = importlib.import_module("veri.github")
    writes_made = []
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"
    comments = [{"body": "veri-owed-done: " + move, "author_association": "OWNER", "user": {"login": "owner"}},
                {"body": "veri-owed: " + move, "author_association": "OWNER", "user": {"login": "owner"}}]
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: writes_made.append(("comment", number, body.split("\n")[0])))
    monkeypatch.setattr(github, "issue_comments", lambda number, **kwargs: list(comments))
    monkeypatch.setattr(github, "gh_label_ensure", lambda label: writes_made.append(("ensure", label)))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: writes_made.append(("label", number, label)))
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    assert [w for w in writes_made if w[0] in ("comment", "label")] == []


def test_in_a_cloud_session_a_refused_push_of_the_records_commit_is_one_stderr_line_naming_the_veri_runs_branch(
        tmp_path, monkeypatch, capsys, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (1, "", "remote: denied\n"),
        "metrics.sh 7 --json": (0, "{}\n", ""),
    })

    run_records.after_push()

    err = capsys.readouterr().err.splitlines()
    assert (len(err), "refs/heads/veri-runs/7" in "".join(err)) == (1, True)


def test_a_read_with_no_veri_ref_on_origin_returns_the_file_of_origins_veri_runs_branch(
        tmp_path, fake_processes, run_records):
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git fetch": lambda line, **kw: (0, "", "") if "veri-runs/7" in line else (128, "", "fatal: couldn't find remote ref\n"),
        "git show": (0, "abc123\n", ""),
    })

    assert run_records.read("7", "issue-7-skill-commit", str(tmp_path)) == "abc123\n"


def test_a_branch_delete_given_a_runner_is_the_one_push_delete_call_on_the_runner_issue_5600(run_records):
    from types import SimpleNamespace
    calls = []

    def runner(worktree, *args):
        calls.append((worktree, args))
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    assert run_records.delete_branch("7", "/wt", runner) is None
    assert calls == [("/wt", ("push", "origin", "--delete", "refs/heads/veri-runs/7"))]


def test_a_closed_issues_move_with_no_run_record_on_origin_only_deletes_the_branch_issue_5591(
        fake_processes, run_records):
    fake = fake_processes.answers({
        "git ls-remote": (2, "", ""),
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push": (0, "", ""),
    })

    assert run_records.move_closed("7", "/wt") is None
    lines = [c if isinstance(c, str) else " ".join(map(str, c)) for c in fake.calls]
    assert [x for x in lines if " fetch" in x or "refs/veri/runs/7:refs/veri/runs/7" in x] == []
    assert any("push origin --delete refs/heads/veri-runs/7" in x for x in lines)


def test_a_read_with_both_the_veri_ref_and_the_veri_runs_branch_on_origin_returns_the_file_of_the_later_records_commit_issue_5601(
        tmp_path, fake_processes, run_records):
    holds = {"refs/veri/runs/7": ("1000", "aaa\n"), "refs/heads/veri-runs/7": ("1060", "bbb\n")}
    landed = {}

    def git_call(line, **kw):
        if line.startswith("git remote get-url"):
            return (0, "https://example.invalid/r.git\n", "")
        words = line.split()
        if line.startswith("git fetch"):
            spec = [w for w in words if ":" in w and "refs/" in w][-1].lstrip("+")
            source, _, dest = spec.partition(":")
            if source not in holds:
                return (128, "", "fatal: couldn't find remote ref\n")
            landed[dest] = source
            return (0, "", "")
        shown = [w for w in words if ":.tdd/issue-7-branch-base" in w]
        if shown:
            return (0, holds[landed[shown[0].split(":.tdd/")[0]]][1], "") if shown[0].split(":.tdd/")[0] in landed else (128, "", "")
        named = [dest for dest in landed if dest in words]
        return (0, holds[landed[named[0]]][0] + "\n", "") if named else (128, "", "")

    fake_processes.answers({}, default=git_call)

    assert run_records.read("7", "issue-7-branch-base", str(tmp_path)) == "bbb\n"


def test_a_read_with_both_the_veri_ref_and_the_veri_runs_branch_on_origin_returns_the_file_of_the_veri_ref_when_its_commit_is_later_issue_5601(
        tmp_path, fake_processes, run_records):
    holds = {"refs/veri/runs/7": ("1060", "aaa\n"), "refs/heads/veri-runs/7": ("1000", "bbb\n")}
    landed = {}

    def git_call(line, **kw):
        if line.startswith("git remote get-url"):
            return (0, "https://example.invalid/r.git\n", "")
        words = line.split()
        if line.startswith("git fetch"):
            spec = [w for w in words if ":" in w and "refs/" in w][-1].lstrip("+")
            source, _, dest = spec.partition(":")
            if source not in holds:
                return (128, "", "fatal: couldn't find remote ref\n")
            landed[dest] = source
            return (0, "", "")
        shown = [w for w in words if ":.tdd/issue-7-branch-base" in w]
        if shown:
            return (0, holds[landed[shown[0].split(":.tdd/")[0]]][1], "") if shown[0].split(":.tdd/")[0] in landed else (128, "", "")
        named = [dest for dest in landed if dest in words]
        return (0, holds[landed[named[0]]][0] + "\n", "") if named else (128, "", "")

    fake_processes.answers({}, default=git_call)

    assert run_records.read("7", "issue-7-branch-base", str(tmp_path)) == "aaa\n"


def test_in_a_cloud_session_two_pushes_from_a_runs_worktree_read_the_gh_login_once_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    github = importlib.import_module("veri.github")
    owed = [{"body": "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7", "author_association": "NONE",
             "user": {"login": "veri-bot"}}]
    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api repos/{owner}/{repo}/issues/7/comments": (0, json.dumps(owed), ""),
        "gh api user": (0, '{"login": "veri-bot"}', ""),
    })

    run_records.after_push()
    github._TRUSTING_LOGIN.clear()
    run_records.after_push()

    assert fake.calls.count("gh api user") == 1


def test_in_a_cloud_session_park_decision_after_a_push_trusts_the_kept_login_and_asks_no_more_6334(
        tmp_path, monkeypatch, fake_processes, run_cli, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    park_decision = importlib.import_module("veri.park_decision")

    def mine(body):
        return {"body": body, "author_association": "NONE", "user": {"login": "veri-bot"}}

    owed = [mine("veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7")]
    answers = {
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api repos/{owner}/{repo}/issues/7/comments": (0, json.dumps(owed), ""),
        "gh api user": (0, '{"login": "veri-bot"}', ""),
    }
    pushing = fake_processes.answers(answers)
    run_records.after_push()
    reads_by_push = pushing.calls.count("gh api user")
    park_decision.github._TRUSTING_LOGIN.clear()
    parked = [mine(park_decision.github.PARKED_HEADING + "\n\nwhich design?"), mine("Take design B.")]
    deciding = fake_processes.answers(
        {**answers, "gh api repos/{owner}/{repo}/issues/7/comments": (0, json.dumps(parked), "")})

    decided = run_cli(park_decision, ["7"])

    assert (reads_by_push, decided, deciding.calls.count("gh api user")) == (1, (0, "Take design B.\n", ""), 0)


def test_in_a_cloud_session_a_second_push_reads_unchanged_comments_on_the_first_reads_etag_and_posts_no_move_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    posted = []

    def record_posts(github):
        monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
        monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    record_posts(importlib.import_module("veri.github"))
    body = json.dumps([{"body": "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7",
                        "author_association": "OWNER", "user": {"login": "owner"}}])

    def gh(line, **kwargs):
        if " -i " not in line:
            return 0, body, ""
        if 'If-None-Match: W/"c1"' in line:
            return 1, 'HTTP/2.0 304 Not Modified\nEtag: W/"c1"\n\n', "gh: HTTP 304\n"
        return 0, 'HTTP/2.0 200 OK\nEtag: W/"c1"\n\n' + body, ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    veri = Path(run_records.__file__).parent
    for name, module in list(sys.modules.items()):
        if name == "veri" or Path(getattr(module, "__file__", None) or "").parent == veri:
            monkeypatch.delitem(sys.modules, name)
    next_process = importlib.import_module("veri.run_records")
    assert next_process.github is not run_records.github
    record_posts(next_process.github)
    first_push = len(fake.calls)
    next_process.after_push()

    second_reads = [call for call in fake.calls[first_push:] if "issues/7/comments" in call]
    assert (['If-None-Match: W/"c1"' in call for call in second_reads], posted,
            (run / ".tdd" / "issue-7-comments-read").exists()) == ([True], [], True)


def test_in_a_cloud_session_a_done_comment_posted_after_the_last_read_is_seen_and_the_move_asked_again_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    posted = []

    def record_posts(github):
        monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
        monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    record_posts(importlib.import_module("veri.github"))
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"

    def owner(body):
        return {"body": body, "author_association": "OWNER", "user": {"login": "owner"}}

    served = {"tag": 'W/"c1"', "comments": [owner("veri-owed: " + move)]}

    def gh(line, **kwargs):
        body = json.dumps(served["comments"])
        if " -i " not in line:
            return 0, body, ""
        if "If-None-Match: " + served["tag"] in line:
            return 1, "HTTP/2.0 304 Not Modified\nEtag: %s\n\n" % served["tag"], "gh: HTTP 304\n"
        return 0, "HTTP/2.0 200 OK\nEtag: %s\n\n%s" % (served["tag"], body), ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    served.update(tag='W/"c2"', comments=served["comments"] + [owner("veri-owed-done: " + move)])
    veri = Path(run_records.__file__).parent
    for name, module in list(sys.modules.items()):
        if name == "veri" or Path(getattr(module, "__file__", None) or "").parent == veri:
            monkeypatch.delitem(sys.modules, name)
    next_process = importlib.import_module("veri.run_records")
    assert next_process.github is not run_records.github
    record_posts(next_process.github)
    first_push = len(fake.calls)
    next_process.after_push()

    second_reads = [call for call in fake.calls[first_push:] if "issues/7/comments" in call]
    assert (['If-None-Match: W/"c1"' in call for call in second_reads], posted) == ([True], ["veri-owed: " + move])


def test_in_a_cloud_session_a_comments_read_answered_200_replaces_the_kept_answer_for_the_push_after_it_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    posted = []

    def record_posts(github):
        monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
        monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)

    def new_process(previous):
        veri = Path(previous.__file__).parent
        for name, module in list(sys.modules.items()):
            if name == "veri" or Path(getattr(module, "__file__", None) or "").parent == veri:
                monkeypatch.delitem(sys.modules, name)
        following = importlib.import_module("veri.run_records")
        assert following.github is not previous.github
        record_posts(following.github)
        return following

    record_posts(importlib.import_module("veri.github"))
    move = "move refs/heads/veri-runs/7 refs/veri/runs/7"

    def owner(body):
        return {"body": body, "author_association": "OWNER", "user": {"login": "owner"}}

    served = {"tag": 'W/"c1"', "comments": [owner("veri-owed: " + move)]}

    def gh(line, **kwargs):
        body = json.dumps(served["comments"])
        if " -i " not in line:
            return 0, body, ""
        if "If-None-Match: " + served["tag"] in line:
            return 1, "HTTP/2.0 304 Not Modified\nEtag: %s\n\n" % served["tag"], "gh: HTTP 304\n"
        return 0, "HTTP/2.0 200 OK\nEtag: %s\n\n%s" % (served["tag"], body), ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    served.update(tag='W/"c2"', comments=served["comments"] + [owner("veri-owed-done: " + move)])
    second_process = new_process(run_records)
    second_process.after_push()
    third_process = new_process(second_process)
    posted.clear()
    first_push = len(fake.calls)
    third_process.after_push()

    third_reads = [call for call in fake.calls[first_push:] if "issues/7/comments" in call]
    assert (['If-None-Match: W/"c2"' in call for call in third_reads], posted) == ([True], ["veri-owed: " + move])


def test_in_a_cloud_session_a_kept_comments_read_cut_short_is_read_again_plainly_and_kept_for_the_push_after_6334(
        tmp_path, monkeypatch, fake_processes, run_records):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    run = tmp_path / "main" / ".tdd" / "wt" / "7"
    (run / ".tdd").mkdir(parents=True)
    (run / ".git").write_text("gitdir: %s\n" % (tmp_path / "main" / ".git" / "worktrees" / "7"))
    (run / ".tdd" / "events.jsonl").write_text('{"issue": "7", "event": "start"}\n')
    monkeypatch.chdir(run)
    github = importlib.import_module("veri.github")
    monkeypatch.setattr(github, "_TAGGED", {})
    posted = []
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: posted.append(body.split("\n")[0]))
    monkeypatch.setattr(github, "gh_issue_add_label", lambda number, label: None)
    body = json.dumps([{"body": "veri-owed: move refs/heads/veri-runs/7 refs/veri/runs/7",
                        "author_association": "OWNER", "user": {"login": "owner"}}])

    def gh(line, **kwargs):
        if " -i " not in line:
            return 0, body, ""
        if 'If-None-Match: W/"c1"' in line:
            return 1, 'HTTP/2.0 304 Not Modified\nEtag: W/"c1"\n\n', "gh: HTTP 304\n"
        return 0, 'HTTP/2.0 200 OK\nEtag: W/"c1"\n\n' + body, ""

    fake = fake_processes.answers({
        "git rev-parse --abbrev-ref HEAD": (0, "tdd/7-records\n", ""),
        "git rev-parse --show-toplevel": (0, "%s\n" % run, ""),
        "git hash-object": (0, "b" * 40 + "\n", ""),
        "git mktree": (0, "c" * 40 + "\n", ""),
        "git commit-tree": (0, "d" * 40 + "\n", ""),
        "git push": (0, "", ""),
        "metrics.sh 7 --json": (0, "{}\n", ""),
        "gh api user": (0, '{"login": "owner"}', ""),
        "gh api -i ": gh,
    }, default=gh)

    run_records.after_push()
    record = run / ".tdd" / "issue-7-comments-read"
    kept = record.read_text()
    record.write_text(kept[:len(kept) // 2])
    github._TAGGED.clear()
    first_push = len(fake.calls)
    run_records.after_push()
    github._TAGGED.clear()
    second_push = len(fake.calls)
    run_records.after_push()

    second_reads = [call for call in fake.calls[first_push:second_push] if "issues/7/comments" in call]
    third_reads = [call for call in fake.calls[second_push:] if "issues/7/comments" in call]
    assert (["If-None-Match" in call for call in second_reads],
            ['If-None-Match: W/"c1"' in call for call in third_reads], posted) == ([False], [True], [])
