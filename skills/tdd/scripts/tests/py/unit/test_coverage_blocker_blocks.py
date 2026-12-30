"""In-process cases for veri/coverage_blocker.py: the body it writes names the new issue as a blocker."""
import errno
import importlib
import json
import os
import pathlib

import pytest
from veri.blocked_by import blockers


@pytest.fixture
def coverage_blocker():
    return importlib.import_module("veri.coverage_blocker")


@pytest.fixture
def cover_report(tmp_path, monkeypatch):
    """The working directory moved to tmp_path, holding a cover report that says `COVERED: no` with no `MUTATION:` line (#3943)."""
    (tmp_path / ".tdd").mkdir(exist_ok=True)
    (tmp_path / ".tdd" / "develop-cover.out").write_text("COVERED: no\n")
    (tmp_path / ".tdd" / "issue-60.md").write_text("- [ ] Extract Method `parse` out of `veri/a.py:run`\n")
    monkeypatch.chdir(tmp_path)


@pytest.fixture(autouse=True)
def legacy_label(monkeypatch, coverage_blocker):
    """The repository has a `legacy` label unless a case says otherwise (#4109)."""
    monkeypatch.setattr(coverage_blocker, "gh_label_exists", lambda label: True, raising=False)


def test_main_1262_exits_0_with_the_new_issue_a_blocker_and_every_line_kept_when_the_body_has_no_blocked_by_heading(
        cover_report, monkeypatch, coverage_blocker):
    original = "## Problem\n\nx"
    written = {}

    def fake_edit(n, path):
        written[n] = pathlib.Path(path).read_text()

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: original)
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", fake_edit)

    code = coverage_blocker.main(["60"])

    body = written.get("60", "")
    assert (code, blockers(body, ""), all(line in body.split("\n") for line in original.split("\n"))) == (0, [77], True)


def test_main_1262_exits_0_with_the_new_issue_a_blocker_and_every_line_kept_when_the_blocked_by_heading_has_no_none_or_list_line(
        cover_report, monkeypatch, coverage_blocker):
    original = "## Problem\n\nx\n\n## Blocked by\n\nWaiting on the design.\n\n## Notes\n\ny"
    written = {}

    def fake_edit(n, path):
        written[n] = pathlib.Path(path).read_text()

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: original)
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", fake_edit)

    code = coverage_blocker.main(["60"])

    body = written.get("60", "")
    assert (code, blockers(body, ""), all(line in body.split("\n") for line in original.split("\n"))) == (0, [77], True)


def test_main_1262_exits_0_with_the_new_issue_a_blocker_and_every_line_kept_when_the_only_heading_is_blocked_by_with_a_colon(
        cover_report, monkeypatch, coverage_blocker):
    original = "## Problem\n\nx\n\n## Blocked by:\n\nWaiting on the design.\n\n## Notes\n\ny"
    written = {}

    def fake_edit(n, path):
        written[n] = pathlib.Path(path).read_text()

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: original)
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", fake_edit)

    code = coverage_blocker.main(["60"])

    body = written.get("60", "")
    assert (code, blockers(body, ""), all(line in body.split("\n") for line in original.split("\n"))) == (0, [77], True)


def test_main_1262_exits_0_with_the_new_issue_a_blocker_when_the_heading_carries_none_replaced_or_list_lines_kept(
        cover_report, monkeypatch, coverage_blocker):
    written = {}

    def fake_edit(n, path):
        written[n] = pathlib.Path(path).read_text()

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", fake_edit)

    seen = []
    for original, expected in (("## Problem\n\nx\n\n## Blocked by\n\nNone.\n\nTest command: make test", [77]),
                               ("## Problem\n\nx\n\n## Blocked by\n\n- #5\n- #6\n\nTest command: make test", [5, 6, 77])):
        monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field, body=original: body)
        code = coverage_blocker.main(["60"])
        body = written.get("60", "")
        kept = [line for line in original.split("\n") if line != "None."]
        lines = body.split("\n")
        seen.append((code, sorted(blockers(body, "")), all(line in lines for line in kept), "None." in lines, expected))

    assert [(c, b, k, n) for c, b, k, n, _ in seen] == [(0, e, True, False) for *_, e in seen]


