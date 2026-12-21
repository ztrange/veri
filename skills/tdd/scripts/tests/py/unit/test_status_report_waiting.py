"""Small cases for veri.status --report: Waiting lists the bails since status-last."""
import importlib
import json


def main_log_answer(log):
    """A git command naming main reads <log>; any other git command reads nothing."""
    return lambda line, **_: (0, log if "main" in line.split() else "", "")


def test_2750_report_waiting_lists_each_bail_since_status_last_with_its_cause(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "status-last").write_text(json.dumps({"time": "2026-11-02T10:00:00Z", "queue": {}}))

    def journal(number, ts, cause):
        events = [{"ts": ts - 50, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
                  {"ts": ts, "awake": 50, "event": "bail", "cause": cause}]
        (runs / ("%d.jsonl" % number)).write_text("".join(json.dumps(e) + "\n" for e in events))
    journal(2750, 1793700000, "needs-user")
    journal(2751, 1793500000, "stuck")
    fake_processes.answers({}, default=(0, "", ""))

    code, out, _ = run_cli(status, ["--report"])

    lines = [line.strip() for line in out.splitlines() if not line.strip().startswith("preflight refusals:")]
    waiting = lines[lines.index("Waiting") + 1:]
    assert (code, [line.split()[:2] for line in waiting if line]) == (0, [["#2750", "needs-user"]]), waiting


def test_2750_report_waiting_lists_every_bail_when_there_is_no_status_last(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()

    def journal(number, ts, cause):
        events = [{"ts": ts - 50, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
                  {"ts": ts, "awake": 50, "event": "bail", "cause": cause}]
        (runs / ("%d.jsonl" % number)).write_text("".join(json.dumps(e) + "\n" for e in events))
    journal(2750, 1793700000, "needs-user")
    journal(2751, 1793500000, "stuck")
    fake_processes.answers({}, default=(0, "", ""))

    code, out, err = run_cli(status, ["--report"])

    assert code == 0, err

    lines = [line.strip() for line in out.splitlines() if not line.strip().startswith("preflight refusals:")]
    waiting = lines[lines.index("Waiting") + 1:]
    assert (code, [line.split()[:2] for line in waiting if line]) == (0, [["#2750", "needs-user"], ["#2751", "stuck"]]), waiting


def test_2750_report_waiting_lists_each_pr_ready_to_merge(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()

    def journal(number, pr, merged):
        events = [{"ts": 1793600000, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
                  {"ts": 1793600050, "awake": 50, "event": "done", "pr": pr}]
        if merged:
            events.append({"ts": 1793600100, "awake": 100, "event": "merged"})
        (runs / ("%d.jsonl" % number)).write_text("".join(json.dumps(e) + "\n" for e in events))
    journal(2750, 99, False)
    journal(2751, 98, True)
    fake_processes.answers({}, default=(0, "", ""))

    code, out, err = run_cli(status, ["--report"])

    lines = [line.strip() for line in out.splitlines()]
    waiting = [line for line in lines[lines.index("Waiting") + 1:] if line.startswith("#")]
    assert (code, [(line.split()[0], "99" in line) for line in waiting]) == (0, [("#2750", True)]), (waiting, err)


def test_2750_report_waiting_names_the_latest_pr_after_the_last_merged_and_skips_done_without_pr(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    events = [{"event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
              {"event": "done", "pr": 41},
              {"event": "merged"},
              {"event": "done", "pr": 42},
              {"event": "done"}]
    lines = [dict(e, ts=1793600000 + 10 * i, awake=10 * i) for i, e in enumerate(events)]
    (runs / "2750.jsonl").write_text("".join(json.dumps(e) + "\n" for e in lines))
    fake_processes.answers({}, default=(0, "", ""))

    code, out, err = run_cli(status, ["--report"])

    out_lines = [line.strip() for line in out.splitlines()]
    waiting = [line for line in out_lines[out_lines.index("Waiting") + 1:] if line.startswith("#")]
    assert (code, [(line.split()[0], "42" in line, "41" in line) for line in waiting]) == (0, [("#2750", True, False)]), (waiting, err)


def test_3250_report_waiting_skips_a_pr_whose_issue_subject_is_on_local_main_without_a_merged_event(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    events = [{"ts": 1793600000, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
              {"ts": 1793600050, "awake": 50, "event": "done", "pr": 99}]
    (runs / "2750.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    fake_processes.answers({"": (0, "", ""), "git ": main_log_answer("fix: something (#2750)\n")})

    code, out, err = run_cli(status, ["--report"])

    lines = [line.strip() for line in out.splitlines()]
    waiting = [line for line in lines[lines.index("Waiting") + 1:] if line.startswith("#")]
    assert (code, waiting) == (0, []), (waiting, err)


def test_3250_report_waiting_lists_a_pr_whose_issue_subject_is_not_on_local_main(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    events = [{"ts": 1793600000, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
              {"ts": 1793600050, "awake": 50, "event": "done", "pr": 99}]
    (runs / "2750.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    fake_processes.answers({"": (0, "", ""), "git ": main_log_answer("fix: something else (#2751)\nchore: mentions #2750 mid-subject\nfix: x (#2750) tail\n")})

    code, out, err = run_cli(status, ["--report"])

    lines = [line.strip() for line in out.splitlines()]
    waiting = [line for line in lines[lines.index("Waiting") + 1:] if line.startswith("#")]
    assert (code, [(line.split()[0], "99" in line) for line in waiting]) == (0, [("#2750", True)]), (waiting, err)


def test_3250_report_waiting_skips_a_pr_whose_own_number_subject_is_on_local_main_without_a_merged_event(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    events = [{"ts": 1793600000, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
              {"ts": 1793600050, "awake": 50, "event": "done", "pr": "https://github.com/acme/widgets/pull/2911"}]
    (runs / "2826.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))

    fake_processes.answers({"": (0, "", ""), "git ": main_log_answer("fix: something (#2911)\n")})

    code, out, err = run_cli(status, ["--report"])

    lines = [line.strip() for line in out.splitlines()]
    waiting = [line for line in lines[lines.index("Waiting") + 1:] if line.startswith("#")]
    assert (code, waiting) == (0, []), (waiting, err)


def _waiting_calls(tmp_path, monkeypatch, fake_processes, main_log):
    """Run waiting_lines() for a journal with a done PR; return (lines, argv of every process it ran)."""
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    events = [{"ts": 1793600000, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
              {"ts": 1793600050, "awake": 50, "event": "done", "pr": 99}]
    (runs / "2750.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    fake = fake_processes.answers({"": (0, "", ""), "git ": main_log_answer(main_log)})
    lines = status.waiting_lines()
    return lines, [argv for argv, _ in fake.seen]


def test_3250_waiting_runs_no_gh_when_the_issue_subject_is_on_local_main(tmp_path, monkeypatch, fake_processes):
    lines, calls = _waiting_calls(tmp_path, monkeypatch, fake_processes, "fix: something (#2750)\n")

    assert (lines, [c for c in calls if c[0] == "gh"], len(calls) > 0) == ("none", [], True), calls


def test_3250_waiting_runs_no_gh_when_the_issue_subject_is_not_on_local_main(tmp_path, monkeypatch, fake_processes):
    lines, calls = _waiting_calls(tmp_path, monkeypatch, fake_processes, "fix: unrelated (#1)\n")

    assert ("PR 99 ready to merge" in lines, [c for c in calls if c[0] == "gh"], len(calls) > 0) == (True, [], True), calls


def test_5981_report_waiting_counts_the_preflight_refusals_since_status_last_with_issue_check_and_cause(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "status-last").write_text(json.dumps({"time": "2026-11-02T10:00:00Z", "queue": {}}))

    def journal(number, ts, check, detail):
        events = [{"ts": ts - 50, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
                  {"ts": ts, "awake": 50, "event": "preflight-refused", "check": check, "detail": detail}]
        (runs / ("%d.jsonl" % number)).write_text("".join(json.dumps(e) + "\n" for e in events))
    journal(2750, 1793700000, "baseline", "full tier red")
    journal(2751, 1793710000, "branch-base", "main moved")
    fake_processes.answers({}, default=(0, "", ""))

    code, out, _ = run_cli(status, ["--report"])

    waiting = out.splitlines()
    waiting = waiting[waiting.index("Waiting") + 1:]
    line = [w for w in waiting if w.strip().startswith("preflight refusals:")]
    text = "\n".join(waiting)
    assert (code, len(line) and line[0].strip().split(":")[1].strip()) == (0, "2"), waiting
    refusals = sorted(w.split() for w in waiting if w.strip().startswith("#"))
    assert refusals == [["#2750", "baseline:", "full", "tier", "red"], ["#2751", "branch-base:", "main", "moved"]], waiting


def test_5981_report_waiting_lists_a_refusal_with_no_detail_with_its_cause_field(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    events = [{"ts": 1793699950, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
              {"ts": 1793700000, "awake": 50, "event": "preflight-refused", "check": "baseline", "cause": "tier-went-red"}]
    (runs / "2750.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    fake_processes.answers({}, default=(0, "", ""))

    code, out, _ = run_cli(status, ["--report"])

    waiting = out.splitlines()
    waiting = waiting[waiting.index("Waiting") + 1:]
    assert (code, "#2750" in "\n".join(waiting), "baseline: tier-went-red" in "\n".join(waiting)) == (0, True, True), waiting


def test_5981_report_waiting_does_not_count_a_preflight_refusal_at_or_before_status_last(tmp_path, monkeypatch, run_cli, fake_processes):
    status = importlib.import_module("veri.status")
    monkeypatch.setattr(status.run_dir, "main_tree", lambda **_: str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "config").write_text('[remote "origin"]\n\turl = git@github.com:acme/widgets.git\n')
    monkeypatch.setenv("VERI_HOME", str(tmp_path / "home"))
    runs = tmp_path / "home" / "runs" / "acme-widgets"
    runs.mkdir(parents=True)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "status-last").write_text(json.dumps({"time": "2026-11-02T10:00:00Z", "queue": {}}))
    last = 1793613600

    def journal(number, ts, check, detail):
        events = [{"ts": ts - 50, "awake": 0, "event": "conductor-start", "pid": 2 ** 22 + 7, "started": "x"},
                  {"ts": ts, "awake": 50, "event": "preflight-refused", "check": check, "detail": detail}]
        (runs / ("%d.jsonl" % number)).write_text("".join(json.dumps(e) + "\n" for e in events))
    journal(2750, last, "baseline", "full tier red")
    journal(2751, last - 1000, "branch-base", "main moved")
    fake_processes.answers({}, default=(0, "", ""))

    code, out, _ = run_cli(status, ["--report"])

    waiting = out.splitlines()
    waiting = waiting[waiting.index("Waiting") + 1:]
    text = "\n".join(waiting)
    assert (code, "preflight refusals: 0" in text, "full tier red" in text, "main moved" in text) == (0, True, False, False), waiting
