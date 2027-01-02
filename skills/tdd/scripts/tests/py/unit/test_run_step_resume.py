"""In-process cases for veri/run_step.py: the stage a later call resumes at (#4966, #5044, #6458)."""
import importlib
import os

import pytest
from run_step_support import PENDING, STAGES, STEP, make_step


@pytest.fixture
def step(monkeypatch, run_cli, tmp_path):
    return make_step(monkeypatch, run_cli, tmp_path)


RED_TEST_PATH = "tests/test_a.py"


def test_4966_a_resume_after_an_at_ledger_stop_following_a_redone_red_runs_develop_green_with_the_step_unticked(
        step, monkeypatch):
    """The real green_half runs in-process under run_step; only the process boundaries are faked (#4966 criterion 2)."""
    import contextlib
    import io
    import json
    green_half = importlib.import_module("veri.green_half")
    monkeypatch.setattr(importlib.import_module("veri.github_queue"), "incident", lambda: False)
    tdd = step.wt / ".tdd"
    values = {"test_path": "tests/test_a.py", "target_test": "tests/test_a.py::test_one"}
    (tdd / "issue-12-spec.md").write_text("# spec\n")
    (tdd / "issue-12-branch-base").write_text("abc1234\n")
    (tdd / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=tests/test_a.py::test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)
    record = tdd / "issue-12-green-half-wait"
    record.write_text(json.dumps({"conductor": None, "at": "verdict-green", "values": values, "step": STEP}))
    (tdd / "verdict-green.exit").write_text("0\n")
    (tdd / "develop-green.exit").write_text("0\n")
    os.utime(record, (1796000000, 1796000000))
    (tdd / "events.jsonl").write_text(json.dumps(
        {"ts": 1796000100, "issue": "12", "step": STEP, "event": "red-setup", "count": "1", "what": ""}) + "\n")
    launched = []

    def boundary(name, *args, cwd=None, env=None, **kw):
        base = os.path.basename(name)
        if base == "green-half.sh":
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured):
                code = green_half.main(list(args))
            return code, captured.getvalue(), ""
        if base == "detach-leaf.sh":
            launched.append(args[1])
        if base == "wait-leaf.sh" and args[:1] == ("develop-green",):
            return 3, "", ""
        if base == "tick-ledger.sh":
            path = os.path.join(cwd, args[1])
            with open(path) as f:
                text = f.read()
            with open(path, "w") as f:
                f.write(text.replace("- [ ] " + args[2], "- [x] " + args[2] + " ⟂ refactor pending", 1))
        if base == "git" and args[:1] == ("log",):
            return 0, "b" * 40 + "\n", ""
        if base == "git" and args == ("rev-parse", "HEAD"):
            return 0, "d" * 40 + "\n", ""
        if base == "stop-requested.sh":
            return 3, "", ""
        if base == "step-close.sh":
            return 0, "next=cycle\n", ""
        return 0, "", ""

    code, out, err, _ = step(stages=boundary)

    assert (launched, code) == (["develop-green"], 3), (out, err)
    assert "- [ ] " + STEP + "\n" in (tdd / "issue-12.md").read_text()


def test_5044_a_call_without_from_while_its_green_half_wait_names_a_live_leaf_calls_green_half_first_never_red_half(
        step):
    import json
    tdd = step.wt / ".tdd"
    (tdd / "conductor.pid").write_text("%d\nstarted\n" % os.getpid())
    (tdd / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": {"pid": str(os.getpid()), "started": "started"}, "at": "verdict-green", "values": {},
         "step": STEP}))
    (tdd / "leaf.owner").write_text("%d verify-green\n" % os.getpid())

    code, out, err, stages = step()

    assert stages.names() == ["green-half.sh", "refactor-half.sh", "step-close.sh"], err


DEAD_PID = 2 ** 22 + 1  # above macOS's and Linux's default pid_max: no process answers `kill 0` on it


def test_5044_a_call_without_from_while_another_conductors_green_half_wait_names_a_live_leaf_starts_at_red_half(
        step, monkeypatch):
    import json
    run_step = importlib.import_module("veri.run_step")
    tdd = step.wt / ".tdd"
    (tdd / "conductor.pid").write_text("%d\nstarted\n" % os.getpid())
    (tdd / "issue-12-green-half-wait").write_text(json.dumps(
        {"conductor": {"pid": "1", "started": "earlier"}, "at": "verdict-green", "values": {}, "step": STEP}))
    owner = tdd / "leaf.owner"
    owner.write_text("%d verify-green\n" % os.getpid())
    monkeypatch.setattr(run_step, "SLEEP", lambda _: owner.write_text("%d verify-green\n" % DEAD_PID))

    code, out, err, stages = step()

    assert stages.names()[:1] == ["red-half.sh"], err


