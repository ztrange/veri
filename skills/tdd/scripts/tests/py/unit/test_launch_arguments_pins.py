"""What `launch_plan` answers for its command line, VERI_STEP and `.tdd/stop`."""
import os

import pytest
from veri import launch_gates

PROMPT_GIVEN = "run-leaf.sh was given no prompt argument"


@pytest.fixture
def work_tree(tmp_path, monkeypatch, fake_processes):
    for var in [var for var in os.environ if var.startswith("VERI_")]:
        monkeypatch.delenv(var)
    monkeypatch.setenv("VERI_TIMEOUT", "60")
    monkeypatch.setattr(launch_gates, "HERE", str(tmp_path))
    (tmp_path / ".git").mkdir()
    (tmp_path / ".tdd").mkdir()
    (tmp_path / "prompt.md").write_text("do it\n")
    (tmp_path / "empty.md").write_text("")
    (tmp_path / "folder").mkdir()
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git -C": (0, "abc\n", "")})
    return tmp_path


def assert_launches(*argv):
    plan = launch_gates.launch_plan(list(argv))
    assert isinstance(plan, launch_gates.Launch), plan.lines
    assert (plan.name, plan.cmd) == (argv[0], list(argv[1:]))


def assert_refused(argv, reason, name="develop-red", journal_role="VERI_ACTOR=developer VERI_PHASE=red VERI_ATTEMPT=1"):
    refusal = launch_gates.launch_plan(argv)

    assert isinstance(refusal, launch_gates.Refusal)
    assert (refusal.lines, refusal.code, refusal.exit_file) == (
        (f"supervise: refusing to launch {name}: {reason}",), 2, f".tdd/{name}.exit")
    role, env, fields = refusal.journal
    assert (role, fields) == (journal_role, ("launch-refused", f"name={name}", f"reason={reason}"))
    assert env["VERI_SKILL_COMMIT"] == "abc"
    assert not os.path.exists(f".tdd/{name}.exit") and not os.path.exists(".tdd/events.jsonl")


def test_a_good_command_line_is_a_whole_launch(work_tree):
    plan = launch_gates.launch_plan(["develop-red", "run-leaf.sh", "prompt.md"])

    assert plan[:4] == ("develop-red", ["run-leaf.sh", "prompt.md"],
                        "VERI_ACTOR=developer VERI_PHASE=red VERI_ATTEMPT=1", plan.model)
    assert plan.model and plan.leaf_env["VERI_LEAF_MODEL"] == plan.model
    assert (plan.log, plan.rcfile, plan.exitfile, plan.ownerfile) == (
        ".tdd/develop-red.log", ".tdd/develop-red.rc", ".tdd/develop-red.exit", ".tdd/leaf.owner")
    assert (plan.watch.watched, plan.watch.timeout) == (True, "60")


def test_a_leaf_with_no_role_is_journalled_as_the_supervisor(work_tree):
    assert_refused(["verdict-red", "run-leaf.sh"], PROMPT_GIVEN, name="verdict-red", journal_role="actor=supervisor")


@pytest.mark.parametrize("step", [None, "1", " ", "0"], ids=["unset", "number", "blank", "zero"])
def test_veri_step_unset_or_holding_anything_launches(work_tree, monkeypatch, step):
    if step is not None:
        monkeypatch.setenv("VERI_STEP", step)

    assert_launches("develop-red", "true")


def test_veri_step_set_but_empty_is_refused(work_tree, monkeypatch):
    monkeypatch.setenv("VERI_STEP", "")

    assert_refused(["develop-red", "true"], "VERI_STEP is set but empty")


@pytest.mark.parametrize("argv", [
    ["develop-red", "true", "--step", ""],
    ["develop-red", "true", "--step", "", "more"],
    ["develop-red", "true", "--step", "", "--step", "2"],
    ["develop-red", "--step", ""],
], ids=["last-pair", "followed", "twice-first-empty", "as-the-command"])
def test_an_empty_step_value_is_refused(work_tree, argv):
    assert_refused(argv, "--step is empty")


@pytest.mark.parametrize("argv", [
    ["develop-red", "true", "--step", "1"],
    ["develop-red", "true", "--step"],
    ["develop-red", "true", "--step", "1", "--step", ""],
    ["develop-red", "true", "--step="],
    ["develop-red", "true", ""],
    ["develop-red", "true", "--stepping", ""],
], ids=["value", "last-word", "twice-second-empty", "equals-form", "empty-word", "other-flag"])
def test_any_other_step_argument_launches(work_tree, argv):
    assert_launches(*argv)


@pytest.mark.parametrize("command", ["run-leaf.sh", "/opt/scripts/run-leaf.sh"], ids=["bare", "path"])
def test_run_leaf_with_no_prompt_argument_is_refused(work_tree, command):
    assert_refused(["develop-red", command], PROMPT_GIVEN)


@pytest.mark.parametrize("prompt, reason", [
    ("gone.md", "the prompt file gone.md does not exist"),
    ("", "the prompt file  does not exist"),
    ("empty.md", "the prompt file empty.md is empty"),
], ids=["missing", "empty-word", "empty-file"])
def test_run_leaf_with_a_missing_or_empty_prompt_is_refused(work_tree, prompt, reason):
    assert_refused(["develop-red", "/opt/run-leaf.sh", prompt], reason)


