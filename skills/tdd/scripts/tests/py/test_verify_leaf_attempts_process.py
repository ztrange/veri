"""Cases for veri/verify.py that start a real process: a hung, no-verdict or rejected leaf attempt and its relaunch."""
import importlib
import json
import os
import subprocess

import pytest

from test_supervise_process import checked_head, checked_step
from verify_process_support import (
    SPEC,
    answering_leaf,
    based,
    no_ambient_leaf_args,  # noqa: F401
    tamper_scratch,
    through_fixture,
    with_origin_head,
    write_inputs,
)


def record(event, *pairs, issue="", step="", phase="green"):
    return {"issue": issue, "actor": "verifier", "phase": phase, "step": step, "event": event, "attempt": "1",
            "skill_commit": "", **dict(pair.split("=", 1) for pair in pairs)}


NO_LINE = b"parse-verdict: no VERDICT: line found\n"


HUNG_LEAF = "#!/bin/sh\necho thinking...\nexec sleep 60\n"


HUNG = pytest.mark.process("a hung verifier leaf killed by the real supervise.sh")


@pytest.mark.parametrize("leaf, ambient", [
    ("answers", None),
    pytest.param("hangs", None, marks=HUNG),
    pytest.param("hangs", "3", marks=HUNG),
])
def test_verify_sh_passes_the_blind_prompt_carrying_the_spec_to_the_leaf_and_a_hung_leaf_runs_once_killed_stuck_with_exit_2(
        leaf, ambient, run_cli, tmp_path, monkeypatch, fake_processes):
    if ambient is not None:
        monkeypatch.setenv("VERI_STUCK_RETRIES", ambient)
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")
    argv = ["red", str(tmp_path / "spec.md"), "tests/test_slugify.py", "test_lowercases"]
    env = {"HOME": str(tmp_path)}
    if leaf == "answers":
        launches = answering_leaf(monkeypatch, fake_processes, "VERDICT: PASS\nREASON: ok")
    else:
        claude = tmp_path / "claude-hang"
        claude.write_text(HUNG_LEAF)
        claude.chmod(0o755)
        env.update(CLAUDE_BIN=str(claude), VERI_STUCK_RETRIES="0", VERI_TIMEOUT="0",
                   VERI_POLL="0.02", VERI_KILL_POLL="0.01")
        (tmp_path / ".gitignore").write_text(".tdd/\n")
        env.update(checked_step(tmp_path, with_origin_head(tmp_path)))

    code, out, err = run_cli(verify, [*based(tmp_path), *argv], env=env, cwd=tmp_path)

    if leaf == "answers":
        assert (code, len(launches), SPEC in launches[0][1]) == (0, 1, True)
    else:
        assert (code, "killed-stuck" in out,
                err.count("supervise[verify-red]: killed-stuck"), "retry " in err) == (2, True, 1, False)


@HUNG
def test_verify_sh_killed_stuck_after_its_retry_budget_exits_2_with_a_verify_timeout_malformed_verdict_never_no_verdict_5149(
        run_cli, tmp_path):
    (tmp_path / "spec.md").write_text(SPEC)
    verify = importlib.import_module("veri.verify")
    claude = tmp_path / "claude-hang"
    claude.write_text(HUNG_LEAF)
    claude.chmod(0o755)
    (tmp_path / ".gitignore").write_text(".tdd/\n")
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_STUCK_RETRIES": "1", "VERI_TIMEOUT": "0",
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01",
           **checked_step(tmp_path, with_origin_head(tmp_path))}

    code, _, err = run_cli(verify, [*based(tmp_path), "red", str(tmp_path / "spec.md"), "tests/test_slugify.py",
                                    "test_lowercases"], env=env, cwd=tmp_path)

    lines = (tmp_path / ".tdd" / "events.jsonl").read_text().splitlines()
    verdicts = [json.loads(line) for line in lines if json.loads(line)["event"] == "verdict"]
    assert (code, "supervise[verify-red]: killed-stuck" in err,
            [(v["verdict"], v.get("cause")) for v in verdicts]) == (
        2, True, [("malformed", "verify-timeout")])


