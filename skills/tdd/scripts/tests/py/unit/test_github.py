"""In-process cases for veri/github.py, veri's GitHub access through gh and its GraphQL→REST fallback."""
import importlib
import importlib.util
import json
import pathlib
import re
import sys

import pytest
from github_support import fake_gh
from veri import github_pulls

from conftest import SCRIPTS


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_the_module_is_importable_as_from_veri_import_github_and_as_import_veri_github(monkeypatch):
    monkeypatch.delitem(sys.modules, "veri.github", raising=False)
    monkeypatch.delattr(importlib.import_module("veri"), "github", raising=False)

    import veri.github as dotted_import
    from veri import github as from_import

    assert from_import is dotted_import
    assert pathlib.Path(from_import.__file__) == SCRIPTS / "veri" / "github.py"
    assert callable(from_import.gh_json)


def test_importing_the_module_starts_no_process_and_reads_veri_gh_json_only_when_called(fake_processes, monkeypatch, tmp_path):
    fake = fake_gh(fake_processes, {})
    systems = []
    monkeypatch.setattr("os.system", lambda command: systems.append(command))
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delitem(sys.modules, "veri.github", raising=False)
    monkeypatch.delattr(importlib.import_module("veri"), "github", raising=False)

    import veri.github as github

    assert fake.argvs + systems == []
    (tmp_path / "issues.json").write_text('[{"number":5}]')
    monkeypatch.setenv("VERI_GH_JSON", str(tmp_path))
    assert github.gh_json("issues.json", "repos/{owner}/{repo}/issues") == '[{"number":5}]'
    assert fake.argvs + systems == []


def test_published_keeps_a_veri_script_name_and_drops_every_directory_of_a_path_outside_home_4661(monkeypatch, github):
    monkeypatch.setenv("HOME", "/root")

    posted = [github.published(line) for line in ("/home/user/x/run-conductor.sh 7",
                                                  "/tmp/alice/secret/run-conductor.sh 7")]

    assert posted == ["<path>/run-conductor.sh 7", "<path>/run-conductor.sh 7"]


def test_published_leaves_a_temp_path_whose_last_component_only_starts_with_a_script_name_as_redact_local_left_it_4661(
        monkeypatch, github):
    monkeypatch.setenv("HOME", "/root")

    posted = [github.published(line) for line in ("/tmp/alice/x/foo.shell 7", "/tmp/alice/x/foo.sh.bak 7")]

    assert posted == ["<tmp>/alice/x/foo.shell 7", "<tmp>/alice/x/foo.sh.bak 7"]


def test_published_drops_a_directory_named_like_a_script_whole_with_the_path_after_it_4661(monkeypatch, github):
    monkeypatch.setenv("HOME", "/root")

    posted = [github.published(line) for line in ("/home/alice/x/foo.sh/secret 7", "/home/alice/x/foo.sh.bak 7")]

    assert posted == ["<path> 7", "<path> 7"]


def test_gh_pr_diff_names_answers_every_file_of_a_pr_spanning_two_rest_pages_when_graphql_refuses_issue_4664(fake_processes, monkeypatch, github):
    monkeypatch.setenv("VERI_GH_DRIVER", "rest")
    first = ["a/one.py", "a/two.py"] + ["a/filler-%d.py" % n for n in range(98)]
    pages = {"1": [{"filename": name} for name in first], "2": [{"filename": "b/three.py"}]}

    def answer(line, **kwargs):
        if line.startswith("gh pr "):
            return (1, "", "GraphQL: HTTP 403\n")
        page = re.search(r"[?&]page=(\d+)", line)
        if line.startswith("gh api ") and "repos/{owner}/{repo}/pulls/12/files" in line and page:
            return (0, json.dumps(pages.get(page.group(1), [])) + "\n", "")
        raise AssertionError("unexpected command: %r" % (line,))

    fake_processes.answers({}, default=answer)

    assert github_pulls.gh_pr_diff_names(12) == first + ["b/three.py"]
