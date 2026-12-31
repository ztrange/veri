"""merge-lock.sh through the real /bin/sh shim."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2]


@pytest.mark.process("merge-lock.sh run as the /bin/sh shim it is")
def test_merge_lock_sh_with_no_argument_prints_a_usage_line_naming_take_release_and_holder_and_exits_2():
    done = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh")], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert (done.returncode, all(verb in done.stderr for verb in ("take", "release", "holder"))) == (2, True)


@pytest.mark.process("two merge-lock.sh take shims racing for one lock in a scratch repository")
def test_two_takers_racing_for_a_free_lock_end_with_one_holding_it_and_the_other_waiting_until_the_winners_release(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    env = {**os.environ, "VERI_MERGE_LOCK_POLL": "0.05"}
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    pids = {"a": str(os.getpid()), "b": str(sleeper.pid)}

    def shim(*args, wait=True):
        cmd = ["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args]
        kw = dict(cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                  stderr=subprocess.PIPE, text=True)
        return subprocess.run(cmd, **kw) if wait else subprocess.Popen(cmd, **kw)

    takers = {k: shim("take", "--pid", pid, wait=False) for k, pid in pids.items()}
    try:
        deadline = time.monotonic() + 10
        while all(t.poll() is None for t in takers.values()) and time.monotonic() < deadline:
            time.sleep(0.02)
        time.sleep(0.5)
        winner = next((k for k, t in takers.items() if t.returncode == 0), "a")
        loser = "b" if winner == "a" else "a"
        waiting = takers[loser].poll() is None
        released = shim("release", "--pid", pids[winner])
        try:
            takers[loser].wait(timeout=10)
        except subprocess.TimeoutExpired:
            takers[loser].kill()
        held = shim("holder")
        assert (takers[winner].returncode, waiting, released.returncode, takers[loser].returncode,
                pids[loser] in held.stdout.split()) == (0, True, 0, 0, True)
    finally:
        for t in takers.values():
            if t.poll() is None:
                t.kill()
            t.communicate()
        sleeper.kill()
        sleeper.wait()


@pytest.mark.process("a merge-lock.sh take shim blocked reading a holder record that its release removes, in a scratch repository")
def test_2381_take_waiting_on_a_held_lock_whose_release_removes_it_mid_read_exits_0_holding_the_lock(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    lock = tmp_path / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    record = lock / "holder"
    os.mkfifo(record)
    env = {**os.environ, "VERI_MERGE_LOCK_POLL": "0.05"}
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    taker = subprocess.Popen(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(sleeper.pid)],
                             cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.monotonic() + 20
        writer = None
        while writer is None and taker.poll() is None and time.monotonic() < deadline:
            try:
                writer = os.open(record, os.O_WRONLY | os.O_NONBLOCK)
            except OSError:
                time.sleep(0.02)
        if writer is not None:
            subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "release", "--force"],
                           cwd=tmp_path, env=env, stdin=subprocess.DEVNULL, capture_output=True, check=True)
            os.close(writer)
        try:
            taker.wait(timeout=10)
        except subprocess.TimeoutExpired:
            taker.kill()
        held = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "holder"], cwd=tmp_path, env=env,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
        assert (taker.returncode, str(sleeper.pid) in held.stdout.split()) == (0, True)
    finally:
        if taker.poll() is None:
            taker.kill()
        taker.communicate()
        sleeper.kill()
        sleeper.wait()


@pytest.mark.process("a merge-lock.sh take shim run against a lock whose holder pid is dead, in a scratch repository")
def test_take_on_a_dead_holder_exits_2_at_once_naming_release_force_with_the_lock_and_record_in_place_and_no_staging_directory_left(
        tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q", "-b", "main"], check=True)
    env = {**os.environ, "VERI_MERGE_LOCK_POLL": "600"}
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    lock = repo / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    text = f"{child.pid} {socket.gethostname()} gone\n"
    (lock / "holder").write_text(text)
    taker = subprocess.Popen(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(os.getpid())],
                             cwd=repo, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True)
    try:
        taker.wait(timeout=10)
    except subprocess.TimeoutExpired:
        taker.kill()
    _, err = taker.communicate()
    lines = err.splitlines()
    assert (taker.returncode, len(lines), err.startswith("stale lock: " + text.strip()),
            "merge-lock.sh release --force" in err, (lock / "holder").read_text(),
            sorted(p.name for p in (repo / ".tdd").glob(".merge.lock.*"))) == (2, 1, True, True, text, [])


@pytest.mark.process("merge-lock.sh take and holder as two separate shims in a scratch repository")
def test_take_with_pid_of_a_long_lived_process_keeps_the_lock_live_for_a_holder_run_in_a_later_shell(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])

    def shim(*args):
        return subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=tmp_path,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True)

    try:
        taken = shim("take", "--pid", str(sleeper.pid))
        held = shim("holder")
        assert (taken.returncode, held.returncode, str(sleeper.pid) in held.stdout.split()) == (0, 0, True)
    finally:
        sleeper.kill()
        sleeper.wait()


@pytest.mark.process("merge-lock.sh gate running a real command that exits 1 against a held lock in a scratch repository")
def test_2245_gate_running_a_command_that_exits_1_exits_1_and_releases_the_lock_so_a_second_take_gets_it_at_once(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    env = {**os.environ, "VERI_MERGE_LOCK_POLL": "0.05"}
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])

    def shim(*args, **kw):
        return subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=tmp_path, env=env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, **kw)

    try:
        taken = shim("take", "--pid", str(os.getpid()))
        gated = shim("gate", "--pid", str(os.getpid()), "--", sys.executable, "-c", "raise SystemExit(1)")
        held = shim("holder")
        second = shim("take", "--pid", str(sleeper.pid), timeout=5)
        assert (taken.returncode, gated.returncode, held.returncode, second.returncode) == (0, 1, 3, 0)
    finally:
        sleeper.kill()
        sleeper.wait()


@pytest.mark.process("merge-lock.sh gate running real commands that exit 0 and 3, and malformed gate calls, in scratch repositories")
def test_2245_gate_keeps_the_lock_held_when_the_command_exits_0_or_3_and_refuses_a_call_missing_pid_or_command_with_2(
        tmp_path):
    held_repo, bare_repo = tmp_path / "held", tmp_path / "bare"
    for repo in (held_repo, bare_repo):
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q", "-b", "main"], check=True)
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])

    def shim(repo, *args):
        return subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=repo,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    try:
        pid = str(sleeper.pid)
        assert shim(held_repo, "take", "--pid", pid).returncode == 0
        results = []
        for code in (0, 3):
            gated = shim(held_repo, "gate", "--pid", pid, "--", sys.executable, "-c", f"raise SystemExit({code})")
            held = shim(held_repo, "holder")
            results.append((gated.returncode, held.returncode, pid in held.stdout.split()))
        no_pid = shim(bare_repo, "gate", "--", sys.executable, "-c", "raise SystemExit(0)")
        no_cmd = shim(bare_repo, "gate", "--pid", pid)
        no_cmd_after_dashes = shim(bare_repo, "gate", "--pid", pid, "--")
        assert results == [(0, 0, True), (3, 0, True)]
        assert (no_pid.returncode, no_cmd.returncode, no_cmd_after_dashes.returncode) == (2, 2, 2)
        assert not (bare_repo / ".tdd" / "merge.lock").exists()
    finally:
        sleeper.kill()
        sleeper.wait()


@pytest.mark.process("merge-lock.sh gate --keep running a real command that exits 1 against a held lock in a scratch repository")
def test_2245_gate_keep_running_a_command_that_exits_1_exits_1_keeps_the_lock_for_its_pid_and_names_release_force_on_stderr(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    pid = str(os.getpid())

    def shim(*args):
        return subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=tmp_path,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    taken = shim("take", "--pid", pid)
    gated = shim("gate", "--keep", "--pid", pid, "--", sys.executable, "-c", "raise SystemExit(1)")
    held = shim("holder")
    assert (taken.returncode, gated.returncode, held.returncode, pid in held.stdout.split(),
            "release --force" in gated.stderr) == (0, 1, 0, True, True)


@pytest.mark.process("merge-lock.sh gate --pid of a non-holder running a real command that exits 1 against a lock held by another live pid")
def test_2245_gate_with_a_pid_that_does_not_hold_the_lock_running_a_command_that_exits_1_exits_nonzero_and_leaves_the_lock_held_by_its_holder(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])

    def shim(*args):
        return subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=tmp_path,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    try:
        holder = str(sleeper.pid)
        taken = shim("take", "--pid", holder)
        gated = shim("gate", "--pid", str(os.getpid()), "--", sys.executable, "-c", "raise SystemExit(1)")
        held = shim("holder")
        assert (taken.returncode, gated.returncode != 0, held.returncode, holder in held.stdout.split()) == (
            0, True, 0, True)
    finally:
        sleeper.kill()
        sleeper.wait()


@pytest.mark.process("merge-lock.sh gate called with --pid only after the -- against a held lock in a scratch repository")
def test_2245_gate_with_pid_only_after_the_double_dash_exits_2_naming_usage_runs_nothing_and_leaves_the_lock_held(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)
    pid = str(os.getpid())
    marker = tmp_path / "ran"

    def shim(*args):
        return subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=tmp_path,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    taken = shim("take", "--pid", pid)
    gated = shim("gate", "--", sys.executable, "-c", f"open({str(marker)!r}, 'w'); raise SystemExit(1)",
                 "--pid", pid)
    held = shim("holder")
    assert (taken.returncode, gated.returncode, "usage" in gated.stderr.lower(), marker.exists(),
            held.returncode, pid in held.stdout.split()) == (0, 2, True, False, 0, True)


@pytest.mark.process("merge-lock.sh gate called with --pid and no command in a scratch repository")
def test_2374_gate_with_pid_and_no_command_exits_2_with_the_gate_usage_line_and_no_traceback_and_creates_no_tdd(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)

    gated = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "gate", "--pid", "1"], cwd=tmp_path,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (gated.returncode, "usage: merge-lock.sh gate" in gated.stderr, "Traceback" in gated.stderr,
            (tmp_path / ".tdd").exists()) == (2, True, False, False)


@pytest.mark.process("merge-lock.sh gate called with --pid and a -- followed by no command in a scratch repository")
def test_2374_gate_with_pid_and_a_double_dash_but_no_command_exits_2_with_the_gate_usage_line_and_no_traceback_and_creates_no_tdd(
        tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q", "-b", "main"], check=True)

    gated = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "gate", "--pid", "1", "--"], cwd=tmp_path,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (gated.returncode, "usage: merge-lock.sh gate" in gated.stderr, "Traceback" in gated.stderr,
            (tmp_path / ".tdd").exists()) == (2, True, False, False)


@pytest.mark.process("merge-lock.sh take and git in a scratch submodule checkout")
def test_merge_lock_sh_take_in_a_submodule_checkout_takes_the_lock_of_that_checkout_6671(tmp_path):
    library, superproject = tmp_path / "library", tmp_path / "super"
    for repo in (library, superproject):
        repo.mkdir()
    identity = ["-c", "user.name=t", "-c", "user.email=t@t"]
    for repo, args in ((library, ["init", "-q"]), (library, [*identity, "commit", "-q", "--allow-empty", "-m", "i"]),
                       (superproject, ["init", "-q"]),
                       (superproject, ["-c", "protocol.file.allow=always", "submodule", "add", "-q", str(library), "lib/sub"])):
        subprocess.run(["git", *args], cwd=repo, check=True, stdin=subprocess.DEVNULL, capture_output=True)
    checkout = superproject / "lib" / "sub"

    taken = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(os.getpid())], cwd=checkout,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (taken.returncode, (checkout / ".tdd" / "merge.lock" / "holder").is_file()) == (0, True)


@pytest.mark.process("merge-lock.sh take and git in a scratch --separate-git-dir checkout")
def test_merge_lock_sh_take_with_a_separate_git_dir_named_dot_git_elsewhere_takes_the_lock_of_the_checkout_6671(
        tmp_path):
    checkout, elsewhere = tmp_path / "sep", tmp_path / "elsewhere"
    elsewhere.mkdir()
    subprocess.run(["git", "init", "-q", "--separate-git-dir", str(elsewhere / ".git"), str(checkout)], cwd=tmp_path, check=True,
                   stdin=subprocess.DEVNULL, capture_output=True)

    taken = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(os.getpid())], cwd=checkout,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (taken.returncode, (checkout / ".tdd" / "merge.lock" / "holder").is_file(),
            (elsewhere / ".tdd").exists()) == (0, True, False)


@pytest.mark.process("merge-lock.sh release and takeover and git in a scratch checkout whose .git is a file")
@pytest.mark.parametrize("layout", ["submodule", "separate-git-dir"])
@pytest.mark.parametrize("verb", ["release", "takeover"])
def test_merge_lock_sh_removes_the_holders_token_from_the_git_common_dir_when_dot_git_is_a_file_6671(
        tmp_path, layout, verb):
    def git(cwd, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "protocol.file.allow=always", *args],
                       cwd=cwd, check=True, stdin=subprocess.DEVNULL, capture_output=True)

    if layout == "submodule":
        git(tmp_path, "init", "-q", "library")
        git(tmp_path / "library", "commit", "-q", "--allow-empty", "-m", "i")
        git(tmp_path, "init", "-q", "super")
        git(tmp_path / "super", "submodule", "add", "-q", str(tmp_path / "library"), "lib/sub")
        checkout, common = tmp_path / "super" / "lib" / "sub", tmp_path / "super" / ".git" / "modules" / "lib" / "sub"
    else:
        git(tmp_path, "init", "-q", "--separate-git-dir", str(tmp_path / "sepgit"), "sep")
        checkout, common = tmp_path / "sep", tmp_path / "sepgit"
    if verb == "release":
        holder, args = os.getpid(), ["release", "--pid", str(os.getpid()), "--owner", "tok"]
    else:
        child = subprocess.Popen([sys.executable, "-c", "pass"])
        child.wait()
        holder, args = child.pid, ["take", "--pid", str(os.getpid()), "--pr", "7", "--worktree", str(checkout)]
    lock = checkout / ".tdd" / "merge.lock"
    lock.mkdir(parents=True)
    (lock / "holder").write_text(f"{holder} {socket.gethostname()} gone tok pr=7\n")
    token = common / "veri-merge-7.token"
    token.write_text("tok\n")

    done = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), *args], cwd=checkout,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (done.returncode, token.exists()) == (0, False)


@pytest.mark.process("merge-lock.sh take and git in a linked worktree of a scratch bare repository")
def test_merge_lock_sh_take_in_a_linked_worktree_of_a_bare_repository_exits_2_and_creates_no_tdd_beside_it_6671(
        tmp_path):
    def git(cwd, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                       stdin=subprocess.DEVNULL, capture_output=True)

    git(tmp_path, "init", "-q", "source")
    git(tmp_path / "source", "commit", "-q", "--allow-empty", "-m", "i")
    git(tmp_path, "clone", "-q", "--bare", "source", "bare.git")
    linked = tmp_path / "bwt"
    git(tmp_path / "bare.git", "worktree", "add", "-q", str(linked), "-b", "r")

    taken = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(os.getpid())], cwd=linked,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (taken.returncode, "main working tree cannot be found" in taken.stderr,
            (tmp_path / ".tdd").exists(), (tmp_path / "bare.git" / ".tdd").exists()) == (2, True, False, False)


@pytest.mark.process("merge-lock.sh take and git two levels below a scratch checkout whose .git is a file")
@pytest.mark.parametrize("layout", ["submodule", "separate-git-dir"])
def test_merge_lock_sh_take_two_levels_below_a_checkout_whose_dot_git_is_a_file_takes_the_lock_of_the_checkout_6671(
        tmp_path, layout):
    def git(cwd, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "protocol.file.allow=always", *args],
                       cwd=cwd, check=True, stdin=subprocess.DEVNULL, capture_output=True)

    if layout == "submodule":
        git(tmp_path, "init", "-q", "library")
        git(tmp_path / "library", "commit", "-q", "--allow-empty", "-m", "i")
        git(tmp_path, "init", "-q", "super")
        git(tmp_path / "super", "submodule", "add", "-q", str(tmp_path / "library"), "lib/sub")
        checkout = tmp_path / "super" / "lib" / "sub"
    else:
        (tmp_path / "elsewhere").mkdir()
        git(tmp_path, "init", "-q", "--separate-git-dir", str(tmp_path / "elsewhere" / ".git"), "sep")
        checkout = tmp_path / "sep"
    below = checkout / "one" / "two"
    below.mkdir(parents=True)

    taken = subprocess.run(["/bin/sh", str(SCRIPTS / "merge-lock.sh"), "take", "--pid", str(os.getpid())], cwd=below,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)

    assert (taken.returncode, (checkout / ".tdd" / "merge.lock" / "holder").is_file()) == (0, True)
