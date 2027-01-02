"""Helpers the test_solvable_issues*.py files share: issue records, fake git and gh answers, and the tunables reset."""
import json
import pathlib

import pytest


@pytest.fixture(autouse=True)
def no_ambient_tunables(monkeypatch):
    for name in ("VERI_GH_JSON", "VERI_LABEL", "VERI_PRIORITY_LABEL"):
        monkeypatch.delenv(name, raising=False)


def fake_git_answering_nothing(fake_processes):
    """subprocess.run answering `git worktree list --porcelain` with nothing; any other command fails the case."""
    def fake_run(line, *rest, **kwargs):
        args = fake.argvs[-1]
        if list(args[:4]) != ["git", "worktree", "list", "--porcelain"]:
            raise AssertionError("unexpected command: %r" % (args,))
        return (0, "", "")

    fake = fake_processes.answers({}, default=fake_run)


def opted_in(number):
    return {"number": number, "title": "issue %d" % number, "state": "OPEN", "author_association": "OWNER",
            "labels": [{"name": "ready-for-agent"}], "body": "## Blocked by\n\nNone.\n"}


def labelled(number, *names):
    return dict(opted_in(number), labels=[{"name": name} for name in names])


def open_read(request):
    """The endpoint of a `gh api` path asking for open items 100 a page, in any sort, direction and page; None for any other request."""
    path, _, query = request.partition("?")
    params = dict(pair.partition("=")[::2] for pair in query.split("&"))
    asked = {name: value for name, value in params.items() if name not in ("sort", "direction", "page")}
    return path if asked == {"state": "open", "per_page": "100"} else None


def blocked_by(number, *refs):
    return dict(opted_in(number), body="## Blocked by\n\n" + "".join("- %s\n" % ref for ref in refs) + "\n## Notes\n\n#1\n")


def cli_fixtures(tmp_path, fake_processes, issues):
    """A VERI_GH_JSON directory holding `issues` and no PRs, a separate working directory, and git answering nothing."""
    fixtures, cwd = tmp_path / "fixtures", tmp_path / "cwd"
    fixtures.mkdir()
    cwd.mkdir()
    (fixtures / "issues.json").write_text(json.dumps(issues))
    (fixtures / "prs.json").write_text("[]")
    fake_git_answering_nothing(fake_processes)
    return fixtures, cwd


REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
