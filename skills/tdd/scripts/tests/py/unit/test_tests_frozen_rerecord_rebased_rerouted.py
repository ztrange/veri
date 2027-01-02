"""In-process rerecord-rebased cases on an earlier case a later step's approved reroute rewrote (PRD 017.10)."""
import importlib
import json

import pytest
from tests_frozen_rerecord_rebased_support import CURRENT, EARLIER, LEDGER, OTHER_5365, SUITE, _commit, _origin, _rebase


@pytest.fixture
def tests_frozen():
    return importlib.import_module("veri.tests_frozen")


CASE_6356 = "def test_config_6356():\n    assert f() == %d\n"


OWN_6356 = "\n\ndef test_own_6356():\n    assert g() == 1\n"


def test_rerecord_rebased_re_records_an_earlier_case_a_later_supersede_diff_rewrote_and_verify_diff_passed_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: CASE_6356 % 2})
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    last = "step three adds another"
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT, last))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: CASE_6356 % 2}), ("step two", {SUITE: rewritten})])
    ledger = repo / LEDGER
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    head = "62ffcffd939a39908daa14cc613af9f14b2f4db239479d81c9d90fee9fce23a7"

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", last], cwd=repo)[0]

    assert (code, out, after, "body: %s\ttest_config_6356\t%s\n" % (SUITE, head) in record.read_text()) == (
        0, "", 0, True)


def test_rerecord_rebased_still_refuses_a_rerouted_case_whose_only_verify_diff_verdict_is_a_reject_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: CASE_6356 % 2})
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "REJECT"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: CASE_6356 % 2}), ("step two", {SUITE: rewritten})])
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes() == old) == (1, "test_config_6356 (%s)\n" % EARLIER, True)


def test_rerecord_rebased_still_refuses_a_rerouted_case_whose_only_verify_diff_pass_came_before_the_reroute_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: CASE_6356 % 2})
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SUITE: rewritten})
    events = [{"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"},
              {"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: CASE_6356 % 2}), ("step two", {SUITE: rewritten})])
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes() == old) == (1, "test_config_6356 (%s)\n" % EARLIER, True)


def test_rerecord_rebased_still_refuses_a_case_rerouted_by_another_kind_despite_a_later_verify_diff_pass_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: CASE_6356 % 2})
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: CASE_6356 % 2}), ("step two", {SUITE: rewritten})])
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes() == old) == (1, "test_config_6356 (%s)\n" % EARLIER, True)


def test_rerecord_rebased_still_refuses_a_case_whose_supersede_diff_reroute_named_only_another_case_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: CASE_6356 % 2})
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356_other"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: CASE_6356 % 2}), ("step two", {SUITE: rewritten})])
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes() == old) == (1, "test_config_6356 (%s)\n" % EARLIER, True)


def test_rerecord_rebased_still_refuses_a_rerouted_case_edited_again_after_the_approved_steps_tick_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    open_ledger = "- [x] %s\n- [ ] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT)
    ticked_ledger = "- [x] %s\n- [x] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT)
    step_one = ("step one", {SUITE: CASE_6356 % 2, LEDGER: open_ledger})
    _commit(repo, fed, *step_one)
    approved, edited = CASE_6356 % 3 + OWN_6356, CASE_6356 % 4 + OWN_6356
    (repo / SUITE).write_text(approved)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    later = [("step two", {SUITE: approved, LEDGER: ticked_ledger}), ("edit again", {SUITE: edited})]
    for subject, files in later:
        _commit(repo, fed, subject, files)
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})], [step_one] + later)
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes() == old) == (1, "test_config_6356 (%s)\n" % EARLIER, True)


def test_rerecord_rebased_accepts_a_rerouted_case_that_verify_diff_rejected_and_then_passed_after_one_revise_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SUITE: CASE_6356 % 2})
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "REJECT"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n- [ ] step three adds another\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SUITE: CASE_6356 % 2}), ("step two", {SUITE: rewritten})])

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code in (0, 3), "test_config_6356" in out) == (True, False)


def test_rerecord_rebased_re_records_the_helpers_line_of_an_approved_case_at_the_approved_steps_tick_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: OTHER_5365})
    helped = "def check_6356(x):\n    assert x == %d\n\n\ndef test_config_6356():\n    check_6356(%d)\n    assert f() == %d\n"
    recorded, approved = helped % (1, 1, 2), helped % (3, 3, 3) + OWN_6356
    identity = importlib.import_module("veri.case_identity")
    helpers = "helpers: %s\ttest_config_6356\t%%s\n" % SUITE
    old_digest, new_digest = (identity.helper_digest(text, identity.bodies_of(text, "test_config_6356")[0])
                              for text in (recorded, approved))
    (repo / SUITE).write_text(recorded)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    lines = [line for line in record.read_text().splitlines(keepends=True) if not line.startswith("helpers: ")]
    at = next(i for i, line in enumerate(lines) if line.startswith("case: test_config_6356")) + 1
    record.write_text("".join(lines[:at + 1] + [helpers % old_digest] + lines[at + 1:]))
    last = "step three adds another"
    step_one = ("step one", {SUITE: recorded, LEDGER: "- [x] %s\n- [ ] %s\n- [ ] %s\n" % (EARLIER, CURRENT, last)})
    _commit(repo, fed, *step_one)
    (repo / SUITE).write_text(approved)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    step_two = ("step two", {SUITE: approved, LEDGER: "- [x] %s\n- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT, last)})
    _commit(repo, fed, *step_two)
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})], [step_one, step_two])
    ledger = repo / LEDGER

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(ledger), before], cwd=repo)
    after = run_cli(tests_frozen, ["check-earlier", str(ledger), "--step", last], cwd=repo)[0]

    assert (code, out, helpers % new_digest in record.read_text(), after) == (0, "", True, 0)


