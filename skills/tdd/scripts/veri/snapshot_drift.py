"""Whether the skill snapshot a run's leaves launch from has changed."""
import os

import pinned_scripts
import run_dir
import run_pins
import tree_digest
import tunables


def drift(issue, scripts):
    snapshot = os.path.dirname(scripts)
    if not issue or tunables.read("VERI_SKILL_UNPINNED") == "1" \
            or not os.path.basename(snapshot).startswith(pinned_scripts.SNAPSHOT_PREFIX):
        return None
    try:
        root = run_dir.main_tree_from_files()
        digest = run_pins.snapshot_digest(issue, root)
        if digest is None:
            digest_file = run_dir.issue_file(root, issue, run_pins.SNAPSHOT_DIGEST)
            return f"the skill snapshot {snapshot} has no recorded digest {digest_file}"
        changed = tree_digest.first_change(tree_digest.parse_digest(digest), snapshot)
    except (OSError, ValueError, RecursionError) as error:
        return f"the skill snapshot {snapshot} could not be checked: {error}"
    return changed and f"the skill snapshot {changed} changed since extraction"
