"""Cases for a veri/parallel_conductors.py launch in a real repository, in place or through its shim."""
import importlib
import json
import os
import pathlib
import shutil
import subprocess
import time

import pytest

from conftest import SCRIPTS
from parallel_conductors_support import FakeSupervisor, _gh_and_work


@pytest.fixture
def parallel_conductors():
    return importlib.import_module("veri.parallel_conductors")


@pytest.mark.process("git: the target repository's own status and exclude file")
def test_a_launch_in_a_real_repository_leaves_its_git_status_empty_keeps_its_exclude_last_line_adds_tdd_once_over_two_launches_and_writes_nothing_into_another_repository(
        monkeypatch, tmp_path, parallel_conductors, run_cli):
    def git(*args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE, text=True).stdout

    def repo(name):
        path = tmp_path / name
        git("init", "-q", str(path))
        return path

    fresh, no_info, own, decoy = repo("fresh"), repo("no-info"), repo("own"), repo("decoy")
    shutil.rmtree(no_info / ".git" / "info")
    (own / ".git" / "info").mkdir(exist_ok=True)
    (own / ".git" / "info" / "exclude").write_bytes(b"*.scratch")
    decoy_exclude = decoy / ".git" / "info" / "exclude"
    decoy_before = decoy_exclude.read_bytes() if decoy_exclude.is_file() else None
    gh, _ = _gh_and_work(tmp_path)
    (gh / "issues.json").write_text(json.dumps([{
        "number": 7, "title": "issue 7", "author_association": "OWNER", "labels": [{"name": "ready-for-agent"}], "state": "OPEN", "body": ""}]))

    ran = []
    real_popen = subprocess.Popen

    def popen(args, *rest, **kwargs):
        if pathlib.Path(args[0]).name != "supervise.sh":
            return real_popen(args, *rest, **kwargs)
        sup = FakeSupervisor(args)
        sup.exit(0)
        ran.append(pathlib.Path.cwd().name)
        os.makedirs(".tdd", exist_ok=True)
        (pathlib.Path(".tdd") / "conductor-7.log").write_text("")
        return sup

    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

    statuses = {}
    for where in (fresh, no_info, own, own):
        code, out, err = run_cli(parallel_conductors, [], env={"VERI_GH_JSON": str(gh)}, cwd=where)
        assert code == 0, (where.name, out, err)
        statuses[where.name] = git("status", "--porcelain", cwd=where)

    assert ran == ["fresh", "no-info", "own", "own"]
    assert statuses == {"fresh": "", "no-info": "", "own": ""}
    assert (own / ".git" / "info" / "exclude").read_bytes() == b"*.scratch\n.tdd/*\n"
    assert (decoy_exclude.read_bytes() if decoy_exclude.is_file() else None) == decoy_before
    assert [p.name for p in decoy.rglob("*") if ".git" not in p.parts] == []