def test_main_1262_writes_nothing_exits_2_and_names_the_issue_on_stderr_when_the_create_answers_no_issue_number(
        cover_report, monkeypatch, capsys, coverage_blocker):
    edits = []

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create", lambda title, text, *extra, **fields: "")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: edits.append(n))

    code = coverage_blocker.main(["60"])

    assert (code, edits, "60" in capsys.readouterr().err) == (2, [], True)


def test_main_1262_writes_nothing_and_exits_2_when_the_new_issue_is_numbered_but_the_body_it_would_write_still_reads_as_unblocked(
        cover_report, monkeypatch, capsys, coverage_blocker):
    edits = []

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view",
                        lambda n, field: "## Blocked by\n\nfoo\n\n## Blocked by\n\n- #5")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: edits.append(n))

    code = coverage_blocker.main(["60"])

    assert (code, edits, "60" in capsys.readouterr().err) == (2, [], True)


def test_main_1262_writes_the_blocker_directly_under_a_heading_followed_by_prose_and_keeps_every_byte_of_the_prose(
        cover_report, monkeypatch, coverage_blocker):
    written = {}

    def fake_edit(n, path):
        written[n] = pathlib.Path(path).read_text()

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view",
                        lambda n, field: "## Problem\n\nx\n\n## Blocked by\nWaiting on design.\n\n## Notes\n\ny")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", fake_edit)

    code = coverage_blocker.main(["60"])

    assert (code, written.get("60")) == (
        0, "## Problem\n\nx\n\n## Blocked by\n- #77\nWaiting on design.\n\n## Notes\n\ny\n")


def test_main_3721_files_a_cover_issue_whose_body_opens_with_a_problem_heading_over_the_refusal_text(
        cover_report, monkeypatch, coverage_blocker):
    created = []

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    coverage_blocker.main(["60"])

    body = created[0] if created else ""
    lines = body.split("\n")
    assert (lines[0], "Refactor #60 refused" in "\n".join(lines[1:])) == ("## Problem", True)


def test_main_3721_files_a_cover_issue_whose_blocked_by_section_holds_the_line_none(
        monkeypatch, tmp_path, coverage_blocker):
    created = []
    mutation = "MUTATION: veri/status.py: recover_prs `if single.returncode != 0` -> `False`"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text("COVERED: no\n" + mutation + "\n")
    (tmp_path / ".tdd" / "issue-60.md").write_text("- [ ] Extract Method `parse` out of `veri/a.py:run`\n")
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    coverage_blocker.main(["60"])

    body = created[0] if created else ""
    section = body.split("\n## Blocked by\n", 1)[1] if "\n## Blocked by\n" in body else ""
    section_lines = [line for line in section.split("\n## ", 1)[0].split("\n") if line.strip()]
    assert section_lines == ["None."]


def test_main_3721_files_a_cover_issue_whose_last_line_is_the_test_command_of_the_all_tier(
        monkeypatch, tmp_path, coverage_blocker):
    created = []
    mutation = "MUTATION: veri/status.py: recover_prs `if single.returncode != 0` -> `False`"
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text("COVERED: no\n" + mutation + "\n")
    (tmp_path / ".tdd" / "issue-60.md").write_text("- [ ] Extract Method `parse` out of `veri/a.py:run`\n")
    (tmp_path / "CLAUDE.md").write_text("veri: fast tests: `make quick`\nveri: all tests: `make everything`\n")
    monkeypatch.chdir(tmp_path)

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    coverage_blocker.main(["60"])

    body = created[0] if created else ""
    assert body.rstrip("\n").split("\n")[-1] == "Test command: make everything"


def test_6569_an_all_tier_test_command_holding_bytes_that_are_not_utf_8_is_carried_into_the_filed_issues_test_command_line(
        cover_report, monkeypatch, tmp_path, coverage_blocker):
    (tmp_path / "CLAUDE.md").write_bytes(b"veri: fast tests: `make quick`\nveri: all tests: `make every\xffthing`\n")
    created = []
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    code = coverage_blocker.main(["60"])

    lines = [os.fsencode(line) for body in created for line in body.split("\n") if line.startswith("Test command:")]
    assert (code, lines) == (0, [b"Test command: make every\xffthing"])


