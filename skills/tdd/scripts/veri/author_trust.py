"""Whose comments and issues veri trusts: the authenticated gh login and the author-association rules."""
import json
import os
import subprocess

import github
import run_dir


def authenticated_login():
    """The login `gh` is authenticated as (`gh api user`), read with gh's stderr captured and not echoed; NoAnswer whose
    detail is that stderr when it cannot be read."""
    run = github.gh_api("user", stderr=subprocess.PIPE)
    try:
        login = json.loads(run.stdout or "null").get("login") if run.returncode == 0 else None
    except (ValueError, AttributeError):
        login = None
    if not login:
        raise github.NoAnswer("", run.stderr or "gh api user named no login")
    return login


TRUSTED_ASSOCIATIONS = ("OWNER", "COLLABORATOR")
# Who may author a takeable issue (PRD 022.4, "Author policy at selection"): MEMBER counts here, unlike for comments,
# since an issue is taken only after someone with triage access applied the opt-in label.
ISSUE_AUTHOR_ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")
_TRUSTING_LOGIN = {}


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


def login_once_per_run():
    """The authenticated gh login, from the run's record when there is one, else read from gh and kept there; NoAnswer,
    with nothing kept, when gh gave none."""
    record = _login_record()
    if record and os.path.exists(record):
        with open(record) as kept:
            return kept.read()
    login = authenticated_login()
    if record:
        with open(record, "w") as kept:
            kept.write(login)
    return login


def _trusting_login():
    """The authenticated gh login trusted_comment compares against, kept once read, in the process and in a run's
    worktree, so it is read at most once per run; None when gh gave none, so the association alone answers and the
    caller is not stopped. A failed read is not kept: a long-lived reader (the dispatcher) trusts its own comments
    again once gh answers."""
    kept = "login"
    if kept not in _TRUSTING_LOGIN:
        try:
            _TRUSTING_LOGIN[kept] = login_once_per_run()
        except github.NoAnswer:
            return None
    return _TRUSTING_LOGIN[kept]


def trusted_comment(comment):
    """Whether the REST comment object <comment> may speak for a run (PRD 022.3): its `author_association` is OWNER or
    COLLABORATOR, or its `user.login` is the authenticated gh user's. Decided from the fields GitHub sets, never from
    the body; fail closed: a record whose author cannot be read (not an object, no user, a deleted user, no login) is
    not trusted, nor is an association the rule does not list."""
    user = comment.get("user") if isinstance(comment, dict) else None
    login = user.get("login") if isinstance(user, dict) else None
    if not isinstance(login, str) or not login:
        return False
    return trusted_author(comment) or login == _trusting_login()
