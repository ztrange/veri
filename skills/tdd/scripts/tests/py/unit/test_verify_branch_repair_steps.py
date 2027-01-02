"""The verify-branch stage on a reject: the repair step it appends, its plan commit and the repair rounds it counts."""
import importlib

from verify_branch_support import BASE, named, open_repairs


def test_4707_a_reject_whose_reason_holds_no_missing_test_line_still_appends_a_diff_checked_branch_repair_step_carrying_the_reason_committed_as_a_plan_commit(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    messages = [a[a.index("-m") + 1] for a in gits if "commit" in a and "-m" in a]
    assert ([("⟦diff-checked⟧" in line, "usage string omits the flag" in line) for line in repairs],
            [m.startswith("plan:") for m in messages]) == ([(True, True)], [True])


def test_5346_a_reject_whose_reason_holds_only_a_missing_test_line_appends_the_one_diff_checked_branch_repair_step_carrying_it(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("MISSING_TEST: a gear meshes\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    repairs = [line for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n") if "⟦branch-repair⟧" in line]
    assert [("⟦diff-checked⟧" in line, "MISSING_TEST: a gear meshes" in line) for line in repairs] == [(True, True)]


def test_4760_a_reject_whose_repair_step_add_ledger_step_refuses_exits_2_not_1(monkeypatch, run_cli, tmp_path):
    """A refused append is no answer (exit 2), never the clean REJECT exit 1 that would read as a committed repair."""
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    add_ledger_step = importlib.import_module("veri.add_ledger_step")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    commits = []

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh")
                        else (commits.append(a) or (0, "", "")) if a[:1] == ("commit",) else (0, "", ""))
    monkeypatch.setattr(add_ledger_step, "add", lambda *a, **kw: 2)
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))

    assert (code, commits) == (2, [])
    assert "⟦branch-repair⟧" not in (wt / ".tdd" / "issue-12.md").read_text()