def test_main_3721_files_a_cover_issue_carrying_filed_by_the_lane_after_the_last_colon_of_the_label_or_main(
        cover_report, monkeypatch, tmp_path, coverage_blocker):
    monkeypatch.chdir(tmp_path)
    seen = {}
    current = []

    def fake_create(title, text, *extra, **fields):
        current.extend(str(v) for v in (*extra, *fields.values()))
        return "https://github.com/owner/name/issues/77\n"

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create", fake_create)
    monkeypatch.setattr(coverage_blocker, "gh_issue_add_label", lambda n, label: current.append(label), raising=False)
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    for label, lane in (("ready-for-agent:mu", "mu"), ("ready-for-agent", "main"), ("a:b:c", "c")):
        current.clear()
        monkeypatch.setenv("VERI_LABEL", label)
        coverage_blocker.main(["60"])
        seen[label] = "filed-by:" + lane in current

    assert seen == {"ready-for-agent:mu": True, "ready-for-agent": True, "a:b:c": True}


def _label_run(monkeypatch, tmp_path, coverage_blocker, report):
    labels = []
    (tmp_path / ".tdd").mkdir(parents=True, exist_ok=True)
    if report is not None:
        (tmp_path / ".tdd" / "develop-cover.out").write_text(report)
        (tmp_path / ".tdd" / "issue-60.md").write_text("- [ ] Extract Method `parse` out of `veri/a.py:run`\n")
    monkeypatch.chdir(tmp_path)

    def fake_create(title, text, *extra, **fields):
        labels.extend(str(v) for v in (*extra, *fields.values()))
        return "https://github.com/owner/name/issues/77\n"

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create", fake_create)
    monkeypatch.setattr(coverage_blocker, "gh_issue_add_label", lambda n, label: labels.append(label), raising=False)
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)
    coverage_blocker.main(["60"])
    return labels


def test_main_3721_files_a_cover_issue_carrying_ready_for_agent_when_veri_label_is_unset(
        monkeypatch, tmp_path, coverage_blocker):
    monkeypatch.delenv("VERI_LABEL", raising=False)

    labels = _label_run(monkeypatch, tmp_path, coverage_blocker, "COVERED: no\nMUTATION: veri/a.py: f `x` -> `y`\n")

    assert "ready-for-agent" in labels


def test_main_3721_files_a_cover_issue_without_the_opt_in_label_when_the_probe_gave_no_mutation_line(
        monkeypatch, tmp_path, coverage_blocker):
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")

    labels = {name: _label_run(monkeypatch, tmp_path / name, coverage_blocker, report)
              for name, report in (("none", ""), ("nomut", "COVERED: no\nCAUGHT_BY: NONE\n"))}

    assert {k: ("ready-for-agent:mu" in v, "filed-by:mu" in v) for k, v in labels.items()} == {
        "none": (False, True), "nomut": (False, True)}


LEDGER = ("# Plan for #60\n\n- [x] Extract Method `parse` out of `veri/a.py:run`\n"
          "- [ ] Inline Variable `tmp` in `veri/a.py:parse` ⟦criterion 2⟧\n- [ ] Rename `x` to `count`\n")


def _region_run(monkeypatch, tmp_path, coverage_blocker, ledger, open_issues="[]"):
    created = []
    (tmp_path / ".tdd").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".tdd" / "develop-cover.out").write_text("COVERED: no\nMUTATION: veri/a.py: parse `x` -> `y`\n")
    if ledger is not None:
        (tmp_path / ".tdd" / "issue-60.md").write_text(ledger)
    monkeypatch.chdir(tmp_path)
    edited = []
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: open_issues)
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: edited.append(n))
    return coverage_blocker.main(["60"]), created, edited


def _section(body, heading):
    return body.split("\n## " + heading + "\n", 1)[1].split("\n## ", 1)[0].strip("\n") if "\n## " + heading + "\n" in body else None


def test_main_4109_files_a_region_section_holding_the_refactor_steps_ledger_line_as_current_or_last_done_prints_it(
        monkeypatch, tmp_path, coverage_blocker):
    lines = {}
    for name, ledger in (("open", LEDGER), ("done", LEDGER.replace("- [ ]", "- [x]"))):
        code, created, _ = _region_run(monkeypatch, tmp_path / name, coverage_blocker, ledger)
        lines[name] = (code, _section(created[0], "Region") if created else None)

    assert lines == {"open": (0, "Inline Variable `tmp` in `veri/a.py:parse` ⟦criterion 2⟧"),
                     "done": (0, "Rename `x` to `count`")}