@pytest.mark.parametrize("prompt", ["prompt.md", "folder", os.devnull], ids=["text", "directory", "device"])
def test_run_leaf_with_a_prompt_that_is_no_empty_regular_file_launches(work_tree, prompt):
    assert_launches("develop-red", "run-leaf.sh", prompt)


def test_only_the_third_word_is_the_prompt(work_tree):
    assert_launches("develop-red", "run-leaf.sh", "prompt.md", "gone.md", "empty.md")


@pytest.mark.parametrize("argv", [
    ["develop-red", "other.sh"],
    ["develop-red", "other.sh", "gone.md"],
    ["develop-red", "other.sh", "empty.md"],
    ["develop-red", "my-run-leaf.sh", "gone.md"],
    ["develop-red", "bash", "run-leaf.sh", "gone.md"],
], ids=["no-argument", "missing", "empty", "longer-name", "run-leaf-behind-bash"])
def test_another_command_has_no_prompt_to_check(work_tree, argv):
    assert_launches(*argv)


def test_a_relative_prompt_and_the_stop_file_are_read_at_the_work_trees_top(work_tree, monkeypatch):
    monkeypatch.chdir(work_tree / "folder")
    assert_launches("develop-red", "run-leaf.sh", "prompt.md")
    (work_tree / ".tdd" / "stop").write_text("now\n")
    monkeypatch.chdir(work_tree / "folder")

    assert_refused(["develop-red", "true"], "a stop (now) is pending")


@pytest.mark.parametrize("held, mode", [
    ("at-leaf\n", "at-leaf"),
    ("now\n", "now"),
    ("  now \n\n", "now"),
    ("at-leaf", "at-leaf"),
], ids=["at-leaf", "now", "padded", "no-newline"])
def test_a_pending_stop_is_refused(work_tree, held, mode):
    (work_tree / ".tdd" / "stop").write_text(held)

    assert_refused(["develop-red", "true"], f"a stop ({mode}) is pending")


@pytest.mark.parametrize("held", ["at-ledger\n", "", "\n", "NOW\n", "now please\n", "now\nat-leaf\n"],
                         ids=["at-ledger", "nothing", "newline", "capitals", "extra-word", "two-lines"])
def test_a_stop_file_holding_anything_else_launches(work_tree, held):
    (work_tree / ".tdd" / "stop").write_text(held)

    assert_launches("develop-red", "true")


def test_a_directory_in_the_stop_files_place_launches(work_tree):
    (work_tree / ".tdd" / "stop").mkdir()

    assert_launches("develop-red", "true")


def test_a_stop_file_that_is_not_text_raises(work_tree):
    (work_tree / ".tdd" / "stop").write_bytes(b"\xff\xfe")

    with pytest.raises(UnicodeDecodeError):
        launch_gates.launch_plan(["develop-red", "true"])


@pytest.mark.parametrize("step, argv, reason", [
    ("", ["develop-red", "run-leaf.sh", "--step", ""], "VERI_STEP is set but empty"),
    ("", ["develop-red", "run-leaf.sh"], "VERI_STEP is set but empty"),
    (None, ["develop-red", "run-leaf.sh", "--step", ""], "--step is empty"),
    (None, ["develop-red", "run-leaf.sh", "gone.md", "--step", ""], "--step is empty"),
    (None, ["develop-red", "run-leaf.sh"], PROMPT_GIVEN),
    (None, ["develop-red", "run-leaf.sh", "gone.md"], "the prompt file gone.md does not exist"),
    (None, ["develop-red", "run-leaf.sh", "empty.md"], "the prompt file empty.md is empty"),
], ids=["env-before-flag", "env-before-prompt", "flag-before-no-prompt", "flag-before-missing",
        "no-prompt-before-stop", "missing-before-stop", "empty-before-stop"])
def test_of_two_faults_the_earlier_gate_is_reported(work_tree, monkeypatch, step, argv, reason):
    if step is not None:
        monkeypatch.setenv("VERI_STEP", step)
    (work_tree / ".tdd" / "stop").write_text("now\n")

    assert_refused(argv, reason)


def test_a_stop_is_reported_before_a_missing_pass_marker(work_tree):
    (work_tree / ".tdd" / "stop").write_text("now\n")

    assert_refused(["verify-red", "true"], "a stop (now) is pending", name="verify-red",
                   journal_role="VERI_ACTOR=verifier VERI_PHASE=red VERI_ATTEMPT=1")


def test_a_bad_number_setting_is_reported_before_an_empty_veri_step(work_tree, monkeypatch):
    monkeypatch.setenv("VERI_STEP", "")
    monkeypatch.setenv("VERI_STUCK_RETRIES", "x")

    refusal = launch_gates.launch_plan(["develop-red", "true"])

    assert (refusal.lines, refusal.exit_file, refusal.journal) == (
        ("supervise: VERI_STUCK_RETRIES is not a number: 'x'",), None, None)
