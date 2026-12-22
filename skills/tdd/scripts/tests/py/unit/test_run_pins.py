"""In-process cases for veri/run_pins.py, the owner of a run's per-issue pin files."""
import importlib
import os

import pytest


@pytest.fixture
def run_pins():
    return importlib.import_module("veri.run_pins")


def _tdd(root):
    (root / ".tdd").mkdir(parents=True, exist_ok=True)
    return root / ".tdd"


def test_write_skip_verify_writes_the_listed_phases_and_a_newline_or_nothing_when_none_are_listed(tmp_path, run_pins):
    seen = []
    for listed in ("refactor,green", ""):
        _tdd(tmp_path)
        run_pins.write_skip_verify(str(tmp_path), 7, listed)
        seen.append((tmp_path / ".tdd" / "issue-7-skip-verify").read_bytes())

    assert seen == [b"refactor,green\n", b""]


def test_skip_verify_answers_the_stripped_list_of_the_first_root_that_holds_the_pin_and_none_when_no_root_does(tmp_path, run_pins):
    first, second = tmp_path / "a", tmp_path / "b"
    assert run_pins.skip_verify(7, str(first), str(second)) is None
    (_tdd(second) / "issue-7-skip-verify").write_text("  refactor \n")
    assert run_pins.skip_verify(7, str(first), str(second)) == "refactor"
    (_tdd(first) / "issue-7-skip-verify").write_text(" \n")
    assert run_pins.skip_verify(7, str(first), str(second)) == ""


def test_write_conductor_model_then_conductor_model_round_trips_the_model_with_one_newline_on_disk(tmp_path, run_pins):
    _tdd(tmp_path)
    run_pins.write_conductor_model(str(tmp_path), 7, "sonnet")

    assert ((tmp_path / ".tdd" / "issue-7-conductor-model").read_bytes(),
            run_pins.conductor_model(7, str(tmp_path))) == (b"sonnet\n", "sonnet")


def test_conductor_model_answers_none_when_the_run_recorded_none(tmp_path, run_pins):
    assert run_pins.conductor_model(7, str(tmp_path)) is None


def test_write_launch_env_records_sorted_veri_pairs_but_not_veri_new_skill_nor_foreign_names(tmp_path, run_pins):
    _tdd(tmp_path)
    run_pins.write_launch_env(str(tmp_path), 7, {"VERI_TIMEOUT": "2", "HOME": "/h", "VERI_NEW_SKILL": "1", "VERI_MODEL": "x=y"})

    assert (tmp_path / ".tdd" / "issue-7-launch-env").read_bytes() == b"VERI_MODEL=x=y\nVERI_TIMEOUT=2\n"


def test_6021_write_launch_env_records_no_credential_shaped_name(tmp_path, run_pins):
    _tdd(tmp_path)
    run_pins.write_launch_env(str(tmp_path), 7, {"VERI_OAUTH_TOKEN": "x", "VERI_SOME_API_KEY": "y", "VERI_REPLAN_BUDGET": "3"})

    recorded = run_pins.launch_env(7, str(tmp_path))
    assert ({"VERI_OAUTH_TOKEN", "VERI_SOME_API_KEY"} & set(recorded), recorded.get("VERI_REPLAN_BUDGET")) == (set(), "3")


def test_6021_write_launch_env_records_exactly_the_names_veri_reads(tmp_path, run_pins):
    _tdd(tmp_path)
    read = ["VERI_REFACTOR_BUDGET", "VERI_VENV", "VERI_HOME", "VERI_POLL", "VERI_PUSH_BACKOFF", "VERI_PUSH_RETRIES",
            "VERI_CI_ON_PR", "VERI_SELF_UPDATE_FILE", "VERI_PYTEST_TIMEOUT"]
    run_pins.write_launch_env(str(tmp_path), 7, dict.fromkeys([*read, "VERI_NOBODY_READS"], "1"))

    assert sorted(run_pins.launch_env(7, str(tmp_path))) == sorted(read)


def test_6021_write_launch_env_records_the_author_leafs_model(tmp_path, run_pins):
    _tdd(tmp_path)
    run_pins.write_launch_env(str(tmp_path), 7, {"VERI_MODEL_AUTHOR": "haiku"})

    assert run_pins.launch_env(7, str(tmp_path)) == {"VERI_MODEL_AUTHOR": "haiku"}


@pytest.mark.parametrize("older_mode", [None, 0o644], ids=["created", "rewritten_from_0644"])
def test_6021_write_launch_env_leaves_the_file_at_mode_0600(tmp_path, run_pins, older_mode):
    record = _tdd(tmp_path) / "issue-7-launch-env"
    if older_mode is not None:
        record.write_text("VERI_TIMEOUT=1\n")
        record.chmod(older_mode)
    umask = os.umask(0o022)
    try:
        run_pins.write_launch_env(str(tmp_path), 7, {"VERI_TIMEOUT": "2"})
    finally:
        os.umask(umask)

    assert oct(record.stat().st_mode & 0o777) == oct(0o600)


def test_launch_env_answers_the_recorded_pairs_skipping_lines_without_an_equals_and_none_when_unpinned(tmp_path, run_pins):
    assert run_pins.launch_env(7, str(tmp_path)) is None
    (_tdd(tmp_path) / "issue-7-launch-env").write_text("VERI_STEP_GROWTH=18\nVERI_STRAY_LINE\nVERI_X=a=b\nVERI_E=\n")

    assert run_pins.launch_env(7, str(tmp_path)) == {"VERI_STEP_GROWTH": "18", "VERI_X": "a=b", "VERI_E": ""}


def test_baseline_full_tier_round_trips_the_mode_and_answers_none_when_unpinned(tmp_path, run_pins):
    assert run_pins.baseline_full_tier(7, str(tmp_path)) is None
    _tdd(tmp_path)
    run_pins.write_baseline_full_tier(str(tmp_path), 7, "reuse")

    assert ((tmp_path / ".tdd" / "issue-7-baseline-full-tier").read_bytes(),
            run_pins.baseline_full_tier(7, str(tmp_path))) == (b"reuse\n", "reuse")


def test_gitignore_seed_is_the_literal_bytes_runs_were_seeded_with(run_pins):
    assert run_pins.gitignore_seed() == (
        ".gitignore\nissue-*-skill-commit\nissue-*-skip-verify\nissue-*-baseline-full-tier\n"
        "issue-*-conductor-model\nissue-*-launch-env\nissue-*-snapshot-digest\nissue-*-branch-base\nconductor-*.log\nwt/\n")


def test_gitignore_seed_lists_every_pin_suffix_the_module_names(run_pins):
    named = {value for name, value in vars(run_pins).items()
             if name.isupper() and isinstance(value, str) and value.startswith("-")}

    assert named and all(f"issue-*{suffix}\n" in run_pins.gitignore_seed() for suffix in named)