def test_main_4109_places_the_region_section_after_the_problem_and_before_the_acceptance_criteria(
        monkeypatch, tmp_path, coverage_blocker):
    _, created, _ = _region_run(monkeypatch, tmp_path, coverage_blocker, LEDGER)

    headings = [line for line in (created[0] if created else "").split("\n") if line.startswith("## ")]
    assert headings == ["## Problem", "## Region", "## Acceptance criteria", "## Blocked by"]


def test_main_4109_exits_2_filing_and_editing_nothing_naming_the_ledger_when_it_is_absent_or_holds_no_step(
        monkeypatch, tmp_path, coverage_blocker, capsys):
    seen = {}
    for name, ledger in (("absent", None), ("empty", "# Plan for #60\n")):
        code, created, edited = _region_run(monkeypatch, tmp_path / name, coverage_blocker, ledger)
        seen[name] = (code, created, edited, ".tdd/issue-60.md" in capsys.readouterr().err)

    assert seen == {"absent": (2, [], [], True), "empty": (2, [], [], True)}


def test_main_4109_blocks_on_an_old_shape_coverage_issue_already_open_with_the_title_without_relabelling_or_refiling_it(
        monkeypatch, tmp_path, coverage_blocker, capsys):
    looked_up = []
    monkeypatch.setattr(coverage_blocker, "gh_label_exists", lambda label: looked_up.append(label) or True)
    open_issues = json.dumps([{"title": "Cover the behaviour #60 refactors", "html_url": "https://github.com/owner/name/issues/55"}])

    code, created, edited = _region_run(monkeypatch, tmp_path, coverage_blocker, LEDGER, open_issues)

    assert (code, created, looked_up, edited, capsys.readouterr().out) == (
        0, [], [], ["60"], "https://github.com/owner/name/issues/55\n")


def test_main_6328_files_the_issue_titled_replace_the_untested_code_n_changes_and_a_rerun_reuses_it_without_filing_again(
        cover_report, monkeypatch, capsys, coverage_blocker):
    filed = []
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: json.dumps(
        [{"title": title, "html_url": "https://github.com/owner/name/issues/77"} for title in filed]))
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: filed.append(title) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    codes = (coverage_blocker.main(["60"]), coverage_blocker.main(["60"]))

    assert (codes, filed, capsys.readouterr().out) == (
        (0, 0), ["Replace the untested code #60 changes"], "https://github.com/owner/name/issues/77\n" * 2)


@pytest.mark.parametrize("report", [
    "COVERED: no\nMUTATION: veri/a.py: parse `x` -> `y`\nMUTATION: veri/a.py: parse `0` -> `1`\n",
    "COVERED: no\n",
], ids=["mutation-lines", "no-mutation-line"])
def test_main_6328_files_one_replace_by_tdd_criterion_and_a_problem_that_asks_for_no_surrounding_tests(
        monkeypatch, tmp_path, coverage_blocker, report):
    created = []
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text(report)
    (tmp_path / ".tdd" / "issue-60.md").write_text(LEDGER)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    code = coverage_blocker.main(["60"])

    body = created[0] if created else ""
    section = _section(body, "Acceptance criteria") or ""
    criteria = [line.lower() for line in section.split("\n") if line.startswith("- [ ] ")]
    problem = (_section("\n" + body, "Problem") or "").lower()
    assert (code, len(criteria)) == (0, 1)
    assert [word for word in ("replaced", "tdd", "deleted", "pins") if word not in criteria[0]] == []
    assert [word for word in ("mutation", "veri/a.py", "case") if word in section.lower()] == []
    assert ("replaced first" in problem, "surround" in problem) == (True, False)


