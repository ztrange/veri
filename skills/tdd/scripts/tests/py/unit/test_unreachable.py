"""In-process cases for veri/unreachable.py, the module unreachable.sh is a shim over."""
import contextlib
import functools
import importlib
import io
import sys

import pytest

from conftest import SCRIPTS, fixture_root, script


def test_main_lists_an_orphan_and_returns_0_and_with_no_argument_returns_2_naming_its_usage(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    scripts = fixture_root(tmp_path)
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "orphan.sh", "echo alone")

    listed = unreachable.main([str(tmp_path)])
    listing = capsys.readouterr()
    refused = unreachable.main([])
    refusal = capsys.readouterr()

    assert (listed, listing.out, listing.err, refused, refusal.out, refusal.err) == (
        0, "orphan.sh\n", "", 2, "", "usage: unreachable.sh <repo-root>\n")


@pytest.mark.timeout(10)
def test_main_visits_reached_scripts_that_call_each_other_once_so_the_listing_finishes(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    scripts = fixture_root(tmp_path)
    script(scripts / "helper.sh", '"$(dirname "$0")/entry.sh" --again')
    script(scripts / "orphan.sh", "echo alone")

    code = unreachable.main([str(tmp_path)])
    listing = capsys.readouterr()

    assert (code, listing.out, listing.err) == (0, "orphan.sh\n", "")


def test_main_with_an_empty_argument_returns_2_naming_its_usage(capsys):
    unreachable = importlib.import_module("veri.unreachable")

    refused = unreachable.main([""])
    refusal = capsys.readouterr()

    assert (refused, refusal.out, refusal.err) == (2, "", "usage: unreachable.sh <repo-root>\n")


def test_main_lists_orphans_chained_orphans_and_tail_names_and_takes_only_bounded_names_as_mentions(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    orphans = tmp_path / "orphans"
    scripts = fixture_root(orphans)
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "orphan-top.sh", '"$(dirname "$0")/orphan-leaf.sh" "$@"')
    script(scripts / "orphan-leaf.sh", '"$(dirname "$0")/orphan-top.sh" --again')
    tail = tmp_path / "tail"
    scripts = fixture_root(tail)
    script(scripts / "helper.sh", '"$(dirname "$0")/run-leaf.sh" "$@"')
    script(scripts / "run-leaf.sh", "echo ran")
    script(scripts / "leaf.sh", "echo alone")
    bounds = tmp_path / "bounds"
    scripts = fixture_root(bounds)
    script(scripts / "helper.sh",
           "kept.sh\n# xleaf.sh 2leaf.sh my_leaf.sh v2.leaf.sh leaf.shx leaf.sh2 leaf.sh_old leaf.sh-old")
    script(scripts / "kept.sh", "echo kept")
    script(scripts / "leaf.sh", "echo alone")

    answers = []
    for root in (orphans, tail, bounds):
        code = unreachable.main([str(root)])
        captured = capsys.readouterr()
        answers.append((code, captured.out, captured.err))

    assert answers == [
        (0, "orphan-leaf.sh\norphan-top.sh\n", ""), (0, "leaf.sh\n", ""), (0, "leaf.sh\n", "")]


def test_main_does_not_list_scripts_reached_from_a_procedure_file_a_recipe_or_a_hook_and_needs_no_hooks_or_lib_directory(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    kinds = tmp_path / "kinds"
    scripts = fixture_root(kinds)
    (scripts / "lib").mkdir()
    script(scripts / "helper.sh", "echo helped")
    with (kinds / "skills" / "tdd" / "SKILL.md").open("a") as f:
        f.write("\nEach leaf follows `WORKER.md`.\n")
    (kinds / "skills" / "tdd" / "WORKER.md").write_text("# worker\n\nRun `$S/by-procedure.sh`.\n")
    (kinds / "Makefile").write_text("test:\n\t@echo ok\n\ncheck:\n\tskills/tdd/scripts/by-make.sh\n")
    script(scripts / "by-make.sh", '"$(dirname "$0")/chained-make.sh" "$@"')
    script(scripts / "chained-make.sh", "echo chained")
    (kinds / "docs" / "hooks" / "reference-transaction").write_text("#!/bin/sh\nskills/tdd/scripts/by-hook.sh\n")
    script(scripts / "by-hook.sh", 'source "$(dirname "$0")/lib/via-lib.sh"')
    (scripts / "lib" / "via-lib.sh").write_text('via_lib() { "$S/by-lib.sh"; }\n')
    script(scripts / "by-procedure.sh", "echo procedure")
    script(scripts / "by-lib.sh", "echo lib")
    script(scripts / "orphan.sh", "echo alone")
    no_hooks = tmp_path / "no-hooks"
    scripts = fixture_root(no_hooks)
    hook = no_hooks / "docs" / "hooks" / "reference-transaction"
    hook.unlink()
    hook.parent.rmdir()
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "orphan.sh", "echo alone")
    no_lib = tmp_path / "no-lib"
    scripts = fixture_root(no_lib)
    script(scripts / "helper.sh", '"$(dirname "$0")/lib.sh" "$@"')
    script(scripts / "lib.sh", "echo lib")
    script(scripts / "orphan.sh", "echo alone")

    answers = []
    for root in (kinds, no_hooks, no_lib):
        code = unreachable.main([str(root)])
        listing = capsys.readouterr()
        answers.append((code, listing.out, listing.err))

    assert answers == [(0, "orphan.sh\n", "")] * 3


def test_main_does_not_list_a_script_or_procedure_file_named_only_through_a_built_path(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    plain = tmp_path / "plain"
    scripts = fixture_root(plain)
    script(scripts / "helper.sh", 'for kind in red green; do\n  "$(dirname "$0")/build-$kind-prompt.sh" "$@"\ndone')
    script(scripts / "build-red-prompt.sh", "echo red")
    script(scripts / "build-green-prompt.sh", "echo green")
    script(scripts / "orphan.sh", "echo alone")
    braced = tmp_path / "braced"
    scripts = fixture_root(braced)
    script(scripts / "helper.sh", 'for kind in red green; do\n  "$(dirname "$0")/build-${kind}-prompt.sh" "$@"\ndone')
    script(scripts / "build-red-prompt.sh", "echo red")
    script(scripts / "orphan.sh", "echo alone")
    procedure = tmp_path / "procedure"
    scripts = fixture_root(procedure)
    (procedure / "skills" / "tdd" / "SKILL.md").write_text(
        "# skill\n\nRun `$S/entry.sh <n>`, then read `prompts/develop-$phase.md`.\n")
    (procedure / "skills" / "tdd" / "develop-red.md").write_text("Run `$S/target.sh`.\n")
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "target.sh", "echo target")
    script(scripts / "orphan.sh", "echo alone")

    answers = []
    for root in (plain, braced, procedure):
        code = unreachable.main([str(root)])
        listing = capsys.readouterr()
        answers.append((code, listing.out, listing.err))

    assert answers == [(0, "orphan.sh\n", "")] * 3


def test_main_lists_test_only_scripts_and_promised_unread_names_and_reads_no_promise_from_stdin(tmp_path, capsys, monkeypatch):
    unreachable = importlib.import_module("veri.unreachable")
    tested = tmp_path / "test-only"
    scripts = fixture_root(tested)
    (scripts / "tests").mkdir()
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "tested.sh", "echo tested")
    script(scripts / "tests" / "tested.test.sh", '"$(dirname "$0")/../tested.sh"')
    script(scripts / "orphan.sh", "echo alone")
    promised = tmp_path / "promised"
    scripts = fixture_root(promised)
    script(scripts / "helper.sh", 'echo "${VERI_READ:-1}"')
    with (promised / "skills" / "tdd" / "SKILL.md").open("a") as f:
        f.write("\nSet `VERI_READ` to tune it, or `VERI_UNREAD` to skip it.\n")
    (scripts / "lib").mkdir()
    script(scripts / "lib" / "knobs.sh", ': "${VERI_LIBREAD:-1}"')
    (promised / "CLAUDE.md").write_text(
        "# notes\n\nRun `helper.sh` or `ghost.sh`; `VERI_READ`, `VERI_LIBREAD` and `VERI_GHOST` are knobs.\n"
        'Its suite is `helper.test.sh`; a leaf runs `"$S/build-$kind-prompt.sh"`.\n')
    unpromised = tmp_path / "unpromised"
    fixture_root(unpromised)
    (unpromised / "skills" / "tdd" / "SKILL.md").unlink()
    no_lib = tmp_path / "no-lib"
    scripts = fixture_root(no_lib)
    script(scripts / "helper.sh", "echo helped")
    (no_lib / "CLAUDE.md").write_text("# notes\n\n`VERI_GHOST` is a knob.\n")
    monkeypatch.setattr(sys, "stdin", io.StringIO("Set `VERI_FROM_STDIN` or run `ghost.sh`.\n"))

    def tree(root):
        return sorted((p, p.read_bytes()) for p in root.rglob("*") if p.is_file())

    before = tree(tmp_path)
    answers = []
    for root in (tested, promised, unpromised, no_lib):
        code = unreachable.main([str(root)])
        listing = capsys.readouterr()
        answers.append((code, listing.out, listing.err))

    assert (answers, tree(tmp_path) == before) == ([
        (0, "orphan.sh\ntest-only: tested.sh\n", ""),
        (0, "promised-unread: VERI_GHOST\npromised-unread: VERI_UNREAD\npromised-unread: ghost.sh\n", ""),
        (0, "entry.sh\n", ""),
        (0, "promised-unread: VERI_GHOST\n", ""),
    ], True)