def test_5044_a_call_while_an_earlier_calls_leaf_is_alive_and_no_wait_record_resumes_it_waits_for_it_first(
        step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    owner = step.wt / ".tdd" / "leaf.owner"
    owner.write_text("%d verify-green\n" % os.getpid())
    seen = []

    def sleep(_):
        seen.append(owner.read_text())
        owner.write_text("%d verify-green\n" % DEAD_PID)
    monkeypatch.setattr(run_step, "SLEEP", sleep, raising=False)

    code, out, err, stages = step()

    assert seen and out.startswith("waited for leaf verify-green (pid %d)\n" % os.getpid()), (out, err)
    assert stages.names() == list(STAGES), err


def test_5044_a_call_whose_leaf_owner_names_a_dead_pid_starts_at_once_and_says_nothing_of_waiting(step, monkeypatch):
    run_step = importlib.import_module("veri.run_step")
    (step.wt / ".tdd" / "leaf.owner").write_text("%d verify-green\n" % DEAD_PID)
    monkeypatch.setattr(run_step, "SLEEP", lambda _: pytest.fail("waited on a dead leaf"), raising=False)

    code, out, err, stages = step()

    assert "waited for leaf" not in out, out
    assert stages.names() == list(STAGES), err


def test_6458_a_green_half_resume_whose_red_target_test_is_still_in_its_file_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("def test_one():\n    assert False\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/test_a.py\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (
        0, ["green-half.sh", "refactor-half.sh", "step-close.sh"]), (out, err)


def test_6458_a_green_half_resume_whose_red_target_test_was_discarded_starts_at_red_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("def test_zero():\n    assert True\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step()

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES)), (out, err)


def test_6458_a_green_half_resume_whose_generated_title_red_target_is_in_a_changed_test_file_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "a.test.js").write_text('it.each([1, 2])("adds %i", (n) => expect(n).toBe(0));\n')
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/a.test.js\ntarget_test=adds 1\n"
        "red_test_id=tests/a.test.js::adds 1\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/a.test.js\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6458_a_step_close_resume_of_a_refactor_pending_step_whose_red_target_test_is_undefined_starts_at_step_close(
        step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("def test_zero():\n    assert True\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=step-close\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_a.py::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, "")}, ledger=PENDING)

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, ["step-close.sh"]), (out, err)


@pytest.mark.parametrize("content", ["one() { false; }\n", None], ids=["present-unchanged", "absent"])
def test_6458_a_green_half_resume_whose_unreadable_kind_red_target_file_is_unchanged_starts_at_red_half(step, content):
    (step.wt / "tests").mkdir()
    if content is not None:
        (step.wt / "tests" / "t.sh").write_text(content)
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/t.sh\ntarget_test=one\n"
        "red_test_id=tests/t.sh::one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, "")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES)), (out, err)


def test_6458_a_green_half_resume_whose_unreadable_kind_red_target_file_is_changed_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "t.sh").write_text("one() { false; }\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/t.sh\ntarget_test=one\n"
        "red_test_id=tests/t.sh::one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/t.sh\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


@pytest.mark.parametrize("path, content, target", [
    ("tests/test_a.py", "def test_one():\n    assert True\n", "test_one"),
    ("tests/test_a.py",
     "import pytest\n\n\n@pytest.mark.parametrize(\"n\", [1, 2])\ndef test_one(n):\n    assert n\n", "test_one[3]"),
    ("pkg/a_test.go",
     "package a\n\nimport \"testing\"\n\nfunc TestOne(t *testing.T) {\n\tt.Run(\"one\", func(t *testing.T) {})\n}\n",
     "TestOne/two"),
], ids=["edited-case", "new-parametrized-case", "new-go-subtest"])
def test_6458_a_green_half_resume_whose_red_target_test_file_is_unchanged_starts_at_red_half(
        step, path, content, target):
    (step.wt / path).parent.mkdir()
    (step.wt / path).write_text(content)
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=%s\ntarget_test=%s\nred_test_id=%s::%s\nagainst_unmodified=FAILS\n"
        % (STEP, path, target, path, target))

    code, out, err, stages = step({"git": (0, "")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES)), (out, err)


def test_6458_a_green_half_resume_whose_class_qualified_red_target_is_in_a_changed_test_file_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("class TestA:\n    def test_one(self):\n        assert False\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=TestA::test_one\n"
        "red_test_id=tests/test_a.py::TestA::test_one\nagainst_unmodified=FAILS\n" % STEP)

    code, out, err, stages = step({"git": (0, " M tests/test_a.py\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6458_a_green_half_resume_whose_red_test_id_names_no_file_takes_the_changed_file_from_test_path(step):
    report = importlib.import_module("veri.report")
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_a.py").write_text("class TestA:\n    def test_one(self):\n        assert False\n")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP)
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_a.py\ntarget_test=TestA::test_one\n"
        "red_test_id=%s\nagainst_unmodified=FAILS\n"
        % (STEP, report.red_test_id(RED_TEST_PATH, "TestA::test_one")))

    code, out, err, stages = step({"git": (0, " M tests/test_a.py\n")})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)


def test_6458_a_green_half_resume_whose_changed_red_target_file_git_lists_c_quoted_starts_at_green_half(step):
    (step.wt / "tests").mkdir()
    (step.wt / "tests" / "test_é.py").write_text("def test_one():\n    assert False\n", encoding="utf-8")
    (step.wt / ".tdd" / "issue-12-step").write_text("stage=green-half\nstep=%s\n" % STEP, encoding="utf-8")
    (step.wt / ".tdd" / "issue-12-red-half").write_text(
        "step=%s\ntest_path=tests/test_é.py\ntarget_test=test_one\n"
        "red_test_id=tests/test_é.py::test_one\nagainst_unmodified=FAILS\n" % STEP, encoding="utf-8")

    code, out, err, stages = step({"git": (0, ' M "tests/test_\\303\\251.py"\n')})

    assert (code, [name for name in stages.names() if name in STAGES]) == (0, list(STAGES[1:])), (out, err)
