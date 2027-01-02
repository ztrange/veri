"""The faked GitHub the in-process cases for owed-ops.sh's drain share."""
import importlib
import json

from veri import github_issues

from gh_login import answer_user


def _owed(monkeypatch, fake_processes, tmp_path, comments, push=(0, "", ""), state="CLOSED"):
    """veri.owed_ops with gh faked: issue 77, in <state> and labelled veri-owed, holds <comments> (a text is the owner's
    comment); origin answers <push>."""
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.owed_ops")
    github, seen = module.github, {"listed": [], "writes": []}

    def listed(*args):
        seen["listed"].append(args)
        return json.dumps([{"number": 77, "state": state}])

    monkeypatch.setattr(github_issues, "gh_issue_list", listed)
    answer_user(monkeypatch)
    monkeypatch.setattr(github, "issue_comments", lambda number: [
        body if isinstance(body, dict) else {"body": body, "user": {"login": "owner"}, "author_association": "OWNER"}
        for body in comments] + [
        {"body": body, "user": {"login": "github-actions[bot]"}, "author_association": "NONE"}
        for kind, *_, body in seen["writes"] if kind == "comment"])
    monkeypatch.setattr(github, "gh_comment_post", lambda number, body: seen["writes"].append(("comment", number, body)))
    monkeypatch.setattr(github, "gh_issue_remove_label",
                        lambda number, label: seen["writes"].append(("unlabel", number, label)))
    seen["git"] = fake_processes.answers({
        "git remote get-url origin": (0, "https://example.invalid/r.git\n", ""),
        "git push origin --delete refs/veri/runs/77": push,
    })
    return module, seen
