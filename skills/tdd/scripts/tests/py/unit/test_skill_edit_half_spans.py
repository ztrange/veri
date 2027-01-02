"""In-process cases for the spans veri/skill_edit_half.py passes as pin files and scopes (#4450, #5322, #5466)."""
import importlib
import os

from skill_edit_half_support import BODY


def test_4450_it_passes_the_tracked_test_file_spans_after_the_unit_in_the_steps_order_and_no_other(
        monkeypatch, run_cli, tmp_path):
    """Criterion 2: the step's backticked test-file spans after its unit that git tracks, in order, follow the unit."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword `skills/tdd/SKILL.md`, pinned by `tests/test_b.py`, "
        "`tests/test_untracked.py`, `docs/notes.md` and `tests/test_a.py` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    (wt / "tests").mkdir()
    (wt / "tests/test_b.py").write_text("")
    (wt / "tests/test_untracked.py").write_text("")
    (wt / "tests/test_a.py").write_text("")
    tracked = ["tests/test_a.py", "tests/test_b.py"]
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "git":
            return (0, "\n".join(tracked) + "\n", "") if "ls-files" in args and args[-1] not in tracked and \
                "--error-unmatch" not in args else ((0, "", "") if args[-1] in tracked else (1, "", ""))
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[passed.index(".tdd/issue-12-body"):] == (
        ".tdd/issue-12-body", "skills/tdd/SKILL.md", "tests/test_b.py", "tests/test_a.py"), start


def test_4450_with_every_file_tracked_it_passes_only_the_test_file_spans_after_the_unit(
        monkeypatch, run_cli, tmp_path):
    """Criterion 2: the unit, a tracked non-test file and a non-path span are left out; the later test files stay."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword `tests/test_unit.py` with `--flag`, `docs/notes.md`, "
        "`tests/test_c.py` and `tests/test_a.py` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    (wt / "tests").mkdir()
    (wt / "tests/test_unit.py").write_text("")
    (wt / "tests/test_c.py").write_text("")
    (wt / "tests/test_a.py").write_text("")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[passed.index(".tdd/issue-12-body"):] == (
        ".tdd/issue-12-body", "tests/test_unit.py", "tests/test_c.py", "tests/test_a.py"), start


