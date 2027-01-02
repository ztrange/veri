"""In-process cases for owed-ops.sh's drain: replays an owed move and an owed branch delete."""
from owed_ops_support import _owed


def test_drain_replays_an_unanswered_owed_move_by_pushing_the_branch_to_the_run_ref_deleting_the_branch_and_answering(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                         default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    moved = [call for call in seen["git"].calls if call.startswith(("git fetch", "git push"))]
    assert (code, moved, seen["writes"]) == (
        0, ["git fetch -q origin +refs/heads/veri-runs/77:refs/veri/runs/77",
            "git push origin +refs/veri/runs/77:refs/veri/runs/77",
            "git push origin --delete refs/heads/veri-runs/77"],
        [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_counts_a_replayed_move_of_a_branch_origin_no_longer_has_as_done(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git fetch -q origin +refs/heads/veri-runs/77:refs/veri/runs/77":
            (128, "", "fatal: couldn't find remote ref refs/heads/veri-runs/77\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, [c for c in seen["git"].calls if c.startswith("git push")], seen["writes"]) == (
        0, [], [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_whose_move_replay_is_refused_posts_no_answer_keeps_the_label_names_issue_and_operation_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin": lambda line, **_: (0, "", "") if "--delete" in line else (
            1, "", "remote: Permission to r.git denied\n"),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, operation in err,
            any("--delete" in call for call in seen["git"].calls)) == (1, [], True, True, False)


def test_5494_drain_whose_move_fetch_fails_otherwise_than_a_missing_branch_pushes_nothing_and_leaves_it_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git fetch -q origin +refs/heads/veri-runs/77:refs/veri/runs/77":
            (128, "", "fatal: unable to access 'https://example.invalid/r.git/': Could not resolve host\n"),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], [c for c in seen["git"].calls if c.startswith("git push")]) == (1, [], [])


def test_5494_drain_whose_move_branch_delete_is_refused_after_the_push_leaves_it_owed(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="OPEN")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/veri-runs/77": (1, "", "remote: Permission to r.git denied\n"),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], any(call.startswith("git push origin") and "--delete" not in call
                and "refs/veri/runs/77" in call for call in seen["git"].calls),
            operation in err) == (1, [], True, True)


def test_drain_replays_an_unanswered_owed_delete_of_a_run_branch_by_deleting_it_on_origin_and_answering(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation])
    seen["git"] = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                         default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, "git push origin --delete refs/heads/veri-runs/77" in seen["git"].calls, seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_counts_a_replayed_delete_of_a_run_branch_origin_no_longer_has_as_done(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation])
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/veri-runs/77":
            (1, "", "error: unable to delete 'veri-runs/77': remote ref does not exist\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"]) == (
        0, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_replays_an_unanswered_owed_branch_delete_by_deleting_it_on_origin_and_answers_it(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/heads/tdd/77-x\n"])
    fake = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/tdd/77-x": (0, "", ""),
    })

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (
        0, ["git push origin --delete refs/heads/tdd/77-x"],
        [("comment", 77, "veri-owed-done: delete refs/heads/tdd/77-x"), ("unlabel", 77, "veri-owed")])


def test_drain_counts_an_owed_branch_delete_of_a_branch_origin_no_longer_has_as_done(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/heads/tdd/77-x\n"])
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/tdd/77-x": (
            1, "", "error: unable to delete 'tdd/77-x': remote ref does not exist\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"]) == (
        0, [("comment", 77, "veri-owed-done: delete refs/heads/tdd/77-x"), ("unlabel", 77, "veri-owed")])


def test_drain_whose_owed_branch_delete_origin_refuses_posts_no_answer_keeps_the_label_and_exits_1(
        run_cli, monkeypatch, fake_processes, tmp_path):
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: delete refs/heads/tdd/77-x\n"])
    fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/heads/tdd/77-x": (1, "", "remote: Permission to r.git denied\n"),
    })

    code, out, err = run_cli(module, ["drain"])

    assert (code, seen["writes"], "#77" in err, "delete refs/heads/tdd/77-x" in err) == (1, [], True, True)


def test_drain_5558_replays_nothing_for_an_owed_run_branch_delete_the_bot_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}])
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_nothing_for_an_owed_run_branch_delete_an_owner_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation, "veri-owed-done: %s" % operation])
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_an_owed_run_branch_delete_whose_done_answer_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "delete refs/heads/veri-runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "stranger"}, "author_association": "NONE"}])
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    assert (code, "git push origin --delete refs/heads/veri-runs/77" in fake.calls, seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_nothing_for_an_owed_move_the_bot_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "github-actions[bot]"},
         "author_association": "NONE"}], state="OPEN")
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_an_owed_move_whose_done_answer_an_untrusted_non_bot_author_posted(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation,
        {"body": "veri-owed-done: %s" % operation, "user": {"login": "stranger"}, "author_association": "NONE"}],
        state="OPEN")
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, any("refs/veri/runs/77" in c and "--delete" not in c for c in pushes), seen["writes"]) == (
        0, True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])


def test_drain_5558_replays_nothing_for_an_owed_move_an_owner_answered_and_removes_the_label(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, [
        "veri-owed: %s\n" % operation, "veri-owed-done: %s" % operation], state="OPEN")
    fake = fake_processes.answers({"git remote get-url origin": (0, "https://example.invalid/r.git\n", "")},
                                  default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    pushes = [call for call in fake.calls if call.startswith("git push")]
    assert (code, pushes, seen["writes"]) == (0, [], [("unlabel", 77, "veri-owed")])


def test_drain_5591_replays_an_owed_move_on_a_closed_issue_whose_run_ref_origin_holds_by_deleting_only_the_branch(
        run_cli, monkeypatch, fake_processes, tmp_path):
    operation = "move refs/heads/veri-runs/77 refs/veri/runs/77"
    module, seen = _owed(monkeypatch, fake_processes, tmp_path, ["veri-owed: %s\n" % operation], state="CLOSED")
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git ls-remote --exit-code origin refs/veri/runs/77": (2, "", ""),
    }, default=(0, "", ""))

    code, out, err = run_cli(module, ["drain"])

    calls = seen["git"].calls
    assert (code,
            [c for c in calls if c.startswith("git fetch")],
            [c for c in calls if c.startswith("git push") and "--delete" not in c],
            any(c.startswith("git push") and "--delete" in c and "veri-runs/77" in c for c in calls),
            seen["writes"]) == (
        0, [], [], True, [("comment", 77, "veri-owed-done: %s" % operation), ("unlabel", 77, "veri-owed")])