@functools.cache
def _main_over_this_repository():
    """`unreachable.main` over this repository as (code, stdout, stderr), run once per session: the four cases that
    read it ask the same question of the same tree, and each run costs a sweep of every script and document."""
    unreachable = importlib.import_module("veri.unreachable")
    out, err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="replace"), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = unreachable.main([str(SCRIPTS.parents[2])])
    out.flush()
    return code, out.buffer.getvalue().decode("utf-8", "replace"), err.getvalue()


@pytest.mark.tree_audit("every script under skills/tdd/scripts reached from this repository's entry points")
def test_main_lists_no_unreachable_script_in_this_repository():
    code, out, err = _main_over_this_repository()
    unreachable_names = [line for line in out.splitlines()
                         if line and not line.startswith(("test-only: ", "promised-unread: "))]

    assert (code, unreachable_names, err) == (0, [], "")


def test_main_reads_nothing_under_veri_counts_tests_py_and_orders_its_listing_and_answers_a_missing_root_with_nothing(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    root = tmp_path / "ported"
    scripts = fixture_root(root)
    (scripts / "veri").mkdir()
    (scripts / "tests" / "py").mkdir(parents=True)
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "py-only.sh", "echo py")
    script(scripts / "a.sh", "echo alone")
    script(scripts / "B.sh", "echo alone")
    (scripts / "veri" / "caller.py").write_text(
        'import os, subprocess\nsubprocess.run(["py-only.sh"])\nos.environ.get("VERI_PY_ONLY")\n')
    (scripts / "tests" / "py" / "test_caller.py").write_text('SCRIPT = "py-only.sh"\n')
    with (root / "skills" / "tdd" / "SKILL.md").open("a") as f:
        f.write("\nSet `VERI_B`, `VERI_PY_ONLY` or `VERI_A`; run `a-ghost.sh` or `Z-ghost.sh`.\n")
    (root / "CLAUDE.md").write_text("# notes\n\n`VERI_A` again, and `a-ghost.sh` again.\n")

    listed = unreachable.main([str(root)])
    listing = capsys.readouterr()
    missing = unreachable.main([str(tmp_path / "missing")])
    nothing = capsys.readouterr()

    assert (listed, listing.out, listing.err, missing, nothing.out, nothing.err) == (
        0,
        "B.sh\na.sh\ntest-only: py-only.sh\n"
        "promised-unread: VERI_A\npromised-unread: VERI_B\npromised-unread: VERI_PY_ONLY\n"
        "promised-unread: Z-ghost.sh\npromised-unread: a-ghost.sh\n",
        "",
        0, "", "")