def stream(*results):
    records = ['{"type":"system","subtype":"init","session_id":"s"}']
    records += ['{"type":"result","subtype":"success","is_error":false,"result":%s}' % json.dumps(r)
                for r in results]
    return "\n".join(records)


FAST = ["--fast-cmd", "make unit"]


WAITING = "Waiting for the background `make test` run to complete before rendering a verdict."


GREEN_REASON = "Target test and full suite are green."


GREEN = "VERDICT: PASS\nREASON: " + GREEN_REASON


DELIVERED = "No action needed — verdict already delivered for this verification."


NO_LINE_TEXT = NO_LINE.decode()


RELAUNCH = ["relaunch", "cause=no-verdict"]


NO_VERDICT_MARK = ["verdict", "verdict=malformed", "reason=", "cause=no-verdict", "name=verify-green"]


GREEN_MARK = ["verdict", "verdict=PASS", "reason=" + GREEN_REASON, "name=verify-green"]


KILLED_OUT = "verifier leaf killed-stuck — no verdict rendered (see .tdd/verify-green.log)\n"


EXHAUSTED = (2, "\n", NO_LINE_TEXT * 2, 2, [RELAUNCH, NO_VERDICT_MARK])


KILLED = (2, KILLED_OUT, "", 1, [])


@pytest.mark.parametrize("env, leaf_outs, supervise_code, expected", [
    pytest.param({}, [stream(WAITING, GREEN, DELIVERED)], 0,
                 (0, GREEN_REASON + "\n", "", 1, [GREEN_MARK]), id="earlier-record"),
    pytest.param({}, [stream(WAITING, DELIVERED)], 0,
                 EXHAUSTED, id="no-record-verdict"),
    pytest.param({}, [stream("VERDICT: REJECT\nREASON: Missing edge case.",
                             "VERDICT: PASS\nREASON: Revised: target and full suite green.", DELIVERED)], 0,
                 (0, "Revised: target and full suite green.\n", "", 1,
                  [["verdict", "verdict=PASS", "reason=Revised: target and full suite green.", "name=verify-green"]]), id="newest-wins"),
    pytest.param({}, [WAITING, GREEN], 0,
                 (0, GREEN_REASON + "\n", NO_LINE_TEXT, 2, [RELAUNCH, GREEN_MARK]),
                 id="relaunched-second-verdict"),
    pytest.param({}, [WAITING], 0,
                 EXHAUSTED, id="budget-default"),
    pytest.param({"VERI_NO_VERDICT_RETRIES": "0"}, [WAITING], 0,
                 (2, "\n", NO_LINE_TEXT, 1, [NO_VERDICT_MARK]), id="budget-0"),
    pytest.param({"VERI_NO_VERDICT_RETRIES": "2"}, [WAITING], 0,
                 (2, "\n", NO_LINE_TEXT * 3, 3, [RELAUNCH, RELAUNCH, NO_VERDICT_MARK]), id="budget-2"),
    pytest.param({"VERI_NO_VERDICT_RETRIES": "many"}, [WAITING], 0,
                 (2, "", "verify: VERI_NO_VERDICT_RETRIES must be a non-negative integer, got 'many'\n", 0, []),
                 id="budget-not-an-integer"),
    pytest.param({"VERI_NO_VERDICT_RETRIES": "3", "VERI_STUCK_RETRIES": "1"}, [GREEN], 2,
                 KILLED, id="killed-not-relaunched"),
    pytest.param({"VERI_STUCK_RETRIES": "3"}, [WAITING], 0,
                 EXHAUSTED, id="stuck-retries-leave-no-verdict-count"),
    pytest.param({"VERI_NO_VERDICT_RETRIES": "3", "VERI_STUCK_RETRIES": "0"}, [GREEN], 2,
                 KILLED, id="no-verdict-retries-leave-stuck-count"),
])
def test_verify_sh_reads_the_newest_verdict_across_result_records_and_relaunches_only_a_clean_no_verdict_exit_within_its_own_budget_marking_it_no_verdict(
        env, leaf_outs, supervise_code, expected, run_cli, tmp_path, monkeypatch, events, fake_processes):
    write_inputs(tmp_path)
    extract = importlib.import_module("veri.extract_result").extract
    stuck_seen = []

    def fake(args, *_, **__):
        words = [str(a) for a in args]
        name = os.path.basename(words[0])
        if name == "supervise.sh":
            stuck_seen.append(os.environ.get("VERI_STUCK_RETRIES"))
            leaf = leaf_outs[min(len(stuck_seen), len(leaf_outs)) - 1]
            return subprocess.CompletedProcess(args, supervise_code, (leaf + "\n" + extract(leaf)).encode(), None)
        return subprocess.CompletedProcess(args, 128 if name == "git" else 0, b"", None)

    through_fixture(fake_processes, fake)
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")

    code, out, err = run_cli(verify, [*based(tmp_path), *FAST, "green", "spec.md", "tests/test_slugify.py", "test_lowercases"],
                             env={"HOME": str(tmp_path), **env}, cwd=tmp_path)

    records = events.records(tmp_path)
    if expected == KILLED:
        records = [r for r in records if r["event"] != "verdict" or r.get("cause") == "no-verdict"]
    assert (code, out, err, len(stuck_seen), records) == (*expected[:4], [record(*mark) for mark in expected[4]])
    assert stuck_seen == [env.get("VERI_STUCK_RETRIES")] * len(stuck_seen)


