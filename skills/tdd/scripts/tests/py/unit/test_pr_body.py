"""In-process cases for veri/pr_body.py, the module pr-body.sh is a shim over."""
import importlib
import json

import pytest


@pytest.fixture
def pr_body():
    return importlib.import_module("veri.pr_body")


def test_main_with_no_argument_exits_2_with_a_usage_line_naming_pr_number_and_body_file_3453(run_cli, pr_body):
    code, out, err = run_cli(pr_body, [])

    assert (code, out) == (2, "")
    assert "pr-body.sh <pr-number> <body-file>" in err


BEGIN, END = "<!-- veri:run-body -->", "<!-- /veri:run-body -->"


def fake_gh_pr_body(fake_processes, current):
    """gh answered as GitHub: a body read gives <current>; a body write is recorded. Returns the written bodies."""
    written = []

    def gh(line, **kwargs):
        words = [str(arg) for arg in fake.argvs[-1]]
        body = [a[len("body="):] for a in words if a.startswith("body=")]
        if kwargs.get("input") is not None:
            body.append(kwargs["input"])
        if body:
            written.extend(body)
            return 0, "{}", ""
        return 0, current if ("--jq" in words or "-q" in words) else json.dumps({"body": current}), ""

    fake = fake_processes.answers({"gh": gh})
    return written


def test_main_writes_a_run_part_holding_backslash_sequences_verbatim_3453(run_cli, pr_body, fake_processes, tmp_path):
    mine = "Closes #7 — keeps \\1 and \\g<0> and a lone \\"
    current = "%s\nCloses #7 — work in progress\n%s\n\n## Review notes\n" % (BEGIN, END)
    written = fake_gh_pr_body(fake_processes, current)
    body_file = tmp_path / "body.md"
    body_file.write_text(mine)

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert written == ["%s\n%s\n%s\n\n## Review notes\n" % (BEGIN, mine, END)]


def test_main_on_a_body_with_no_run_part_writes_the_file_as_the_run_part_so_the_next_write_keeps_appended_notes_3453(run_cli, pr_body, fake_processes, tmp_path):
    notes = "## Review notes\n\n- appended later\n"
    body_file = tmp_path / "body.md"
    body_file.write_text("Closes #7 — ready: 5 of 5 steps done")
    first = fake_gh_pr_body(fake_processes, "")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert first == ["%s\nCloses #7 — ready: 5 of 5 steps done\n%s" % (BEGIN, END)]

    second = fake_gh_pr_body(fake_processes, first[0] + "\n\n" + notes)
    body_file.write_text("Closes #7 — resumed: 5 of 5 steps done")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert len(second) == 1
    assert notes in second[0]
    assert "resumed" in second[0]
    assert "ready" not in second[0]


def test_main_writes_the_body_redacted_a_token_and_a_listed_value_replaced_issue_3968(run_cli, pr_body, fake_processes, tmp_path, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "fake-gh-token-value")
    token = "github_pat_" + "FAKEfake0123" * 2 + "_" + "FAKEfake0123" * 5
    written = fake_gh_pr_body(fake_processes, "")
    body_file = tmp_path / "body.md"
    body_file.write_text("step 3 FAIL_OUTPUT: %s fake-gh-token-value" % token)

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert (code, written) == (0, ["%s\nstep 3 FAIL_OUTPUT: [redacted] [redacted]\n%s" % (BEGIN, END)]), err


def test_main_when_the_current_body_cannot_be_read_exits_2_naming_the_pr_and_writes_nothing_3453(run_cli, pr_body, fake_processes, tmp_path):
    fake = fake_processes.answers({"gh": (1, "", "HTTP 502")})
    body_file = tmp_path / "body.md"
    body_file.write_text("Closes #7 — ready: 5 of 5 steps done")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 2
    assert "42" in err
    assert [c for c in fake.argvs if "PATCH" in c or any(str(a).startswith("body=") for a in c)] == []


def test_main_on_a_null_body_treats_it_as_empty_and_writes_the_file_as_the_run_part_3453(run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, None)
    body_file = tmp_path / "body.md"
    body_file.write_text("Closes #7 — ready: 5 of 5 steps done")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert written == ["%s\n%s\n%s" % (BEGIN, "Closes #7 — ready: 5 of 5 steps done", END)]


def test_main_when_the_write_of_the_body_fails_exits_2_naming_the_pr_3453(run_cli, pr_body, fake_processes, tmp_path):
    def gh(line, **kwargs):
        words = [str(arg) for arg in fake.argvs[-1]]
        if "PATCH" in words or any(a.startswith("body=") for a in words):
            return 1, "", "HTTP 502"
        return 0, json.dumps({"body": ""}), ""

    fake = fake_processes.answers({"gh": gh})
    body_file = tmp_path / "body.md"
    body_file.write_text("Closes #7 — ready: 5 of 5 steps done")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 2
    assert "42" in err


