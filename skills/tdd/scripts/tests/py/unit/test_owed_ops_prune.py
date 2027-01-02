"""In-process cases for owed-ops.sh's prune: deletes closed issues' run records and old session records."""
import importlib
import json


def test_prune_deletes_in_one_push_every_run_and_attempt_ref_of_a_closed_issue_prints_each_and_exits_0(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/runs/11", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in refs), 1, refs)


def test_prune_deletes_a_closed_issues_run_branch_in_the_same_push_as_its_run_and_attempt_refs_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/heads/veri-runs/12", "refs/veri/attempts/12/a", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in refs), 1, refs)


def test_prune_keeps_every_ref_of_an_open_issue_out_of_the_push_and_the_output_while_pruning_a_closed_issues_refs(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    closed = ["refs/veri/attempts/12/a", "refs/veri/runs/12"]
    kept = ["refs/veri/attempts/13/a", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(closed + kept))
    monkeypatch.setattr(module.github, "gh_issue_view",
                        lambda number, field: "OPEN" if str(number) == "13" else "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in closed), 1, sorted(closed))


def test_prune_with_only_open_issues_refs_makes_no_push_prints_nothing_and_exits_3(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/13/a", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "OPEN")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes) == (3, "", [])


def test_prune_keeps_the_run_branch_of_an_open_issue_making_no_push_printing_nothing_and_exiting_3_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    listing = "%040d\trefs/heads/veri-runs/13\n" % 1
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "OPEN")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes) == (3, "", [])


def test_prune_keeps_the_run_branch_of_an_issue_whose_state_gh_does_not_answer_names_it_and_exits_2_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    listing = "%040d\trefs/heads/veri-runs/13\n" % 1

    def view(number, field):
        raise module.github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(module.github, "gh_issue_view", view)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, "#13" in err) == (2, "", [], True)


def test_prune_never_deletes_a_branch_that_only_resembles_a_run_branch_nor_reads_its_issues_state_6230(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/heads/tdd/12-x", "refs/heads/veri-runs/12-notes"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    reads = []

    def spy(number, field):
        reads.append(str(number))
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", spy)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, reads, pushes) == (3, "", [], [])


def test_prune_reads_the_state_of_an_issue_named_by_several_refs_exactly_once(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/attempts/12/b", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    reads = []

    def spy(number, field):
        reads.append(str(number))
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", spy)
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    assert (code, reads) == (0, ["12"])


def test_prune_keeps_the_refs_of_an_issue_whose_state_gh_does_not_answer_names_it_prunes_the_rest_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    closed = ["refs/veri/attempts/12/a", "refs/veri/runs/12"]
    unread = ["refs/veri/attempts/13/a", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(closed + unread))

    def view(number, field):
        if str(number) == "13":
            raise module.github.NoAnswer("", "HTTP 502")
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", view)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None,
            len(err.strip().splitlines()), "13" in err) == (
        2, sorted("pruned " + ref for ref in closed), 1, sorted(closed), 1, True)


def test_prune_whose_one_delete_push_origin_refuses_writes_one_stderr_line_prints_no_pruned_line_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/runs/12"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (1, "", "remote: Permission to r.git denied\n"),
    })

    code, out, err = run_cli(module, ["prune"])

    assert (code, out, len(err.strip().splitlines()), "delete" in err) == (2, "", 1, True)


def test_prune_in_a_cloud_session_calls_neither_git_nor_gh_deletes_nothing_names_the_workflow_and_exits_2(
        run_cli, monkeypatch, fake_processes):
    module = importlib.import_module("veri.owed_ops")
    reads = []
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: reads.append(number) or "CLOSED")
    fake = fake_processes.answers({})

    code, out, err = run_cli(module, ["prune"], env={"CLAUDE_CODE_REMOTE": "true"})

    assert (code, out, len(err.strip().splitlines()), ".github/workflows/owed-ops.yml" in err, fake.calls, reads) \
        == (2, "", 1, True, [], [])


def test_prune_ignores_refs_outside_runs_and_attempts_never_reading_their_state_or_deleting_them(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    ours = ["refs/veri/runs/12"]
    others = ["refs/heads/main", "refs/tags/v1.0", "refs/pull/5/head"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(others + ours))
    reads = []

    def spy(number, field):
        reads.append(str(number))
        return "CLOSED"

    monkeypatch.setattr(module.github, "gh_issue_view", spy)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out.splitlines(), reads, [p.split()[4:] for p in pushes]) == (
        0, ["pruned refs/veri/runs/12"], ["12"], [ours])


def test_prune_whose_ls_remote_of_origin_fails_writes_one_stderr_line_pushes_and_reads_nothing_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    reads = []
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: reads.append(number) or "CLOSED")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (128, "", "fatal: unable to access origin\n"),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, len(err.strip().splitlines()), pushes, reads) == (2, "", 1, [], [])


def test_prune_whose_every_issue_state_is_unreadable_pushes_nothing_writes_one_stderr_line_per_issue_and_exits_2(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    refs = ["refs/veri/attempts/12/a", "refs/veri/runs/12", "refs/veri/runs/13"]
    listing = "".join("%040d\t%s\n" % (n, ref) for n, ref in enumerate(refs))

    def view(number, field):
        raise module.github.NoAnswer("", "HTTP 502")

    monkeypatch.setattr(module.github, "gh_issue_view", view)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, len(err.strip().splitlines())) == (2, "", [], 2)