def attempts_trace(repo, phase):
    refs = subprocess.run(["git", "-C", str(repo), "for-each-ref", "--format=%(refname)", "refs/veri/attempts/"],
                          capture_output=True, check=True).stdout.decode().splitlines()
    shown = [subprocess.run(["git", "-C", str(repo), "show", ref + ":src.txt"],
                            capture_output=True).stdout.decode() for ref in refs]
    attempts = repo / ".tdd" / "attempts"
    copies = sorted(attempts.iterdir()) if attempts.is_dir() else []
    log = (repo / ".tdd" / ("verify-%s.log" % phase)).read_bytes()
    log_events = repo / ".tdd" / "events.jsonl"
    events = [json.loads(line) for line in log_events.read_text().splitlines()] if log_events.is_file() else []
    return refs, shown, [c.name for c in copies], [c.read_bytes() == log for c in copies], events


PRIVATE = "The test asserts on a private helper, not observable behavior."


REJECT_PRIVATE = "VERDICT: REJECT\nREASON: " + PRIVATE


RAMBLE = "the leaf rambled and never rendered a verdict"


JUDGED = "the work the verifier judged\n"


BLOCKER = "refs/veri/attempts/625/6"


@pytest.mark.process("a real git scratch repository whose rejected attempts land under refs/veri/attempts/,"
                     " behind the real supervise.sh, every event appended in-process")