def test_main_lists_a_knob_or_script_named_only_in_scripts_md_as_promised_unread(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    root = tmp_path / "catalogue"
    scripts = fixture_root(root)
    script(scripts / "helper.sh", 'echo "${VERI_CATALOGUE_READ:-1}"')
    (root / "skills" / "tdd" / "SCRIPTS.md").write_text(
        "# scripts\n\nSet `VERI_CATALOGUE_READ` or `VERI_CATALOGUE_GHOST`; run `catalogue-ghost.sh`.\n")

    code = unreachable.main([str(root)])
    listing = capsys.readouterr()

    assert (code, listing.out, listing.err) == (
        0, "promised-unread: VERI_CATALOGUE_GHOST\npromised-unread: catalogue-ghost.sh\n", "")


@pytest.mark.tree_audit("every script under skills/tdd/scripts reached from this repository's entry points")
def test_main_over_this_repository_reaches_the_scripts_only_scripts_md_calls_so_none_is_test_only_1715():
    code, out, _ = _main_over_this_repository()
    lines = out.splitlines()

    assert code == 0
    assert [line for line in lines if line in ("test-only: over-budget.sh", "test-only: time-budget.sh")] == []


@pytest.mark.tree_audit("every script under skills/tdd/scripts reached from this repository's entry points")
def test_main_over_this_repository_reaches_stop_run_through_stopping_md_so_it_is_not_test_only_1716():
    code, out, _ = _main_over_this_repository()
    lines = out.splitlines()

    assert code == 0
    assert "test-only: stop-run.sh" not in lines


@pytest.mark.tree_audit("every script under skills/tdd/scripts reached from this repository's entry points")
def test_main_over_this_repository_reaches_skill_drift_through_bail_md_so_it_is_not_test_only_1853():
    code, out, _ = _main_over_this_repository()
    lines = out.splitlines()

    assert code == 0
    assert "test-only: skill-drift.sh" not in lines


def test_main_does_not_list_a_script_named_only_in_resume_md_because_it_follows_a_mention_made_there(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    scripts = fixture_root(tmp_path)
    script(scripts / "helper.sh", "echo helped")
    script(scripts / "by-resume.sh", "echo resumed")
    script(scripts / "orphan.sh", "echo alone")
    with (tmp_path / "skills" / "tdd" / "SKILL.md").open("a") as f:
        f.write("\nA resumed run reads `RESUME.md`.\n")
    (tmp_path / "skills" / "tdd" / "RESUME.md").write_text("# resume\n\nRun `$S/by-resume.sh`.\n")

    code = unreachable.main([str(tmp_path)])
    listing = capsys.readouterr()

    assert (code, listing.out, listing.err) == (0, "orphan.sh\n", "")


def test_main_over_this_repositorys_skill_md_reaches_skill_edit_md_and_follows_its_mention_of_skill_edit_step_1871(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    scripts = fixture_root(tmp_path)
    for doc in ("SKILL.md", "PLAN.md", "SKILL-EDIT.md"):
        (tmp_path / "skills" / "tdd" / doc).write_bytes((SCRIPTS.parent / doc).read_bytes())
    script(scripts / "skill-edit-step.sh", "echo edited")
    script(scripts / "orphan.sh", "echo alone")

    code = unreachable.main([str(tmp_path)])
    lines = capsys.readouterr().out.splitlines()

    assert code == 0
    assert "orphan.sh" in lines
    assert [line for line in lines if line.endswith("skill-edit-step.sh")] == []


TUNABLES_VERBS = ("get", "get_bytes", "resolve", "read", "read_bytes", "pop", "default")


def test_4047_main_counts_a_read_through_the_tunables_module_as_a_read_and_still_lists_a_name_nothing_reads(tmp_path, capsys):
    unreachable = importlib.import_module("veri.unreachable")
    root = tmp_path / "tuned"
    scripts = fixture_root(root)
    script(scripts / "helper.sh", "echo helped")
    (scripts / "veri").mkdir()
    (scripts / "veri" / "knobs.py").write_text(
        "import tunables\n" + "".join('tunables.%s("VERI_BY_%s")\n' % (verb, verb.upper()) for verb in TUNABLES_VERBS))
    with (root / "skills" / "tdd" / "SKILL.md").open("a") as f:
        f.write("\nSet " + ", ".join("`VERI_BY_%s`" % verb.upper() for verb in TUNABLES_VERBS) + " or `VERI_NOBODY`.\n")

    code = unreachable.main([str(root)])
    listing = capsys.readouterr()

    assert (code, listing.out, listing.err) == (0, "promised-unread: VERI_NOBODY\n", "")


@pytest.mark.tree_audit("every script under skills/tdd/scripts reached from this repository's entry points")
def test_4047_main_over_this_repository_lists_no_promised_unread_veri_no_verdict_retries():
    code, out, _ = _main_over_this_repository()

    assert (code, "promised-unread: VERI_NO_VERDICT_RETRIES" in out.splitlines()) == (0, False)