def _prune_through_rest(monkeypatch, fake_processes, tmp_path, states):
    """veri.owed_ops with only the gh and git processes faked, VERI_GH_DRIVER=rest: origin lists a run ref for each
    issue of <states> (number → the REST issue's "state"), and each issue's REST read answers that state."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    module = importlib.import_module("veri.owed_ops")
    listing = "".join("%040d\trefs/veri/runs/%s\n" % (n, number) for n, number in enumerate(states))
    table = {
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git push origin --delete": (0, "", ""),
    }
    for number, state in states.items():
        table["gh api repos/{owner}/{repo}/issues/%s" % number] = (
            0, json.dumps({"number": int(number), "state": state, "title": "t", "body": "b", "labels": []}) + "\n", "")
    return module, fake_processes.answers(table)


def test_prune_reads_a_closed_issues_state_through_the_rest_adapter_and_deletes_its_refs_issue_5537(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, fake = _prune_through_rest(monkeypatch, fake_processes, tmp_path, {"12": "closed", "13": "open"})

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, err, pushes) == (
        0, "pruned refs/veri/runs/12\n", "", ["git push origin --delete refs/veri/runs/12"])


def test_prune_keeps_the_refs_of_an_issue_whose_state_is_empty_or_unexpected_and_exits_3_issue_5537(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, fake = _prune_through_rest(monkeypatch, fake_processes, tmp_path, {"14": "", "15": "unknown"})

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes) == (3, "", [])


def test_prune_deletes_in_its_delete_push_every_session_ref_and_branch_older_than_14_days_when_the_days_are_unset(
        run_cli, monkeypatch, fake_processes, tmp_path):
    import time
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_SESSION_RECORD_DAYS", raising=False)
    module = importlib.import_module("veri.owed_ops")
    now = int(time.time())
    held = {"refs/veri/sessions/old": now - 15 * 86400, "refs/heads/veri-sessions/old": now - 20 * 86400,
            "refs/veri/sessions/new": now - 86400, "refs/heads/veri-sessions/new": now - 3600}
    shas = {"%040d" % n: ref for n, ref in enumerate(held)}
    listing = "".join("%s\t%s\n" % (sha, ref) for sha, ref in shas.items())

    def age(line, **kwargs):
        sha = next((s for s in shas if s in line), None)
        return (0, "%d\n" % held[shas[sha]], "") if sha else (0, "", "")

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git fetch": (0, "", ""),
        "git log": age,
        "git show": age,
        "git cat-file": age,
        "git push origin --delete": (0, "", ""),
    })
    old = ["refs/heads/veri-sessions/old", "refs/veri/sessions/old"]

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, sorted(out.splitlines()), len(pushes), sorted(pushes[0].split()[4:]) if pushes else None) == (
        0, sorted("pruned " + ref for ref in old), 1, old)


def test_prune_with_session_record_days_set_to_3_deletes_a_session_ref_whose_commit_is_5_days_old(
        run_cli, monkeypatch, fake_processes, tmp_path):
    import time
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_RECORD_DAYS", "3")
    module = importlib.import_module("veri.owed_ops")
    sha = "%040d" % 1
    born = int(time.time()) - 5 * 86400

    def age(line, **kwargs):
        return (0, "%d\n" % born, "") if sha in line else (0, "", "")

    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, "%s\trefs/veri/sessions/mid\n" % sha, ""),
        "git fetch": (0, "", ""),
        "git log": age,
        "git show": age,
        "git cat-file": age,
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out.splitlines(), len(pushes)) == (0, ["pruned refs/veri/sessions/mid"], 1)


def test_prune_with_session_record_days_not_a_whole_number_prunes_run_refs_only_and_names_the_value_in_one_line(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_SESSION_RECORD_DAYS", "a-fortnight")
    module = importlib.import_module("veri.owed_ops")
    monkeypatch.setattr(module.github, "gh_issue_view", lambda number, field: "CLOSED")
    listing = "%040d\trefs/veri/runs/12\n%040d\trefs/veri/sessions/old\n%040d\trefs/heads/veri-sessions/old\n" % (1, 2, 3)
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, listing, ""),
        "git fetch": (0, "", ""),
        "git log": (0, "0\n", ""),
        "git push origin --delete": (0, "", ""),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, len(err.splitlines()), "a-fortnight" in err) == (
        0, "pruned refs/veri/runs/12\n", ["git push origin --delete refs/veri/runs/12"], 1, True)


def test_prune_whose_fetch_of_the_session_refs_fails_exits_2_with_one_stderr_line(
        run_cli, monkeypatch, fake_processes, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_SESSION_RECORD_DAYS", raising=False)
    module = importlib.import_module("veri.owed_ops")
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote origin": (0, "%040d\trefs/veri/sessions/old\n" % 1, ""),
        "git fetch": (128, "", "fatal: unable to access origin\n"),
        "git log": (128, "", "fatal: bad object\n"),
    })

    code, out, err = run_cli(module, ["prune"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, out, pushes, len(err.splitlines())) == (2, "", [], 1)