def test_rerecord_rebased_still_refuses_a_rerouted_case_whose_approving_step_no_commit_ticked_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SUITE: CASE_6356 % 1})
    (repo / SUITE).write_text(CASE_6356 % 2)
    run_cli(tests_frozen, ["record", "--step", EARLIER, SUITE], cwd=repo)
    open_ledger = "- [x] %s\n- [ ] %s\n" % (EARLIER, CURRENT)
    step_one = ("step one", {SUITE: CASE_6356 % 2, LEDGER: open_ledger})
    _commit(repo, fed, *step_one)
    rewritten = CASE_6356 % 3 + OWN_6356
    (repo / SUITE).write_text(rewritten)
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "test_own_6356", SUITE], cwd=repo)
    step_two = ("step two", {SUITE: rewritten})
    _commit(repo, fed, *step_two)
    events = [{"step": CURRENT, "event": "reroute", "kind": "supersede-diff", "case": "test_config_6356"},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})], [step_one, step_two])
    record = repo / importlib.import_module("veri.frozen_record").record_path(EARLIER)
    old = record.read_bytes()

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out, record.read_bytes() == old) == (1, "test_config_6356 (%s)\n" % EARLIER, True)


SPACED_SUITE = "suite.test.ts"


SPACED_CASE = 'it("%s two numbers", () => {\n  expect(f()).toBe(%d);\n});\n'


SPACED_OWN = '\nit("multiplies two numbers", () => {\n  expect(g()).toBe(1);\n});\n'


def test_rerecord_rebased_accepts_approved_rewrites_of_cases_whose_titles_contain_spaces_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    def both(value):
        return SPACED_CASE % ("adds", value) + SPACED_CASE % ("subtracts", value)

    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SPACED_SUITE: both(1)})
    (repo / SPACED_SUITE).write_text(both(2))
    run_cli(tests_frozen, ["record", "--step", EARLIER, SPACED_SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SPACED_SUITE: both(2)})
    rewritten = both(3) + SPACED_OWN
    (repo / SPACED_SUITE).write_text(rewritten)
    current = repo / importlib.import_module("veri.frozen_record").record_path(CURRENT)
    current.write_text("case: multiplies two numbers\n")
    (repo / ".tdd/develop-green.out").write_text(
        "SUPERSEDED: adds two numbers\nSUPERSEDED: subtracts two numbers\n")
    routed = run_cli(importlib.import_module("veri.wrong_test_route"),
                     ["--spec", ".tdd/spec.md", ".tdd/develop-green.out", SPACED_SUITE + "::multiplies two numbers"],
                     env={"VERI_STEP": CURRENT}, cwd=repo)[1]
    kind, _, named = routed.strip().partition(" ")
    assert kind == "supersede-diff", routed
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "multiplies two numbers", SPACED_SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SPACED_SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": kind, "case": named},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SPACED_SUITE: both(2)}), ("step two", {SPACED_SUITE: rewritten})])

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out) == (0, "")


def test_rerecord_rebased_accepts_approved_rewrites_of_cases_whose_titles_contain_apostrophes_6356(
        tmp_path, run_cli, tests_frozen, fed_commits):
    def both(value):
        return SPACED_CASE % ("doesn't add", value) + SPACED_CASE % ("subtracts", value)

    repo = tmp_path / "repo"
    fed, base = _origin(repo, fed_commits, {SPACED_SUITE: both(1)})
    (repo / SPACED_SUITE).write_text(both(2))
    run_cli(tests_frozen, ["record", "--step", EARLIER, SPACED_SUITE], cwd=repo)
    _commit(repo, fed, "step one", {SPACED_SUITE: both(2)})
    rewritten = both(3) + SPACED_OWN
    (repo / SPACED_SUITE).write_text(rewritten)
    current = repo / importlib.import_module("veri.frozen_record").record_path(CURRENT)
    current.write_text("case: multiplies two numbers\n")
    (repo / ".tdd/develop-green.out").write_text(
        "SUPERSEDED: doesn't add two numbers\nSUPERSEDED: subtracts two numbers\n")
    routed = run_cli(importlib.import_module("veri.wrong_test_route"),
                     ["--spec", ".tdd/spec.md", ".tdd/develop-green.out", SPACED_SUITE + "::multiplies two numbers"],
                     env={"VERI_STEP": CURRENT}, cwd=repo)[1]
    kind, _, named = routed.strip().partition(" ")
    assert kind == "supersede-diff", routed
    run_cli(tests_frozen, ["record", "--step", CURRENT, "--red-case", "multiplies two numbers", SPACED_SUITE], cwd=repo)
    _commit(repo, fed, "step two", {SPACED_SUITE: rewritten})
    events = [{"step": CURRENT, "event": "reroute", "kind": kind, "case": named},
              {"step": CURRENT, "event": "verdict", "phase": "diff", "verdict": "PASS"}]
    (repo / ".tdd/events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))
    (repo / LEDGER).write_text("- [x] %s\n- [x] %s\n" % (EARLIER, CURRENT))
    before = _rebase(repo, fed, base, [("upstream", {"README.md": "upstream\n"})],
                     [("step one", {SPACED_SUITE: both(2)}), ("step two", {SPACED_SUITE: rewritten})])

    code, out, _ = run_cli(tests_frozen, ["rerecord-rebased", str(repo / LEDGER), before], cwd=repo)

    assert (code, out) == (0, "")