def test_main_on_a_legacy_body_with_no_run_markers_replaces_it_with_the_run_part_alone_3453(run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "Closes #7 — legacy text a run wrote before markers")
    body_file = tmp_path / "body.md"
    body_file.write_text("Closes #7 — ready: 5 of 5 steps done")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert written == ["%s\n%s\n%s" % (BEGIN, "Closes #7 — ready: 5 of 5 steps done", END)]
    assert "legacy text" not in written[0]


def test_main_with_an_extra_argument_exits_2_with_the_usage_line_and_writes_nothing_3453(run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "%s\nCloses #7\n%s\n" % (BEGIN, END))
    body_file = tmp_path / "body.md"
    body_file.write_text("Closes #7 — ready: 5 of 5 steps done")

    code, out, err = run_cli(pr_body, ["42", str(body_file), "extra"])

    assert (code, out) == (2, "")
    assert "pr-body.sh <pr-number> <body-file>" in err
    assert written == []


def test_main_keeps_foreign_text_between_two_run_parts_byte_identical_3502(run_cli, pr_body, fake_processes, tmp_path):
    foreign = "## Review notes\nhuman text"
    current = "%s\na\n%s\n\n%s\n\n%s\nb\n%s" % (BEGIN, END, foreign, BEGIN, END)
    written = fake_gh_pr_body(fake_processes, current)
    body_file = tmp_path / "body.md"
    body_file.write_text("new")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert written == ["%s\nnew\n%s\n\n%s\n\n%s\nnew\n%s" % (BEGIN, END, foreign, BEGIN, END)]


def test_main_writes_no_local_path_host_or_account_name_in_the_lint_section_or_any_other_line_4122(
        run_cli, pr_body, fake_processes, tmp_path, monkeypatch):
    home = tmp_path / "home-of-zorblat"
    run = home / "code" / "repo"
    temp = tmp_path / "temp-of-zorblat"
    run.mkdir(parents=True)
    temp.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("TMPDIR", str(temp))
    monkeypatch.setattr(importlib.import_module("tempfile"), "tempdir", str(temp))
    monkeypatch.setattr(importlib.import_module("socket"), "gethostname", lambda: "zorblat-mbp.local")
    written = fake_gh_pr_body(fake_processes, "")
    body_file = tmp_path / "body.md"
    body_file.write_text(
        "## Summary\nbuilt in %s/scratch on zorblat-mbp as home-of-zorblat\n\n"
        "### Lint\n\n`make lint` exited 1.\n\n~~~text\n%s/src/a.py:3: E1 unused\n"
        "/var/folders/ab/cd0123/T/tmp9/x.py:1: E2\n%s/notes.txt: W3 (home-of-zorblat@zorblat-mbp)\n~~~\n"
        % (temp, str(run).lower(), home))

    code, out, err = run_cli(pr_body, ["42", str(body_file)], cwd=str(run))

    sent = written[0].lower() if written else ""
    assert (code, err, [leak for leak in (str(tmp_path).lower(), "/var/folders/", "zorblat-mbp", "home-of-zorblat")
                        if leak in sent], "`make lint` exited 1." in sent) == (0, "", [], True)


def test_6569_main_with_a_moved_gaps_file_beside_the_body_file_ends_the_run_part_with_every_gap_and_the_issue_naming_it(
        run_cli, pr_body, fake_processes, tmp_path):
    notes = "## Review notes\n\n- appended later\n"
    written = fake_gh_pr_body(fake_processes, "%s\nwork in progress\n%s\n\n%s" % (BEGIN, END, notes))
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n\n## Summary\n\nthe gears moved\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused | #99\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    run_part, _, rest = written[0].partition(END)
    before, _, section = run_part.partition("\n## Untested code this run only moved\n")
    listed = [[any(all(part in line for part in (*gap, issue)) for line in section.split("\n"))
               for gap, issue in ((("lib/gears.py", "mesh", "an empty train raises"), "#40"),
                                  (("lib/springs.py", "recoil", "a slack spring is refused"), "#99"))]]
    assert ("the gears moved" in before, listed, "\n## " in section, rest) == (
        True, [[True, True]], False, "\n\n" + notes)