def test_5343_the_branch_repair_steps_of_two_unpinned_lines_land_in_one_plan_verify_branch_repair_step_commit(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "two guards went missing\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    messages = [a[a.index("-m") + 1] for a in gits if "commit" in a and "-m" in a]
    assert (named(open_repairs(wt), "a gear meshes", "a spring recoils"), messages) == (
        [True, True], ["plan: verify-branch repair step"])


def test_5343_with_veri_branch_repairs_repair_commits_since_the_branch_base_a_reject_bails_branch_rejected_though_the_ledger_holds_no_branch_repair_step(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("MISSING_TEST: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * 4, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    repairs = (wt / ".tdd" / "issue-12.md").read_text().count("⟦branch-repair⟧")
    assert (code, bails, repairs) == (1, [("12", "branch-rejected")], 0)


def test_5343_with_fewer_repair_commits_than_veri_branch_repairs_a_reject_appends_its_steps_though_one_earlier_round_left_more_branch_repair_steps(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text(
        "- [x] a gear meshes ⟦criterion 1⟧\n"
        "- [x] fix what verify-branch rejected: a gear turns ⟦branch-repair⟧\n"
        "- [x] fix what verify-branch rejected: a pawl clicks ⟦branch-repair⟧\n")
    monkeypatch.setenv("VERI_BRANCH_REPAIRS", "2")
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    log = ("test: a pawl clicks (#12)\nfeat: a gear turns (#12)\ntest: a gear turns (#12)\n"
           "plan: verify-branch repair step\nfeat: a gear meshes (#12)\ntest: a gear meshes (#12)\n")
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, log, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    bails = [args[:2] for name, args in calls if name == "bail.sh"]
    assert (code, bails, named(open_repairs(wt), "a spring recoils")) == (1, [], [True])


def test_5400_repairs_spent_counts_the_subject_lines_equal_to_the_repair_subject_in_a_git_log_run_in_the_worktree(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    subjects = ("plan: verify-branch repair step\nfeat: a gear turns (#12)\n"
                "plan: verify-branch repair step for a pawl\nplan: verify-branch repair step\n")
    calls = []

    def call(name, *args, **kw):
        calls.append((name.rsplit("/", 1)[-1], args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    def run_script(name, *args, cwd=None, **kw):
        if (name, args) == ("git", ("log", "--format=%s", BASE + "..HEAD")) and str(cwd) == str(wt):
            return 0, subjects, ""
        return 0, "", ""

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", run_script)
    bails = {}
    for rounds in ("2", "3"):
        monkeypatch.setenv("VERI_BRANCH_REPAIRS", rounds)
        calls.clear()
        run_cli(verify_branch, ["12"], cwd=str(tmp_path))
        bails[rounds] = [args[:2] for name, args in calls if name == "bail.sh"]
    assert bails == {"2": [("12", "branch-rejected")], "3": []}


def test_6164_a_reject_with_no_unpinned_line_appends_one_diff_checked_branch_repair_step_without_passes_at_base(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    ledger = importlib.import_module("veri.ledger")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("the usage string omits the flag\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    marks = [ledger.trailing_markers(line) for line in (wt / ".tdd" / "issue-12.md").read_text().split("\n")
             if "⟦branch-repair⟧" in line]
    assert [("⟦diff-checked⟧" in m, "⟦branch-repair⟧" in m, "⟦passes-at-base⟧" in m) for m in marks] == [
        (True, True, False)]


def test_6607_with_veri_branch_repairs_unset_and_three_repair_rounds_since_the_branch_base_a_reject_appends_its_step_and_does_not_bail(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text("UNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear meshes ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    calls = []

    def call(name, *args, **kw):
        calls.append(name.rsplit("/", 1)[-1])
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "call", call)
    monkeypatch.setattr(fused, "run_script", lambda *a, **kw: (0, "plan: verify-branch repair step\n" * 3, "")
                        if a[:2] == ("git", "log") and BASE + "..HEAD" in a else (0, "", ""))
    code, _, _ = run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert (code, "bail.sh" in calls, named(open_repairs(wt), "a spring recoils")) == (1, False, [True])


def test_6324_in_a_run_with_a_replacement_step_every_unpinned_behaviour_is_appended_in_one_commit(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "two guards went missing\nUNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] build the gear again ⟦replacement⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    gits = []

    def run_script(name, *args, **kw):
        if name == "git":
            gits.append(list(args))
        return (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", "")

    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script", run_script)
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    messages = [a[a.index("-m") + 1] for a in gits if "commit" in a and "-m" in a]
    assert (named(open_repairs(wt), "a gear meshes", "a spring recoils"), messages) == (
        [True, True], ["plan: verify-branch repair step"])


def test_6660_in_a_run_with_a_replacement_step_a_reject_appends_one_diff_checked_step_naming_every_unpinned_behaviour(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    ledger = importlib.import_module("ledger")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] build the gear again ⟦replacement⟧ ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert [("a gear meshes" in step, "a spring recoils" in step,
             "⟦diff-checked⟧" in ledger.trailing_markers(step), "⟦replacement⟧" in ledger.trailing_markers(step))
            for step in open_repairs(wt)] == [(True, True, True, False)]


def test_6660_a_reject_with_two_unpinned_lines_appends_one_diff_checked_branch_repair_step_naming_both(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    ledger = importlib.import_module("veri.ledger")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "UNPINNED: a gear meshes\nUNPINNED: a spring recoils\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    steps = open_repairs(wt)
    marks = [ledger.trailing_markers(step) for step in steps]
    other_openings = tuple("- [ ] %s what verify-branch rejected" % verb
                           for verb in ("fix", "remove the code of", "build again"))
    assert ([("⟦diff-checked⟧" in m, "⟦passes-at-base⟧" in m) for m in marks],
            named(steps, "a gear meshes", "a spring recoils"),
            [step.startswith(other_openings) for step in steps]) == ([(True, False)], [True, True], [False])


def test_6660_a_reject_whose_only_unpinned_line_names_no_behaviour_appends_the_fix_step_carrying_the_reason(
        monkeypatch, run_cli, tmp_path):
    fused = importlib.import_module("veri.fused")
    verify_branch = importlib.import_module("veri.verify_branch")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (tmp_path / ".git").mkdir()
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12-spec.md").write_text("spec\n")
    (wt / ".tdd" / "verify-branch.reason").write_text(
        "the usage string omits the flag\nUNPINNED:\nVERDICT: REJECT\n")
    (tmp_path / ".tdd" / "issue-12-branch-base").write_text(BASE + "\n")
    (wt / ".tdd" / "issue-12.md").write_text("- [x] a gear turns ⟦criterion 1⟧\n")
    monkeypatch.delenv("VERI_BRANCH_REPAIRS", raising=False)
    monkeypatch.setattr(fused, "launch", lambda *a, **kw: None)
    monkeypatch.setattr(fused, "run_script",
                        lambda name, *a, **kw: (1, "", "") if name.endswith("wait-leaf.sh") else (0, "", ""))
    run_cli(verify_branch, ["12"], cwd=str(tmp_path))
    assert [(step.startswith("- [ ] fix what verify-branch rejected: "), "the usage string omits the flag" in step)
            for step in open_repairs(wt)] == [(True, True)]
