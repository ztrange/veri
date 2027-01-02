"""In-process cases for veri/refactor_candidates.py: the follow-up mode that prints the run's open issue."""
import importlib

import pytest
from veri import github_issues


@pytest.fixture
def github():
    return importlib.import_module("veri.github")


def test_6236_follow_up_prints_the_url_of_the_runs_open_candidates_issue_with_a_row_left_and_writes_nothing(
        monkeypatch, github, run_cli):
    import json
    url = "https://github.example/acme/widgets/issues/13"
    listed = [{"number": 12, "title": "Refactor candidates left by #42 and more",
               "url": "https://github.example/acme/widgets/issues/12",
               "body": "## lib\n- budget-spent | rename helper in lib/util.py\n"},
              {"number": 13, "title": "Refactor candidates left by #42", "url": url,
               "body": "## src\n- step-failed | split parse() in src/parse.py\n"
                       "\n## lib\n- budget-spent | rename helper in lib/util.py\n"}]
    writes = []
    for name in ("gh_issue_create", "gh_issue_edit", "gh_issue_add_label", "gh_issue_remove_label",
                 "gh_issue_comment", "gh_label_ensure"):
        monkeypatch.setattr(github, name, lambda *args, **kwargs: writes.append(args) or "", raising=False)
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: {("42", "labels"): "enhancement\nrefactor-owed\n"}[str(number), field])
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out.strip(), writes) == (0, url, []), err


@pytest.mark.parametrize("listed", [
    [],
    [{"number": 12, "title": "Refactor candidates left by #42 and more",
      "url": "https://github.example/acme/widgets/issues/12"}],
], ids=["no-issue", "longer-title-only"])
def test_6236_follow_up_with_no_open_issue_of_the_exact_title_exits_3_and_prints_nothing(
        listed, monkeypatch, github, run_cli):
    import json
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out) == (3, ""), err


@pytest.mark.parametrize("body", [
    "## src\n- step-failed | split parse() in src/parse.py\n\n## lib\n- step-failed | rename helper in lib/util.py\n",
    "The run applied every candidate.\n",
    None,
], ids=["only-step-failed", "every-candidate-applied", "no-body"])
def test_6236_follow_up_with_no_row_but_step_failed_ones_exits_3_and_prints_nothing(
        body, monkeypatch, github, run_cli):
    import json
    listed = [{"number": 13, "title": "Refactor candidates left by #42",
               "url": "https://github.example/acme/widgets/issues/13", "body": body}]
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: {("42", "labels"): "enhancement\n"}[str(number), field])
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out) == (3, ""), err


def test_6236_follow_up_of_a_run_whose_issue_is_labelled_refactor_exits_3_and_prints_nothing(
        monkeypatch, github, run_cli):
    import json
    listed = [{"number": 13, "title": "Refactor candidates left by #42",
               "url": "https://github.example/acme/widgets/issues/13",
               "body": "## lib\n- budget-spent | rename helper in lib/util.py\n"}]
    monkeypatch.setattr(github_issues, "gh_issue_list", lambda *args: json.dumps(listed))
    monkeypatch.setattr(github, "gh_issue_view",
                        lambda number, field: {("42", "labels"): "enhancement\nrefactor\n"}[str(number), field])
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out) == (3, ""), err


@pytest.mark.parametrize("refused", ["list", "labels"], ids=["issue-list-refused", "labels-read-refused"])
def test_6236_follow_up_when_github_refuses_a_read_exits_2_prints_nothing_and_carries_the_refusal(
        refused, monkeypatch, fake_processes, run_cli):
    import json
    monkeypatch.delenv("VERI_GH_JSON", raising=False)
    monkeypatch.delenv("VERI_GH_DRIVER", raising=False)
    refusal = "gh: Resource not accessible by integration (HTTP 403)"
    listed = {"number": 13, "title": "Refactor candidates left by #42", "url": "https://x/issues/13",
              "html_url": "https://x/issues/13", "body": "## lib\n- budget-spent | rename helper in lib/util.py\n"}

    def gh(line, **kwargs):
        search = line.startswith("gh api search/issues")
        if search or line.startswith("gh issue list"):
            if refused == "list":
                return (1, "", refusal)
            return (0, json.dumps({"items": [listed] if line.split()[2].endswith("&page=1") else []}
                                  if search else [listed]), "")
        return (1, "", refusal)

    fake_processes.answers({"gh": gh})
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, ["--follow-up", "42"])

    assert (code, out, refusal in err, "usage:" in err) == (2, "", True, False), err


@pytest.mark.parametrize("argv", [["--follow-up"], ["--follow-up", "abc"], ["--follow-up", "42", "extra"]],
                         ids=["no-number", "non-numeric", "extra-argument"])
def test_6236_follow_up_with_a_bad_argument_list_prints_usage_and_exits_2_making_no_github_call(
        argv, monkeypatch, github, run_cli):
    calls = []
    for name, answer in (("gh_issue_list", "[]"), ("gh_issue_view", ""), ("gh_issue_create", ""),
                         ("gh_issue_edit", ""), ("gh_issue_add_label", "")):
        monkeypatch.setattr(github_issues if name == "gh_issue_list" else github, name,
                            lambda *args, name=name, answer=answer: calls.append((name, args)) or answer)
    refactor_candidates = importlib.import_module("veri.refactor_candidates")

    code, out, err = run_cli(refactor_candidates, argv)

    assert (code, out, calls) == (2, "", []), err
    assert err.startswith("usage:") and "<issue> <owed-file>" in err and "--follow-up <issue>" in err, err