@pytest.mark.process("parallel-conductors.sh supervising a real conductor, run through a symlink to the skills directory")
@pytest.mark.tree_audit("every directory under skills/tdd/ but tests/")
def test_a_launch_run_through_a_symlink_to_the_skills_directory_from_another_cwd_answers_as_it_does_in_place_and_prints_no_leaf_role_refusal(
        tmp_path):
    copy = tmp_path / "copy" / "skills"
    shutil.copytree(SCRIPTS.parent, copy / "tdd", symlinks=True, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (tmp_path / "skills").symlink_to(copy, target_is_directory=True)
    gh, _ = _gh_and_work(tmp_path)
    (gh / "issues.json").write_text(json.dumps([{
        "number": 7, "title": "issue 7", "author_association": "OWNER", "labels": [{"name": "ready-for-agent"}], "state": "OPEN",
        "body": "## Blocked by\n\nNone.\n"}]))
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
n="$(sed -n 's/^Solve issue #\\([0-9]*\\) .*/\\1/p')"
echo "start $n" >> "$VERI_STUB_RECORD"
printf '{"body": "Closes #%s", "isCrossRepository": false, "state": "OPEN", "isDraft": false, "url": "https://example.test/pull/%s"}\\n' "$n" "$n" >> "GH/prs.lines"
printf '[%s]\\n' "$(paste -sd, "GH/prs.lines")" > "GH/prs.json"
mkdir -p ".tdd/wt/$n/.tdd"
echo '{"event": "done"}' >> ".tdd/wt/$n/.tdd/events.jsonl"
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"ok"}'
""".replace("GH", str(gh)))
    claude.chmod(0o755)
    env = {name: value for name, value in os.environ.items() if not name.startswith(("VERI_", "CLAUDE_"))}

    answers = {}
    for shape, launcher in (("in-place", copy / "tdd" / "scripts" / "parallel-conductors.sh"),
                            ("symlink", tmp_path / "skills" / "tdd" / "scripts" / "parallel-conductors.sh")):
        repo = tmp_path / shape
        subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                        "--allow-empty", "-m", "init"], check=True)
        (gh / "prs.lines").write_text("")
        (gh / "prs.json").write_text("[]\n")
        record = tmp_path / ("record-" + shape)
        ran = subprocess.run([str(launcher)], cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             env={**env, "VERI_GH_JSON": str(gh), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.05", "VERI_MIN_FREE_GB": "0",
                                  "VERI_STUB_RECORD": str(record)})
        output = ran.stdout + ran.stderr
        report = [line for line in output.splitlines() if line.startswith(("#", "stopped: "))]
        answers[shape] = (ran.returncode, report, (repo / ".tdd" / "parallel.exit").read_text().strip(),
                          record.read_text() if record.exists() else None,
                          [line for line in output.splitlines() if "leaf-role:" in line],
                          [json.loads(line).get("event")
                           for line in (repo / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl").read_text().splitlines()])

    assert answers["in-place"] == (0, ["#7 \u2014 done https://example.test/pull/7", "stopped: nothing solvable"],
                                   "0", "start 7\n", [], ["conductor-start", "done"])
    assert answers["symlink"] == answers["in-place"]


@pytest.mark.process("parallel-conductors.sh supervising a real conductor in place")
@pytest.mark.tree_audit("every directory under skills/tdd/ but tests/")
def test_an_in_place_launch_leaves_the_conductors_event_log_holding_done_for_the_issue_it_solved_2814(tmp_path):
    copy = tmp_path / "copy" / "skills"
    shutil.copytree(SCRIPTS.parent, copy / "tdd", symlinks=True, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    gh, _ = _gh_and_work(tmp_path)
    (gh / "issues.json").write_text(json.dumps([{
        "number": 7, "title": "issue 7", "author_association": "OWNER", "labels": [{"name": "ready-for-agent"}], "state": "OPEN",
        "body": "## Blocked by\n\nNone.\n"}]))
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
n="$(sed -n 's/^Solve issue #\\([0-9]*\\) .*/\\1/p')"
printf '{"body": "Closes #%s", "isCrossRepository": false, "state": "OPEN", "isDraft": false, "url": "https://example.test/pull/%s"}\\n' "$n" "$n" >> "GH/prs.lines"
printf '[%s]\\n' "$(paste -sd, "GH/prs.lines")" > "GH/prs.json"
mkdir -p ".tdd/wt/$n/.tdd"
echo '{"event": "done"}' >> ".tdd/wt/$n/.tdd/events.jsonl"
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"ok"}'
""".replace("GH", str(gh)))
    claude.chmod(0o755)
    (gh / "prs.lines").write_text("")
    repo = tmp_path / "in-place"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                    "--allow-empty", "-m", "init"], check=True)
    env = {name: value for name, value in os.environ.items() if not name.startswith(("VERI_", "CLAUDE_"))}
    ran = subprocess.run([str(copy / "tdd" / "scripts" / "parallel-conductors.sh")], cwd=repo,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         env={**env, "VERI_GH_JSON": str(gh), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.05", "VERI_MIN_FREE_GB": "0"})
    log = repo / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    assert (log.exists(), ran.returncode) == (True, 0), ran.stdout + ran.stderr
    assert [json.loads(line).get("event") for line in log.read_text().splitlines()] == ["conductor-start", "done"]


@pytest.mark.process("parallel-conductors.sh supervising a real conductor in place on a filesystem short of free space")
@pytest.mark.tree_audit("every directory under skills/tdd/ but tests/")
def test_an_in_place_launch_on_a_short_filesystem_with_the_environment_stripped_of_veri_variables_still_leaves_done_in_the_event_log_2900(tmp_path):
    copy = tmp_path / "copy" / "skills"
    shutil.copytree(SCRIPTS.parent, copy / "tdd", symlinks=True, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    gh, _ = _gh_and_work(tmp_path)
    (gh / "issues.json").write_text(json.dumps([{
        "number": 7, "title": "issue 7", "author_association": "OWNER", "labels": [{"name": "ready-for-agent"}], "state": "OPEN",
        "body": "## Blocked by\n\nNone.\n"}]))
    claude = tmp_path / "claude"
    claude.write_text("""#!/bin/sh
n="$(sed -n 's/^Solve issue #\\([0-9]*\\) .*/\\1/p')"
printf '{"body": "Closes #%s", "isCrossRepository": false, "state": "OPEN", "isDraft": false, "url": "https://example.test/pull/%s"}\\n' "$n" "$n" >> "GH/prs.lines"
printf '[%s]\\n' "$(paste -sd, "GH/prs.lines")" > "GH/prs.json"
mkdir -p ".tdd/wt/$n/.tdd"
echo '{"event": "done"}' >> ".tdd/wt/$n/.tdd/events.jsonl"
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"ok"}'
""".replace("GH", str(gh)))
    claude.chmod(0o755)
    (gh / "prs.lines").write_text("")
    short = tmp_path / "short"
    short.mkdir()
    (short / "sitecustomize.py").write_text(
        "import collections, shutil\n"
        "shutil.disk_usage = lambda path: collections.namedtuple('usage', 'total used free')(2 ** 40, 2 ** 40 - 2 ** 30, 2 ** 30)\n")
    repo = tmp_path / "in-place"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                    "--allow-empty", "-m", "init"], check=True)
    env = {name: value for name, value in os.environ.items() if not name.startswith(("VERI_", "CLAUDE_"))}
    ran = subprocess.run([str(copy / "tdd" / "scripts" / "parallel-conductors.sh")], cwd=repo,
                         stdin=subprocess.DEVNULL, capture_output=True, text=True,
                         env={**env, "VERI_GH_JSON": str(gh), "CLAUDE_BIN": str(claude), "VERI_POLL": "0.05", "VERI_MIN_FREE_GB": "0",
                              "PYTHONPATH": str(short)})
    log = repo / ".tdd" / "wt" / "7" / ".tdd" / "events.jsonl"
    assert (log.exists(), ran.returncode) == (True, 0), ran.stdout + ran.stderr
    assert [json.loads(line).get("event") for line in log.read_text().splitlines()] == ["conductor-start", "done"]


def test_a_resumed_conductor_launch_keeps_the_earlier_session_s_log_while_its_context_watch_reads_only_the_new_session(
        capsys, monkeypatch, tmp_path, parallel_conductors):
    monkeypatch.chdir(tmp_path)
    log = tmp_path / ".tdd" / "conductor-7.log"
    log.parent.mkdir()

    def assistant(read, creation):
        return b'{"type":"assistant","message":{"usage":{"cache_creation_input_tokens":%d,"cache_read_input_tokens":%d}}}\n' % (
            creation, read)

    earlier = assistant(100, 1)
    log.write_bytes(earlier)
    monkeypatch.setattr(subprocess, "Popen", lambda args, **kwargs: FakeSupervisor(args))

    conductor = parallel_conductors._Conductor("7")
    with open(log, "ab") as f:
        f.write(assistant(200, 2))
    conductor.follow()
    out, _ = capsys.readouterr()

    assert (log.read_bytes().startswith(earlier), [line for line in out.splitlines() if line.startswith("context ")]) == (
        True, ["context 7 202"])
