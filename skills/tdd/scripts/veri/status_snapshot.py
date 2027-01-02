"""The status snapshot and refresh readers: the report cache, the last-status file, the refresh of a stale snapshot."""
import calendar
import glob
import json
import os
import re
import subprocess
import time

import paths
import pid_file
import run_dir
import tunables
from event_fields import launch_sums
from journal_files import journals

ISO_UTC = "%Y-%m-%dT%H:%M:%SZ"
REPORT_CACHE = "report-cache.sh"


def read_snapshot():
    with open(run_dir.main_file(run_dir.main_tree(missing=""), "report-cache.json")) as f:
        return json.load(f)


def snapshot_time():
    return calendar.timegm(time.strptime(read_snapshot()["fetched_at"], ISO_UTC))


def snapshot_age():
    return time.time() - snapshot_time()


def local_hhmm(epoch):
    return time.strftime("%H:%M", time.localtime(epoch))


def snapshot_line():
    try:
        age = snapshot_age()
    except OSError:
        return "no snapshot"
    minutes = int(age) // 60
    return "snapshot %dh %dm old, fetched %s" % (divmod(minutes, 60) + (local_hhmm(snapshot_time()),))


def eta_range(count):
    walls = []
    for _path, events in journals():
        done = [i for i, e in enumerate(events) if e.get("event") == "done"]
        if done:
            walls.append(launch_sums(events[:done[-1] + 1])[0])
    if len(walls) < 3:
        return "no rate yet"
    import statistics
    low, _mid, high = statistics.quantiles(walls, n=4, method="inclusive")
    return "%s–%s" % tuple("%dh %dm" % divmod(int(w * count) // 60, 60) for w in (low, high))


def status_last_path():
    return run_dir.main_file(run_dir.main_tree(missing=""), "status-last")


def status_last():
    try:
        with open(status_last_path()) as f:
            return json.load(f)
    except OSError:
        return None


def status_last_queue():
    return (status_last() or {}).get("queue", {})


def status_last_time():
    last = status_last()
    return None if last is None else calendar.timegm(time.strptime(last["time"], ISO_UTC))


PRINTED_FIELD_MAX = 300


def opted_in_issues():
    label = tunables.get("VERI_LABEL")
    issues = read_snapshot()["issues"]
    return label, issues, [i for i in issues if i["state"] == "OPEN" and label in [x["name"] for x in i["labels"]]]


def queue_counts():
    try:
        label, issues, opted_in = opted_in_issues()
    except OSError:
        return ""
    state = {i["number"]: i["state"] for i in issues}
    text = "\n%d %s" % (len(opted_in), label)
    last = status_last_queue()
    if label in last:
        text += " %+d" % (len(opted_in) - last[label])
    if opted_in:
        text += "\nETA " + eta_range(len(opted_in))
    for i in opted_in:
        for b in i["blockedBy"]:
            if state.get(b) == "OPEN":
                text += "\n#%d blocked by #%d" % (i["number"], b)
    return text


def printed_field(text):
    """A decision log field as the report prints it: each character that does not print (a newline, an escape) written
    as its Python escape, so a record stays one line and draws nothing; cut at PRINTED_FIELD_MAX, the cut shown by …."""
    text = "".join(c if c.isprintable() else repr(c)[1:-1] for c in text)
    return text if len(text) <= PRINTED_FIELD_MAX else text[:PRINTED_FIELD_MAX] + "…"


def unjournaled_notes():
    from pid_file import recorded_alive
    seen = {os.path.basename(p)[:-len(".jsonl")] for p, _ in journals()}
    notes = []
    for wt in sorted(glob.glob(os.path.join(run_dir.worktrees(run_dir.main_tree(missing="")), "*"))):
        n = os.path.basename(wt)
        if n not in seen and recorded_alive(wt):
            notes.append("\nNote: #%s is running with no journal" % n)
    return "".join(notes)


def refresh_running():
    pids = pid_file.pids_matching("%s refresh" % REPORT_CACHE)
    if not pids:
        return False
    own = os.path.join(paths.resolved_scripts_of(__file__), REPORT_CACHE)
    listing = pid_file.commands_of(pids)
    for m in re.finditer(r"(\S*/%s) refresh" % re.escape(REPORT_CACHE), listing):
        if m.group(1) == own:
            return True
    return False


def refresh_if_stale():
    try:
        age = snapshot_age()
    except OSError:
        return
    if age > int(tunables.get("VERI_SNAPSHOT_MAX_AGE")) and not refresh_running():
        script = os.path.join(paths.resolved_scripts_of(__file__), REPORT_CACHE)
        subprocess.Popen([script, "refresh"], start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def zone_line():
    now = time.localtime(time.time())
    since = status_last_time()
    window = "" if since is None else "%s → %s " % (local_hhmm(since), local_hhmm(time.time()))
    minutes = abs(now.tm_gmtoff) // 60 % 60
    offset = "%d%s" % (abs(now.tm_gmtoff) // 3600, ":%02d" % minutes if minutes else "")
    return window + "%s (UTC%s%s)" % (now.tm_zone, "−" if now.tm_gmtoff < 0 else "+", offset)
