"""The leaf's process tree as `ps` and `pgrep` show it: finding it, signalling it and reading its CPU time."""
import os
import signal
import subprocess
import time

from pid_file import ps_env, same_start


def captured(*args):
    return subprocess.run(list(args), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)


def answered(*args):
    done = captured(*args)
    return done.stdout.rstrip("\n") if done.returncode == 0 else None


def descendants(pid):
    return walk_down(pid, [line.split() for line in captured("ps", "-A", "-o", "pid=,ppid=").stdout.splitlines()])


def walk_down(pid, rows):
    children = {}
    for child, parent in rows:
        children.setdefault(int(parent), []).append(int(child))
    found, frontier = [], [pid]
    while frontier:
        below = children.get(frontier.pop(), [])
        found.extend(below)
        frontier.extend(below)
    return found


def signalled(kill, pid, sig, ignored):
    try:
        kill(pid, sig)
    except ignored:
        return False
    return True


def signal_tree(pid, sig):
    for descendant in descendants(pid):
        signalled(os.kill, descendant, sig, OSError)
    if not signalled(os.killpg, pid, sig, OSError):
        signalled(os.kill, pid, sig, OSError)


def group_alive(pgid):
    return bool(answered("pgrep", "-g", str(pgid)))


def descendant_starts(pid):
    """The descendants of <pid> outside its process group, each with the start time `ps -o lstart=` prints for it."""
    try:
        done = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,pgid=,lstart="], stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, env=ps_env())
    except OSError:
        return {}
    rows = [fields for fields in (line.split(None, 3) for line in done.stdout.splitlines()) if len(fields) == 4]
    children = {}
    for child, parent, group, started in rows:
        children.setdefault(parent, []).append((child, group, started.strip()))
    found, frontier = {}, [str(pid)]
    while frontier:
        for child, group, started in children.get(frontier.pop(), []):
            if group != str(pid):
                found[int(child)] = started
            frontier.append(child)
    return found


def end_seen(seen, kill_poll):
    live = [pid for pid, started in seen.items() if same_start(started, pid)]
    for pid in live:
        signalled(os.kill, pid, signal.SIGTERM, OSError)
    for _ in range(5):
        live = [pid for pid in live if same_start(seen[pid], pid)]
        if not live:
            return
        time.sleep(kill_poll)
    for pid in live:
        signalled(os.kill, pid, signal.SIGKILL, OSError)


def kill_tree(leaf, kill_poll):
    signal_tree(leaf.pid, signal.SIGTERM)
    for _ in range(5):
        if leaf.poll() is not None and not group_alive(leaf.pid):
            return
        time.sleep(kill_poll)
    signal_tree(leaf.pid, signal.SIGKILL)


def cpu_seconds(field):
    days, _, clock = field.rpartition("-")
    return int(days or "0", 10) * 86400 + sum(float(part) * 60 ** i
                                              for i, part in enumerate(reversed(clock.split(":"))))


def tree_cpu_seconds(pid):
    done = captured("ps", "-A", "-o", "pid=,ppid=,time=,comm=")
    rows = [fields for fields in (line.split(None, 3) for line in done.stdout.splitlines()) if len(fields) == 4]
    found = walk_down(pid, [fields[:2] for fields in rows])
    spent = {int(child): cpu_seconds(cpu) for child, _, cpu, comm in rows if os.path.basename(comm) != "claude"}
    return sum(spent.get(child, 0) for child in found) if found else None