@pytest.mark.parametrize("phase, leaf, text, env, expected", [
    pytest.param("green", "answers", "VERDICT: REJECT\nREASON: the helper it asserts on is still private.",
                 {"VERI_ISSUE": "409", "VERI_STEP": "4"},
                 (1, "the helper it asserts on is still private.\n", [("REJECT", "409", "4", None)],
                  ["refs/veri/attempts/409/4/verify-green-{attempt}"], ["4-verify-green-{attempt}-reject.log"], False),
                 id="reject-preserved"),
    pytest.param("green", "answers", RAMBLE, {"VERI_ISSUE": "409", "VERI_STEP": "5", "VERI_NO_VERDICT_RETRIES": "0"},
                 (2, "\n", [("malformed", "409", "5", "no-verdict")],
                  ["refs/veri/attempts/409/5/verify-green-{attempt}"], ["5-verify-green-{attempt}-no-verdict.log"],
                  False), id="no-verdict-preserved"),
    pytest.param("green", "answers", GREEN, {"VERI_ISSUE": "409", "VERI_STEP": "7"},
                 (0, GREEN_REASON + "\n", [("PASS", "409", "7", None)], [], [], False), id="pass-nothing"),
    pytest.param("green", "fails", GREEN, {"VERI_ISSUE": "409", "VERI_STEP": "7"},
                 (0, GREEN_REASON + "\n", [("PASS", "409", "7", None)], [], [], False), id="clean-failure-nothing"),
    pytest.param("red", "answers", REJECT_PRIVATE, {"VERI_ISSUE": "625", "VERI_STEP": "6"},
                 (1, PRIVATE + "\n", [("REJECT", "625", "6", None)], [BLOCKER], [], True),
                 id="unpreservable-reason-alone"),
    pytest.param("red", "hangs", REJECT_PRIVATE, {"VERI_ISSUE": "409", "VERI_STEP": "8"},
                 (2, "verifier leaf killed-stuck — no verdict rendered (see .tdd/verify-red.log)\n", [],
                  ["refs/veri/attempts/409/8/verify-red-1"], ["8-verify-red-1-stuck.log"], False),
                 id="killed-leaves-no-verdict"),
])
def test_verify_sh_preserves_a_rejected_or_no_verdict_attempt_under_its_ref_and_a_copy_its_verdict_event_names_and_answers_the_verdicts_reason_and_code_alone(
        phase, leaf, text, env, expected, run_cli, tmp_path, monkeypatch):
    repo, claude = tamper_scratch(tmp_path, monkeypatch, b".tdd/\n", {})
    (repo / "src.txt").write_text(JUDGED)
    if BLOCKER in expected[3]:
        subprocess.run(["git", "-C", str(repo), "update-ref", BLOCKER, "HEAD"], check=True)
    if leaf != "answers":
        claude = tmp_path / ("claude-" + leaf)
        claude.write_text({"fails": "#!/bin/sh\nprintf '%s' \"$VERI_TEST_FAKE_OUT_TEXT\"\nexit 1\n",
                           "hangs": HUNG_LEAF}[leaf])
        claude.chmod(0o755)
    step = checked_head(repo, issue=env["VERI_ISSUE"], step=int(env["VERI_STEP"])) if "VERI_STEP" in env else {}
    env = {"HOME": str(tmp_path), "CLAUDE_BIN": str(claude), "VERI_TEST_FAKE_OUT_TEXT": text,
           "VERI_POLL": "0.02", "VERI_KILL_POLL": "0.01", **step, **env}
    if leaf == "hangs":
        env.update(VERI_STUCK_RETRIES="0", VERI_TIMEOUT="0")
    verify = importlib.import_module("veri.verify")

    code, out, err = run_cli(verify, [*based(repo), *(FAST if phase == "green" else []), phase, str(tmp_path / "spec.md"),
                                      "tests/test_slugify.py", "test_lowercases"], env=env, cwd=repo)

    refs, shown, copies, paired, events = attempts_trace(repo, phase)
    verdicts = [e for e in events
                if e.get("event") == "verdict" and (leaf != "hangs" or e.get("cause") == "no-verdict")]
    attempt = verdicts[0].get("attempt") if verdicts else None
    want_code, want_out, want_verdicts, want_refs, want_copies, unpreserved = expected
    assert (code, out, [(e.get("verdict"), e.get("issue"), e.get("step"), e.get("cause")) for e in verdicts],
            refs, copies, "verify: could not preserve the reject attempt" in err) == (
        want_code, want_out, want_verdicts, [r.format(attempt=attempt) for r in want_refs],
        [c.format(attempt=attempt) for c in want_copies], unpreserved)
    assert (shown, paired) == ([JUDGED if r != BLOCKER else "the developer committed this\n" for r in refs],
                               [True] * len(copies))
    assert [e.get("event") for e in events if e.get("event") == "exit"] != []
    if leaf == "fails":
        assert (repo / ".tdd" / "verify-green.rc").read_text().strip() == "1"