def test_4450_it_passes_no_tracked_path_span_after_the_unit_that_is_not_a_test_file(
        monkeypatch, run_cli, tmp_path):
    """Criterion 2: a tracked production path after the unit is not a pin file."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] reword `skills/tdd/SKILL.md`, see `skills/tdd/scripts/veri/ledger.py` "
        "and `skills/tdd/SCRIPTS.md`, pinned by `tests/test_a.py` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    for path in ("skills/tdd/scripts/veri/ledger.py", "skills/tdd/SCRIPTS.md", "tests/test_a.py"):
        (wt / path).parent.mkdir(parents=True, exist_ok=True)
        (wt / path).write_text("")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[passed.index(".tdd/issue-12-body"):] == (
        ".tdd/issue-12-body", "skills/tdd/SKILL.md", "tests/test_a.py"), start


def test_5322_pins_leaves_out_a_tracked_directory_and_keeps_a_tracked_test_file_backticked_beside_it(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    tests_dir = tmp_path / "skills" / "tdd" / "scripts" / "tests" / "py"
    (tests_dir / "unit").mkdir(parents=True)
    (tests_dir / "unit" / "test_a.py").write_text("")
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")
    monkeypatch.setattr(fused, "call", lambda *args, **kw: (0, "", ""))
    step = ("reword `skills/tdd/SKILL.md`, pinned by `skills/tdd/scripts/tests/py/` and "
            "`skills/tdd/scripts/tests/py/unit/test_a.py` ⟦skill-edit⟧ ⟦criterion 1⟧")

    assert skill_edit_half.pins(step, str(tmp_path)) == ["skills/tdd/scripts/tests/py/unit/test_a.py"]


def test_5535_pins_returns_a_tracked_test_file_named_bare_also_before_a_comma_or_full_stop_and_leaves_out_a_bare_directory_and_prose(
        monkeypatch, tmp_path):
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    tests_dir = tmp_path / "skills" / "tdd" / "scripts" / "tests" / "py"
    (tests_dir / "unit").mkdir(parents=True)
    (tests_dir / "unit" / "test_a.py").write_text("")
    (tests_dir / "unit" / "test_b.py").write_text("")
    (tmp_path / "elsewhere").mkdir()
    monkeypatch.chdir(tmp_path / "elsewhere")
    monkeypatch.setattr(fused, "call", lambda *args, **kw: (0, "", ""))
    step = ("reword `skills/tdd/SKILL.md`, pinned by skills/tdd/scripts/tests/py/unit/test_a.py, "
            "skills/tdd/scripts/tests/py/ and README.md beside skills/tdd/scripts/tests/py/unit/test_b.py. "
            "⟦skill-edit⟧ ⟦criterion 1⟧")

    assert skill_edit_half.pins(step, str(tmp_path)) == [
        "skills/tdd/scripts/tests/py/unit/test_a.py", "skills/tdd/scripts/tests/py/unit/test_b.py"]


def test_5466_it_passes_one_scope_per_non_pin_span_after_the_unit_after_change_and_before_the_body_file(
        monkeypatch, run_cli, tmp_path):
    """Criterion 3: each backticked span after the unit that is not a pin becomes a --scope, in the step's order."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] update `CLAUDE.md`: no `VERI_X_BUDGET` row, `REVISE_BUDGET` and `BUDGETS`; "
        "pin file tests/test_b.py ⟦skill-edit⟧ ⟦added⟧\n")
    (wt / "tests").mkdir()
    (wt / "tests/test_b.py").write_text("")
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12", "--change", "tighten"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed[passed.index("--change"):passed.index(".tdd/issue-12-body")] == (
        "--change", "tighten", "--scope", "VERI_X_BUDGET", "--scope", "REVISE_BUDGET", "--scope", "BUDGETS"), start


def test_5466_a_tracked_test_file_span_is_passed_as_a_pin_file_and_never_as_scope_beside_the_other_spans(
        monkeypatch, run_cli, tmp_path):
    """Criterion 3 triangulated: a backticked pin file after the unit is a pin, not a --scope; other spans stay --scope."""
    fused = importlib.import_module("veri.fused")
    skill_edit_half = importlib.import_module("veri.skill_edit_half")
    wt = tmp_path / ".tdd" / "wt" / "12"
    (wt / ".tdd").mkdir(parents=True)
    (wt / ".tdd" / "issue-12-preflight").write_text("worktree=%s\nfast_cmd=make unit\n" % wt)
    (wt / ".tdd" / "issue-12.md").write_text(
        "# Plan for #12\n\n- [ ] update `CLAUDE.md`: no `VERI_X_BUDGET` row, `REVISE_BUDGET`; "
        "pin file `tests/test_b.py` and its `BUDGETS` ⟦skill-edit⟧ ⟦criterion 1⟧\n")
    (wt / "tests").mkdir()
    (wt / "tests/test_b.py").write_text("")
    tracked = ["tests/test_b.py"]
    calls = []

    def fake(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        calls.append((base, args))
        if base == "git":
            return (0, "\n".join(tracked) + "\n", "") if "ls-files" in args and args[-1] not in tracked and \
                "--error-unmatch" not in args else ((0, "", "") if args[-1] in tracked else (1, "", ""))
        return 0, BODY if base == "gh" else "", ""

    monkeypatch.setattr(fused, "run_script", fake)

    run_cli(skill_edit_half, ["12"], cwd=str(tmp_path))

    start = [args for name, args in calls if name == "detach-command.sh" and args[:1] == ("start",)]
    assert len(start) == 1, calls
    passed = start[0][3:]
    assert passed == ("--scope", "VERI_X_BUDGET", "--scope", "REVISE_BUDGET", "--scope", "BUDGETS",
                      ".tdd/issue-12-body", "CLAUDE.md", "tests/test_b.py"), start