def test_main_6328_lists_each_mutation_line_of_an_uncovered_report_whole_and_in_report_order_under_problem(
        monkeypatch, tmp_path, coverage_blocker):
    mutations = ["MUTATION: veri/status.py: recover_prs `if single.returncode != 0` -> `False`",
                 "MUTATION: veri/a.py: parse `x  +  1` -> `x - 1` (line 12: the `## Blocked by` scan)",
                 "MUTATION: veri/a.py: parse `0` -> `1`"]
    created = []
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text(
        "COVERED: no\n%s\n%s\nCAUGHT_BY: NONE\n%s\n" % tuple(mutations))
    (tmp_path / ".tdd" / "issue-60.md").write_text(LEDGER)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    code = coverage_blocker.main(["60"])

    problem = _section("\n" + (created[0] if created else ""), "Problem") or ""
    listed = [line[line.index("MUTATION:"):] for line in problem.split("\n") if "MUTATION:" in line]
    assert (code, listed) == (0, mutations)


def _report_run(monkeypatch, tmp_path, coverage_blocker, report):
    created = []
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text(report)
    (tmp_path / ".tdd" / "issue-60.md").write_text(LEDGER)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields: created.append(text) or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)
    return coverage_blocker.main(["60"]), created


@pytest.mark.parametrize("report", [
    "COVERED: no\nCAUGHT_BY: NONE\n",
    "COVERED: yes\nMUTATION: veri/a.py: parse `x` -> `y`\n",
], ids=["uncovered-no-mutation-line", "covered-with-mutation-line"])
def test_main_6328_lists_and_announces_no_break_when_the_report_gives_none_to_list(
        monkeypatch, tmp_path, coverage_blocker, report):
    code, created = _report_run(monkeypatch, tmp_path, coverage_blocker, report)

    body = created[0] if created else ""
    problem = _section("\n" + body, "Problem") or ""
    announcing = [line for line in problem.split("\n")
                  if "break" in line.lower() or "nobody noticed" in line.lower() or line.rstrip().endswith(":")]
    assert (code, len(created), "MUTATION:" in body, announcing) == (0, 1, False, [])


def test_main_6328_files_the_issue_with_only_the_opt_in_and_filed_by_labels_without_looking_up_legacy_whatever_the_lookup_would_answer(
        monkeypatch, tmp_path, coverage_blocker, capsys):
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    seen = {}
    for name, answer in (("present", True), ("absent", False), ("no-answer", None)):
        looked_up = []

        def fake_lookup(label, answer=answer, looked_up=looked_up):
            looked_up.append(label)
            if answer is None:
                raise coverage_blocker.NoAnswer("HTTP 502")
            return answer

        monkeypatch.setattr(coverage_blocker, "gh_label_exists", fake_lookup, raising=False)

        labels = _label_run(monkeypatch, tmp_path / name, coverage_blocker,
                            "COVERED: no\nMUTATION: veri/a.py: parse `x` -> `y`\n")

        seen[name] = (sorted(labels), looked_up, capsys.readouterr().err)

    expected = (["filed-by:mu", "ready-for-agent:mu"], [], "")
    assert seen == {"present": expected, "absent": expected, "no-answer": expected}


OVERSIZE_SEAM = "Seam `render` in `veri/b.py` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"
TWO_REGIONS = "\n".join(
    ["# Plan for #60", "",
     "- [ ] Seam `parse` in `veri/a.py` ⟦phases: seam,surround⟧ ⟦criterion 1⟧"]
    + ["- [ ] parse behaviour %d ⟦replacement⟧ ⟦criterion 1⟧" % i for i in range(2)]
    + ["- [ ] " + OVERSIZE_SEAM]
    + ["- [ ] render behaviour %d ⟦replacement⟧ ⟦criterion 1⟧" % i for i in range(5)]) + "\n"


