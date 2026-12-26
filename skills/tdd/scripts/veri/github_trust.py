"""Who may speak for a run: the author rules github re-exports, the gh read and its cache passed in by github."""
import os

import run_dir

TRUSTED_ASSOCIATIONS = ("OWNER", "COLLABORATOR")
# Who may author a takeable issue (PRD 022.4, "Author policy at selection"): MEMBER counts here, unlike for comments,
# since an issue is taken only after someone with triage access applied the opt-in label.
ISSUE_AUTHOR_ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")


def author_association(record):
    """The REST record's `author_association`, the field GitHub sets, or "unknown" when it cannot be read (no field, not
    text, not an object)."""
    association = record.get("author_association") if isinstance(record, dict) else None
    return association if isinstance(association, str) and association else "unknown"


def trusted_author(record, associations=TRUSTED_ASSOCIATIONS):
    """Whether the REST record's author is trusted by association: its `author_association` is one of <associations>.
    The one author rule every reader shares; fail closed: an author that cannot be read is not trusted."""
    return author_association(record) in associations


def _login_record():
    """`<run>/.tdd/issue-<n>-gh-login` of the run's worktree holding the working directory, or None outside one."""
    root = run_dir.worktree_root_from_files()
    if run_dir.main_of_worktree(root) is None:
        return None
    return run_dir.issue_file(root, os.path.basename(root), "-gh-login")


def trusting_login(cache, read_login):
    """The authenticated gh login trusted_comment compares against, kept once read, in <cache> and in a run's
    worktree, so it is read at most once per run. What <read_login> raises passes through and nothing is kept: a
    long-lived reader (the dispatcher) trusts its own comments again once gh answers."""
    if "login" not in cache:
        record = _login_record()
        if record and os.path.exists(record):
            with open(record) as kept:
                cache["login"] = kept.read()
        else:
            cache["login"] = read_login()
            if record:
                with open(record, "w") as kept:
                    kept.write(cache["login"])
    return cache["login"]


def trusted_comment(comment, gh_login):
    """github.trusted_comment's rule, <gh_login> called only when the association does not already trust."""
    user = comment.get("user") if isinstance(comment, dict) else None
    login = user.get("login") if isinstance(user, dict) else None
    if not isinstance(login, str) or not login:
        return False
    return trusted_author(comment) or login == gh_login()
