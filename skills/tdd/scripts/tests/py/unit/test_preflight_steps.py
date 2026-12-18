"""Guard: PREFLIGHT.md step 3 names every call for a handed-back worktree."""
from pathlib import Path

PREFLIGHT_MD = Path(__file__).resolve().parents[4] / "PREFLIGHT.md"


# The calls PREFLIGHT.md step 3 names for a worktree issue-worktree.sh handed back (RP15).
HANDED_BACK_IN_STEP_3 = ("resume-clean.sh", "rebase-onto-default.sh", "event.sh resume-rebase",
                         "tests-frozen.sh rerecord-rebased", "push-branch.sh --rebased-from")


def test_4023_preflight_md_step_3_names_every_call_for_a_handed_back_worktree():
    text = PREFLIGHT_MD.read_text()
    step_3 = text[text.index("\n3. **"):text.index("\n4. **")]

    assert [call for call in HANDED_BACK_IN_STEP_3 if "$S/" + call not in step_3] == []
