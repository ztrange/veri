"""What `launch_inputs.unusable` answers for a leaf's name, command, VERI_STEP and `.tdd/stop`."""
import pytest
from veri import launch_inputs

PLAIN = ["develop-red", "true"]
A_DIRECTORY = object()


@pytest.mark.parametrize("argv, stop", [
    (PLAIN, None),
    (["develop-red", "true", "--step", "1"], None),
    (["develop-red", "true", "--step"], None),
    (["develop-red", "run-leaf.sh", "prompt.md"], None),
    (["develop-red", "run-leaf.sh", "folder"], None),
    (["develop-red", "other.sh", "gone.md"], None),
    (PLAIN, "at-ledger\n"),
    (PLAIN, A_DIRECTORY),
], ids=["veri-step-unset-no-stop", "step-value", "step-last-word", "prompt-with-text", "prompt-directory",
        "other-command-missing-file", "stop-at-ledger", "stop-directory"])
def test_usable_inputs_answer_none(tmp_path, monkeypatch, argv, stop):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)
    (tmp_path / "prompt.md").write_text("do it\n")
    (tmp_path / "folder").mkdir()
    (tmp_path / ".tdd").mkdir()
    if stop is A_DIRECTORY:
        (tmp_path / ".tdd" / "stop").mkdir()
    elif stop is not None:
        (tmp_path / ".tdd" / "stop").write_text(stop)

    assert launch_inputs.unusable(argv, "") is None


def test_veri_step_set_but_empty_is_named(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("VERI_STEP", "")

    assert launch_inputs.unusable(PLAIN, "") == "VERI_STEP is set but empty"


def test_empty_word_after_the_first_step_is_named(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)

    assert launch_inputs.unusable([*PLAIN, "--step", "", "--step", "1"], "") == "--step is empty"


def test_empty_word_elsewhere_than_after_the_first_step_is_usable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)

    assert launch_inputs.unusable([*PLAIN, "", "--step", "1", "--step", ""], "") is None


def test_run_leaf_with_no_prompt_argument_is_named(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)

    answer = launch_inputs.unusable(["develop-red", "/opt/veri/run-leaf.sh"], "")

    assert answer == "run-leaf.sh was given no prompt argument"


def test_run_leaf_with_a_missing_prompt_file_is_named(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)

    answer = launch_inputs.unusable(["develop-red", "run-leaf.sh", "gone.md"], "")

    assert answer == "the prompt file gone.md does not exist"


def test_run_leaf_with_an_empty_prompt_file_is_named(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)
    (tmp_path / "blank.md").write_text("")

    answer = launch_inputs.unusable(["develop-red", "run-leaf.sh", "blank.md"], "")

    assert answer == "the prompt file blank.md is empty"


def test_run_leaf_with_a_zero_size_prompt_that_is_not_a_regular_file_is_usable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)

    assert launch_inputs.unusable(["develop-red", "run-leaf.sh", "/dev/null"], "") is None


@pytest.mark.parametrize("mode", ["at-leaf", "now"])
def test_pending_stop_is_named(tmp_path, monkeypatch, mode):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "stop").write_text(f" {mode} \n")

    assert launch_inputs.unusable(PLAIN, "") == f"a stop ({mode}) is pending"


def test_stop_mode_in_another_letter_case_is_usable(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("VERI_STEP", raising=False)
    (tmp_path / ".tdd").mkdir()
    answers = {}
    for mode in ("NOW", "AT-LEAF"):
        (tmp_path / ".tdd" / "stop").write_text(f"{mode}\n")
        answers[mode] = launch_inputs.unusable(PLAIN, "")

    assert answers == {"NOW": None, "AT-LEAF": None}
