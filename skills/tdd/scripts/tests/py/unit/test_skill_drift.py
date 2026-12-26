"""skill-drift.sh's block, driven through the CLI of veri/skill_drift.py."""
import importlib
import subprocess

import pytest

REF = "refs/remotes/origin/main"
ABSENT = "0123456789abcdef0123456789abcdef01234567"


@pytest.fixture
def skill_drift():
    return importlib.import_module("veri.skill_drift")


def test_an_unpinned_run_or_an_unset_or_empty_skill_commit_answers_not_pinned(tmp_path, run_cli, skill_drift):
    want = "Skill drift: unavailable — run was not pinned to a skill commit\n"
    base = {"VERI_SKILL_CLONE": str(tmp_path), "VERI_SKILL_REF": REF}
    variants = {
        "unpinned": {**base, "VERI_SKILL_UNPINNED": "1", "VERI_SKILL_COMMIT": ABSENT},
        "unset": base,
        "empty": {**base, "VERI_SKILL_COMMIT": ""},
    }
    got = {name: run_cli(skill_drift, [], env=env) for name, env in variants.items()}

    assert got == {name: (0, want, "") for name in variants}


def test_the_block_listing_changes_ends_saying_a_resume_takes_them_and_veri_new_skill_0_keeps_the_pin(tmp_path, monkeypatch, run_cli, skill_drift):
    answers = {"--is-inside-work-tree": "true\n", "--verify": ABSENT + "\n",
               "log": "abc1234 fix: a supervisor fix (#12)\n", "--short": "0123456\n"}

    def fake_git(*args, **kwargs):
        out = next((text for word, text in answers.items() if word in args), "")
        return subprocess.CompletedProcess(args, 0, out, "")

    monkeypatch.setattr(skill_drift, "git", fake_git)
    env = {"VERI_SKILL_COMMIT": ABSENT, "VERI_SKILL_CLONE": str(tmp_path), "VERI_SKILL_REF": REF}

    code, out, err = run_cli(skill_drift, [], env=env)

    last = out.splitlines()[-1]
    said = {word: word in last.lower() for word in
            ("resume", "veri_new_skill=0", "pinned commit", "veri_new_skill=1")}
    assert (code, err, said) == (0, "", {
        "resume": True, "veri_new_skill=0": True, "pinned commit": True, "veri_new_skill=1": False}), last