def test_6569_main_with_the_green_half_body_file_beside_a_moved_gaps_file_ends_the_run_part_with_the_section(
        run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "%s\nwork in progress\n%s" % (BEGIN, END))
    run_dir = tmp_path / ".tdd"
    run_dir.mkdir()
    (run_dir / "green-half-pr-body.md").write_text(
        "Closes #12 — work in progress: 2 of 3 steps done. The ledger .tdd/issue-12.md is the source of truth.\n")
    (run_dir / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")

    code, out, err = run_cli(pr_body, ["42", ".tdd/green-half-pr-body.md"], cwd=str(tmp_path))

    assert code == 0, err
    _, heading, section = written[0].partition(END)[0].partition("\n## Untested code this run only moved\n")
    listed = any(all(part in line for part in ("lib/gears.py", "mesh", "an empty train raises", "#40"))
                 for line in section.split("\n"))
    assert (bool(heading), listed) == (True, True)


def test_6569_main_with_a_gap_whose_issue_is_only_queued_lists_it_in_the_section_as_named_by_a_queued_issue(
        run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "%s\nwork in progress\n%s" % (BEGIN, END))
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | a queued issue\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    section = written[0].partition(END)[0].partition("\n## Untested code this run only moved\n")[2]
    named = [("queued issue" in line, "#" in line) for line in section.split("\n") if "an empty train raises" in line]
    assert named == [(True, False)]


def test_6569_main_a_second_write_over_a_body_holding_the_moved_gaps_section_leaves_it_there_once(
        run_cli, pr_body, fake_processes, tmp_path):
    notes = "## Review notes\n\n- appended later\n"
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    first = fake_gh_pr_body(fake_processes, "")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    second = fake_gh_pr_body(fake_processes, first[0] + "\n\n" + notes)

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert (second[0].count("## Untested code this run only moved"), second[0].count("an empty train raises"),
            notes in second[0]) == (1, 1, True)


def test_6569_main_writes_each_gap_of_the_moved_gaps_section_as_its_own_dash_bullet(
        run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "%s\nwork in progress\n%s" % (BEGIN, END))
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n"
        "MOVED_GAP: lib/springs.py | recoil | a slack spring is refused | #99\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    section = written[0].partition(END)[0].partition("\n## Untested code this run only moved\n")[2]
    bullets = [(line[:2], "an empty train raises" in line, "a slack spring is refused" in line)
               for line in section.split("\n") if line]
    assert bullets == [("- ", True, False), ("- ", False, True)]


def test_6655_main_ends_the_run_part_after_the_moved_gaps_with_one_bullet_per_unchecked_line_of_the_reason_file(
        run_cli, pr_body, fake_processes, tmp_path):
    notes = "## Review notes\n\n- appended later\n"
    written = fake_gh_pr_body(fake_processes, "%s\nwork in progress\n%s\n\n%s" % (BEGIN, END, notes))
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (tmp_path / "verify-branch.reason").write_text(
        "UNCHECKED: the gears mesh\n"
        "the branch meets every criterion, none left UNCHECKED: here\n"
        "- UNCHECKED: the spring recoils\n"
        "UNPINNED: the clock ticks\n"
        "1. UNCHECKED: the bell rings\n"
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises\n"
        "  * UNCHECKED: the hand sweeps\n"
        "2) UNCHECKED: the case shuts\n"
        "Unchecked: the door swings\n"
        "- `UNCHECKED: the latch drops`\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    run_part, _, rest = written[0].partition(END)
    before, _, section = run_part.partition("\n## Behaviours the last review could not check\n")
    assert ("## Untested code this run only moved" in before, [line for line in section.split("\n") if line], rest) == (
        True,
        ["- UNCHECKED: the gears mesh", "- UNCHECKED: the spring recoils", "- UNCHECKED: the bell rings",
         "- UNCHECKED: the hand sweeps", "- UNCHECKED: the case shuts", "- Unchecked: the door swings",
         "- `UNCHECKED: the latch drops`"],
        "\n\n" + notes)


@pytest.mark.parametrize("reason", [
    "every criterion is pinned\n",
    "UNCHECKED: none\n",
    "UNCHECKED: None.\nevery criterion is pinned\n",
    "- unchecked: NONE\n",
], ids=["no-unchecked-line", "none", "none-full-stop", "list-prefix-any-case"])
def test_6655_main_writes_no_unchecked_section_when_the_reason_file_states_no_unchecked_behaviour(
        run_cli, pr_body, fake_processes, tmp_path, reason):
    written = fake_gh_pr_body(fake_processes, "")
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "verify-branch.reason").write_text(reason)

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert written == ["%s\nCloses #12 — ready\n\n%s" % (BEGIN, END)]


def test_6655_main_a_second_write_over_a_body_holding_the_unchecked_section_leaves_it_there_once(
        run_cli, pr_body, fake_processes, tmp_path):
    before, after = "## Before\n\n- written by hand\n\n", "\n\n## Review notes\n\n- appended later\n"
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "verify-branch.reason").write_text("UNCHECKED: the gears mesh\nUNCHECKED: the spring recoils\n")
    first = fake_gh_pr_body(fake_processes, "")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    second = fake_gh_pr_body(fake_processes, before + first[0] + after)

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    counts = [second[0].count(part) for part in ("## Behaviours the last review could not check",
                                                 "- UNCHECKED: the gears mesh", "- UNCHECKED: the spring recoils")]
    assert (counts, second) == ([1, 1, 1], [before + first[0] + after])