def test_main_6328_files_and_blocks_on_the_issue_for_the_oversize_region_when_there_is_no_cover_report(
        monkeypatch, tmp_path, coverage_blocker):
    monkeypatch.setenv("VERI_LABEL", "ready-for-agent:mu")
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-60.md").write_text(TWO_REGIONS)
    monkeypatch.chdir(tmp_path)
    created, labels, written = [], [], {}

    def fake_create(title, text, *extra, **fields):
        created.append(text)
        labels.extend(extra)
        return "https://github.com/owner/name/issues/77\n"

    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create", fake_create)
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Blocked by\n\nNone\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit",
                        lambda n, path: written.update({n: pathlib.Path(path).read_text()}))

    code = coverage_blocker.main(["60"])

    assert (code, len(created)) == (0, 1)
    body = "\n" + created[0]
    problem = _section(body, "Problem").lower()
    criteria = [line.lower() for line in _section(body, "Acceptance criteria").split("\n") if line.startswith("- [ ] ")]
    assert _section(body, "Region") == OVERSIZE_SEAM
    assert ("more than four" in problem, "replacement" in problem) == (True, True)
    assert [word for word in ("probe", "covered", "mutation:") if word in problem] == []
    assert len(criteria) == 1
    assert [word for word in ("replaced", "tdd", "deleted", "pins") if word not in criteria[0]] == []
    assert sorted(labels) == ["filed-by:mu", "ready-for-agent:mu"]
    assert blockers(written.get("60", ""), "") == [77]


def test_main_6328_exits_2_naming_the_report_and_writes_no_issue_when_no_region_has_more_than_four_replacement_steps(
        monkeypatch, tmp_path, coverage_blocker, capsys):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "issue-60.md").write_text("\n".join(
        ["# Plan for #60", ""]
        + [line for name in ("parse", "render")
           for line in ["- [ ] Seam `%s` in `veri/a.py` ⟦phases: seam,surround⟧ ⟦criterion 1⟧" % name]
           + ["- [ ] %s behaviour %d ⟦replacement⟧ ⟦criterion 1⟧" % (name, i) for i in range(4)]]) + "\n")
    monkeypatch.chdir(tmp_path)
    writes = []
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create",
                        lambda title, text, *extra, **fields:
                        writes.append("create") or "https://github.com/owner/name/issues/77\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Blocked by\n\nNone\n")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: writes.append("edit"))

    code = coverage_blocker.main(["60"])

    captured = capsys.readouterr()
    assert (code, writes, captured.out, ".tdd/develop-cover.out" in captured.err) == (2, [], "", True)


@pytest.mark.parametrize("unreadable", [".tdd/develop-cover.out", ".tdd/issue-60.md"], ids=["report", "ledger"])
def test_main_6530_writes_the_whole_prefixed_cannot_read_line_for_an_unreadable_report_or_ledger(
        monkeypatch, tmp_path, coverage_blocker, capsys, unreadable):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text("COVERED: no\n")
    (tmp_path / ".tdd" / "issue-60.md").write_text(LEDGER)
    (tmp_path / unreadable).unlink()
    (tmp_path / unreadable).mkdir()
    monkeypatch.chdir(tmp_path)

    code = coverage_blocker.main(["60"])

    shown = "./" + unreadable if unreadable.endswith(".md") else unreadable
    assert (code, capsys.readouterr().err) == (
        2, "coverage-blocker.sh: cannot read %s: %s\n" % (shown, os.strerror(errno.EISDIR)))


def test_main_6530_writes_the_whole_prefixed_no_step_line_for_a_ledger_holding_no_step(
        monkeypatch, tmp_path, coverage_blocker, capsys):
    (tmp_path / ".tdd").mkdir()
    (tmp_path / ".tdd" / "develop-cover.out").write_text("COVERED: no\n")
    (tmp_path / ".tdd" / "issue-60.md").write_text("# Plan for #60\n")
    monkeypatch.chdir(tmp_path)

    code = coverage_blocker.main(["60"])

    assert (code, capsys.readouterr().err) == (
        2, "coverage-blocker.sh: ./.tdd/issue-60.md holds no step to name as the region\n")


def test_main_6530_writes_the_whole_prefixed_could_not_block_line_when_the_refactor_issue_cannot_be_blocked(
        cover_report, monkeypatch, capsys, coverage_blocker):
    monkeypatch.setattr(coverage_blocker, "gh_rest_list", lambda path: "[]")
    monkeypatch.setattr(coverage_blocker, "gh_issue_create", lambda title, text, *extra, **fields: "")
    monkeypatch.setattr(coverage_blocker, "gh_issue_view", lambda n, field: "## Problem\n\nx")
    monkeypatch.setattr(coverage_blocker, "gh_issue_edit", lambda n, path: None)

    code = coverage_blocker.main(["60"])

    assert (code, capsys.readouterr().err) == (
        2, "coverage-blocker.sh: could not block issue 60 on the new coverage issue\n")