def test_6660_main_ends_the_run_part_with_the_removed_extra_code_bullets_of_the_ledger_beside_the_body_file(
        run_cli, pr_body, fake_processes, tmp_path):
    notes = "## Review notes\n\n- appended later\n"
    written = fake_gh_pr_body(fake_processes, "%s\nwork in progress\n%s\n\n%s" % (BEGIN, END, notes))
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] the gears mesh ⟦criterion 1⟧\n\n"
        "## Extra code this run removed\n\n"
        "- a cam lifts | nothing asks for it\n"
        "- a spring recoils | the goal is silent on it\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    run_part, _, rest = written[0].partition(END)
    _, heading, section = run_part.partition("\n## Extra code this run removed\n")
    assert (bool(heading), [line for line in section.split("\n") if line], rest) == (
        True,
        ["- a cam lifts | nothing asks for it", "- a spring recoils | the goal is silent on it"],
        "\n\n" + notes)


def test_6660_main_writes_no_removed_extra_code_section_when_the_ledger_has_no_such_heading(
        run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "")
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n- [x] the body ends with `## Extra code this run removed` ⟦criterion 1⟧\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    assert written == ["%s\nCloses #12 — ready\n\n%s" % (BEGIN, END)]


def test_6660_main_a_second_write_over_a_body_holding_the_removed_extra_code_section_leaves_it_there_once(
        run_cli, pr_body, fake_processes, tmp_path):
    before, after = "## Before\n\n- written by hand\n\n", "\n\n## Review notes\n\n- appended later\n"
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n## Extra code this run removed\n\n- a cam lifts | nothing asks for it\n")
    first = fake_gh_pr_body(fake_processes, "")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    second = fake_gh_pr_body(fake_processes, before + first[0] + after)

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    counts = [second[0].count(part) for part in ("## Extra code this run removed",
                                                 "- a cam lifts | nothing asks for it")]
    assert (counts, second) == ([1, 1], [before + first[0] + after])


def test_6660_main_puts_the_removed_extra_code_section_last_after_the_moved_gaps_and_unchecked_sections(
        run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "")
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (tmp_path / "verify-branch.reason").write_text("UNCHECKED: the spring recoils\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n## Extra code this run removed\n\n- a cam lifts | nothing asks for it\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    run_part = written[0].partition(END)[0]
    assert [line for line in run_part.split("\n") if line.startswith(("## ", "- "))] == [
        "## Untested code this run only moved",
        "- MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40",
        "## Behaviours the last review could not check",
        "- UNCHECKED: the spring recoils",
        "## Extra code this run removed",
        "- a cam lifts | nothing asks for it"]


def test_6767_main_writes_the_file_length_record_beside_the_body_file_as_a_section_ahead_of_its_other_sections(
        run_cli, pr_body, fake_processes, tmp_path):
    written = fake_gh_pr_body(fake_processes, "")
    body_file = tmp_path / "issue-12-pr-body.md"
    body_file.write_text("Closes #12 — ready\n\n## Summary\n\nthe gears moved\n")
    (tmp_path / "issue-12-file-length").write_text(
        "src/gear train.py | 612 | left out by the cap of 3 files a run\n"
        "tests/test_springs.py | 1240 | its step failed or cut too little\n")
    (tmp_path / "issue-13-file-length").write_text("src/other_run.py | 900 | left out by the cap of 3 files a run\n")
    (tmp_path / "issue-12-moved-gaps.md").write_text(
        "MOVED_GAP: lib/gears.py | mesh | an empty train raises | #40\n")
    (tmp_path / "verify-branch.reason").write_text("UNCHECKED: the spring recoils\n")
    (tmp_path / "issue-12.md").write_text(
        "# Plan for #12\n\n## Extra code this run removed\n\n- a cam lifts | nothing asks for it\n")

    code, out, err = run_cli(pr_body, ["42", str(body_file)])

    assert code == 0, err
    run_part = written[0].partition(END)[0]
    section = run_part.partition("\n### File length\n")[2].partition("\n## ")[0]
    named = [(line[:2], [all(part in line for part in parts)
                         for parts in (("src/gear train.py", "612", "left out by the cap of 3 files a run"),
                                       ("tests/test_springs.py", "1240", "its step failed or cut too little"))])
             for line in section.split("\n") if line]
    assert ([line for line in run_part.split("\n") if line.startswith("#")], named) == (
        ["## Summary", "### File length", "## Untested code this run only moved",
         "## Behaviours the last review could not check", "## Extra code this run removed"],
        [("- ", [True, False]), ("- ", [False, True])])
