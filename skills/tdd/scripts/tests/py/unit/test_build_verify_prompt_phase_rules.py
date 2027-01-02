"""In-process cases for veri/build_verify_prompt.py: the rules the red, green, refactor and pin prompts carry."""
import importlib
import importlib.util
import re

import pytest
from build_verify_prompt_support import (
    USAGE,
    tracked_tree,  # noqa: F401
)

from conftest import SCRIPTS


@pytest.fixture
def build_verify_prompt():
    return importlib.import_module("veri.build_verify_prompt")


def test_main_renders_red_green_refactor_and_pin_prompts_carrying_the_test_path_the_blindness_contract_the_verdict_format_their_audits_and_the_foreground_and_git_stash_rules_reading_no_ambient_variable_and_refuses_an_extra_or_fifth_positional(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'slugify("Hello & World/Foo") must return "hello-world-foo" \xe2\x80\x94 see {ref}\\n done.\n')
    s, testpath = str(spec), "tests/test_slugify.py"
    (tmp_path / "tests").mkdir()
    (tmp_path / testpath).write_text("def test_slugify_lowercases():\n    pass\n")
    prediction = 'the second assert fires: want "hello-world-foo", got "Hello & World/Foo"'
    calls = {
        "red": ["red", s, testpath, "test_slugify_lowercases"],
        "green": ["--fast-cmd", "make unit", "green", s, testpath, "test_slugify_lowercases"],
        "refactor": ["--step-green", "0123abc", "--fast-cmd", "make unit", "refactor", s, testpath, "0123abc"],
        "pin": ["--branch-base", "3f9a1c0", "pin", s, testpath, testpath + "::test_slugify_lowercases"],
    }

    def run(argv):
        code = build_verify_prompt.main(argv)
        return (code, *capsysbinary.readouterr())

    monkeypatch.delenv("VERI_TEST_CMD", raising=False)
    monkeypatch.delenv("VERI_PREDICTED_FAILURE", raising=False)
    plain = {phase: run(argv) for phase, argv in calls.items()}
    monkeypatch.setenv("VERI_TEST_CMD", "pytest -k leaked_channel")
    monkeypatch.setenv("VERI_PREDICTED_FAILURE", prediction)
    ambient = {phase: run(argv) for phase, argv in calls.items()}
    fifth = {phase: run(argv + [prediction]) for phase, argv in calls.items() if phase != "pin"}
    bogus = run(["bogus", s, testpath])
    no_base = run(["pin", s, testpath, testpath + "::test_slugify_lowercases"])
    prompts = {phase: out.decode("utf-8", "surrogateescape") for phase, (_, out, _) in plain.items()}
    folded = {phase: " ".join(text.split("\n")) for phase, text in prompts.items()}

    def has(phase, pattern, flags=re.I):
        return re.search(pattern, folded[phase], flags) is not None

    every = ("red", "green", "refactor", "pin")
    assert {
        "exits": {phase: (code, err) for phase, (code, _, err) in plain.items()},
        "ambient reaches nothing": ambient == plain,
        "test path": all(testpath in prompts[p] for p in every),
        "verdict format": has("red", r"VERDICT:", 0) and has("red", "pass") and has("red", "reject"),
        "pin checks": "slugify(\"Hello & World/Foo\")" in prompts["pin"],
        "no prediction": all(prediction not in prompts[p] and not has(p, "PREDICTED_FAILURE|PREDICTION")
                             for p in every),
        "fifth positional": {phase: (code, out) for phase, (code, out, _) in fifth.items()},
        "unknown phase": bogus[0] != 0,
        "pin without a branch base": (no_base[0], no_base[1], b"--branch-base" in no_base[2]),
    } == {
        "exits": {p: (0, b"") for p in every},
        "ambient reaches nothing": True,
        "test path": True,
        "verdict format": True,
        "pin checks": True,
        "no prediction": True,
        "fifth positional": {p: (2, b"") for p in every if p != "pin"},
        "unknown phase": True,
        "pin without a branch base": (2, b"", True),
    }


def test_main_carries_and_checks_refactors_base_sha_scopes_every_prompt_to_its_step_ignoring_veri_step_and_renders_the_configuration_mechanism_fast_cmd_name_error_unrequired_code_restore_and_checkout_rules(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'slugify("Hello & World/Foo") must return "hello-world-foo" \xe2\x80\x94 see {ref}\\n done.\n')
    s, testpath, base_sha = str(spec), "tests/test_slugify.py", "3f9a1c07e2b4"
    (tmp_path / "tests").mkdir()
    (tmp_path / testpath).write_text("def test_slugify_lowercases():\n    pass\n")
    step = "frobnicate --dry-run prints the plan and writes nothing ⟦criterion 3⟧"
    ambient_step = "frobnicate --dry-run prints the plan and writes nothing ⟦criterion 9⟧"
    fast_cmd = 'make unit ZORBLAT=fast -- --only "frob & nitz/quux"'
    every = ("red", "green", "refactor", "pin")

    def run(argv):
        code = build_verify_prompt.main(argv)
        return (code, *capsysbinary.readouterr())

    def call(phase, step_args=()):
        fast = ["--fast-cmd", "make unit"] if phase in ("green", "refactor") else []
        fast += ["--step-green", "0123abc"] if phase == "refactor" else []
        slot4 = {"refactor": "0123abc", "pin": testpath + "::test_slugify_lowercases"}.get(phase, "test_slugify_lowercases")
        base = ["--branch-base", "3f9a1c0"] if phase == "pin" else []
        return [*step_args, *fast, *base, phase, s, testpath, slot4]

    def has(out, pattern, flags=re.I):
        return re.search(pattern.encode(), out.replace(b"\n", b" "), flags) is not None

    monkeypatch.delenv("VERI_STEP", raising=False)
    prompts = {phase: run(call(phase))[1] for phase in every}
    with_base = run(["--step-green", base_sha, "--fast-cmd", "make unit", "refactor", s, testpath, base_sha])
    refusals = {label: run(["--fast-cmd", "make unit", "refactor", s, testpath, *sha])[::2]
                for label, sha in (("missing", []), ("short", ["abc123"]), ("uppercase", ["3F9A1C07E2B4"]),
                                   ("with-text", ["3f9a1c07e2b4 because it tidies"]),
                                   ("too-long", ["3f9a1c07e2b43f9a1c07e2b43f9a1c07e2b43f9a1"]))}
    stepped = {phase: run(call(phase, ["--step", step])) for phase in every}
    monkeypatch.setenv("VERI_STEP", ambient_step)
    ambient = {phase: run(call(phase))[1] for phase in every}
    fast_green = run(["--fast-cmd", fast_cmd, "green", s, testpath, "test_slugify_lowercases"])
    no_fast = run(["green", s, testpath, "test_slugify_lowercases"])

    refactor = with_base[1]
    assert {
        "base sha carried": (with_base[0], base_sha.encode() in refactor),
        "base sha refusals": {label: (code, bool(err)) for label, (code, err) in refusals.items()},
        "diff range": f"git diff {base_sha}..HEAD".encode() in refactor,
        "step scoping": {phase: (code, step.encode() in out, has(
            out, r"verdict[^.]{0,160}(criterion|step)[^.]{0,40}only|verdict[^.]{0,160}only[^.]{0,40}(criterion|step)"))
            for phase, (code, out, _) in stepped.items()},
        "VERI_STEP reaches nothing": {phase: ambient[phase] == prompts[phase]
                                      and ambient_step.encode() not in ambient[phase] for phase in every},
        "fast-cmd": (fast_green[0], fast_cmd.encode() in fast_green[1], no_fast[0], bool(no_fast[2])),
    } == {
        "base sha carried": (0, True),
        "base sha refusals": {label: (2, True) for label in refusals},
        "diff range": True,
        "step scoping": {phase: (0, True, True) for phase in every},
        "VERI_STEP reaches nothing": {phase: True for phase in every},
        "fast-cmd": (0, True, 2, True),
    }


def test_main_scopes_refactor_to_the_cycles_files_with_flags_lines_checks_plan_refusals_and_criteria_rebase_transform_and_diff_rendering_test_adding_and_fast_cmd_rules(
        tmp_path, monkeypatch, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'slugify("Hello & World/Foo") must return "hello-world-foo" \xe2\x80\x94 see {ref}\\n done.\n')
    predicate = tmp_path / "predicate.md"
    predicate.write_bytes(b'grep -q "extract_helper" lib/foo.sh\n')
    s, testpath, base_sha = str(spec), "tests/test_slugify.py", "3f9a1c07e2b4"
    diff_step = "the dead counted line in the status suite is gone ⟦diff-checked⟧ ⟦criterion 5⟧"
    diff_fast = 'make unit ZORBLAT=diff -- --only "frob & nitz/quux"'

    def run(argv):
        code = build_verify_prompt.main(argv)
        return (code, *capsysbinary.readouterr())

    def diff(base, step_base, fast="make unit"):
        return run(["--step", diff_step, "--fast-cmd", fast, "--branch-base", base, "diff", s, step_base])

    monkeypatch.delenv("VERI_STEP", raising=False)
    monkeypatch.delenv("VERI_RATIONALE", raising=False)
    with_base = run(["--step-green", base_sha, "--fast-cmd", "make unit", "refactor", s, testpath, base_sha])[1]
    no_ledger = run(["plan", s])[:2]
    missing_ledger = run(["plan", s, str(tmp_path / "absent-ledger.md")])[:2]
    rb_onto, rb_pre = "8d05a4410c2e", "278252a1b9f3"
    rebase = run(["rebase", s, rb_onto, rb_pre])
    rebase_refusals = {label: run(["rebase", s, *shas])[:2] for label, shas in (
        ("short onto", ["abc123", rb_pre]), ("uppercase onto", ["8D05A4410C2E", rb_pre]),
        ("onto with text", [f"{rb_onto} because it merged", rb_pre]),
        ("short pre-rebase", [rb_onto, "abc123"]), ("uppercase pre-rebase", [rb_onto, "278252A1B9F3"]),
        ("pre-rebase with text", [rb_onto, f"{rb_pre} because it was green"]))}
    transform = run(["--fast-cmd", diff_fast, "transform", s, str(predicate), "0123abcdef"])
    _, transform_fast, transform_after_fast = transform[1].partition(f"timed-test-run.sh fast '' {diff_fast}".encode())
    transform_bad_base = run(["--fast-cmd", "m", "transform", s, str(predicate), "tidied the helper"])[0]
    transforms = run(["transforms", s, str(predicate), "0123abcdef"])[0]
    dp = diff("0123abcdef", "0123abcdef")
    monkeypatch.setenv("VERI_STEP", "I tidied the helper because it was ugly")
    monkeypatch.setenv("VERI_RATIONALE", "the author meant well")
    dp_ambient = diff("0123abcdef", "0123abcdef")[1]
    monkeypatch.delenv("VERI_STEP")
    monkeypatch.delenv("VERI_RATIONALE")
    dp_other = diff("fedcba9876", "fedcba9876")[1]
    ds = diff("0123abcdef", "4567abcdef")
    df = diff("0123abcdef", "4567abcdef", diff_fast)
    fast_line = f"timed-test-run.sh fast '' {diff_fast}".encode()
    _, found, after_fast = df[1].partition(fast_line)
    assert {
        "refactor file scope": f"git diff --name-only {base_sha}^ {base_sha}".encode() in with_base,
        "plan ledger refusals": (no_ledger, missing_ledger),
        "rebase": (rebase[0], b'slugify("Hello & World/Foo")' in rebase[1], rb_onto.encode() in rebase[1],
                   rb_pre.encode() in rebase[1], b"{{" in rebase[1]),
        "rebase sha refusals": rebase_refusals,
        "transform": (transform[0], b'slugify("Hello & World/Foo")' in transform[1],
                      b"git diff 0123abcdef..HEAD" in transform[1],
                      bool(transform_fast), b"changed '<the test files you ran>'" in transform_after_fast,
                      transform_bad_base, transforms),
        "diff rendering": (dp[0], diff_step.encode() in dp[1], b"git diff 0123abcdef..HEAD" in dp[1]),
        "diff blind": (b"{{" in dp[1],
                       b"the target test" in dp[1], dp_ambient == dp[1],
                       dp_other.replace(b"fedcba9876", b"0123abcdef") == dp[1]),
        "diff step base": (ds[0], b"git diff 0123abcdef..HEAD" in ds[1]),
        "diff fast-cmd": (df[0], bool(found), b"changed '<the test files you ran>'" in after_fast),
    } == {
        "refactor file scope": True,
        "plan ledger refusals": ((2, b""), (2, b"")),
        "rebase": (0, True, True, True, False),
        "rebase sha refusals": {label: (2, b"") for label in rebase_refusals},
        "transform": (0, True, True, True, True, 2, 2),
        "diff rendering": (0, True, True),
        "diff blind": (False, False, True, True),
        "diff step base": (0, True),
        "diff fast-cmd": (0, True, True),
    }


@pytest.mark.tree_audit("the templates under prompts/")
def test_main_states_the_signal_only_processes_you_started_rule_in_every_phase_from_one_partial_the_develop_prompts_include_too_1223(
        tmp_path, capsysbinary, monkeypatch, build_verify_prompt):
    monkeypatch.delenv("VERI_REFACTOR_BUDGET", raising=False)
    build_develop_prompt = importlib.import_module("veri.build_develop_prompt")
    spec, ledger = tmp_path / "spec.md", tmp_path / "ledger.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    ledger.write_bytes("# Plan for #1223\n\n- [ ] zorblat frobs a nitz ⟦criterion 1⟧\n".encode())
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "zorblat.test.sh").write_text("zorblat frobs a nitz\n")
    s, sha, fast = str(spec), "0123abc", ["--fast-cmd", "make unit"]
    argvs = {
        "red": ["red", s, "tests/zorblat.test.sh", "zorblat frobs a nitz"],
        "green": [*fast, "green", s, "tests/zorblat.test.sh", "zorblat frobs a nitz"],
        "refactor": [*fast, "--step-green", sha, "refactor", s, "tests/zorblat.test.sh", sha],
        "pin": ["--branch-base", "3f9a1c0", "pin", s, "tests/zorblat.test.sh", "tests/zorblat.test.sh::zorblat_frobs_a_nitz"],
        "plan": ["plan", s, str(ledger)],
        "rebase": ["rebase", s, sha, "4567def"],
        "transform": ["--fast-cmd", "m", "transform", s, str(tmp_path / "predicate.md"), sha],
        "diff": ["--step", "zorblat frobs a nitz", *fast, "--branch-base", sha, "diff", s, "4567def"],
    }

    def flat(data):
        return re.sub(rb"\s+", b" ", data).strip()

    def rendered(main, argv):
        code = main(argv)
        out, _ = capsysbinary.readouterr()
        return code, flat(out)

    spelled = sorted(p.name for p in (SCRIPTS / "prompts").glob("_*.md") if b"`pkill`" in p.read_bytes())
    partial = (spelled[0] if len(spelled) == 1 and spelled[0].startswith("_")
               and spelled[0] not in ("_shared.md", "_develop-shared.md") else None)
    rule = flat((SCRIPTS / "prompts" / partial).read_bytes()) if partial else None
    prompts = {phase: rendered(build_verify_prompt.main, argv) for phase, argv in argvs.items()}
    prompts["develop red"] = rendered(build_develop_prompt.main, ["red", s, "zorblat frobs a nitz", "make test"])

    assert {
        "spelled in one partial of its own": partial is not None,
        "carried": {phase: (code, rule is not None and rule in out) for phase, (code, out) in prompts.items()},
    } == {
        "spelled in one partial of its own": True,
        "carried": dict.fromkeys(prompts, (0, True)),
    }


def test_a_develop_and_a_verify_prompt_carry_the_third_paragraph_of_leaf_safety_the_untrusted_text_rule_above_the_issue_text_3958(
        tmp_path, capsysbinary, build_verify_prompt):
    build_develop_prompt = importlib.import_module("veri.build_develop_prompt")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    s = str(spec)

    def flat(data):
        return re.sub(rb"\s+", b" ", data).strip()

    def rendered(main, argv):
        code = main(argv)
        out, _ = capsysbinary.readouterr()
        return code, flat(out)

    blocks = (SCRIPTS / "prompts" / "_leaf-safety.md").read_bytes().split(b"\n\n")
    paragraph = flat(blocks[2]) if len(blocks) > 3 and b"{{INCLUDE:" not in blocks[2] else None
    prompts = {
        "develop red": rendered(build_develop_prompt.main, ["red", s, "zorblat frobs a nitz", "make test"]),
        "verify red": rendered(build_verify_prompt.main, ["red", s, "tests/zorblat.test.sh", "zorblat frobs a nitz"]),
    }

    def above_the_issue_text(out):
        return paragraph is not None and -1 < out.find(paragraph) < out.find(b'zorblat("Frob & Nitz/Quux")')

    assert {
        "a prose third paragraph before the include line": paragraph is not None,
        "carried above the issue text": {kind: (code, above_the_issue_text(out)) for kind, (code, out) in prompts.items()},
    } == {
        "a prose third paragraph before the include line": True,
        "carried above the issue text": dict.fromkeys(prompts, (0, True)),
    }


def test_main_ends_every_phases_verify_prompt_with_the_output_contract_fragment_exactly_once_3621(
        tmp_path, capsysbinary, build_verify_prompt):
    spec, ledger = tmp_path / "spec.md", tmp_path / "ledger.md"
    spec.write_bytes(b'zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux".\n')
    ledger.write_bytes("# Plan for #3621\n\n- [ ] zorblat frobs a nitz ⟦criterion 1⟧\n".encode())
    s, sha, fast, test = str(spec), "0123abc", ["--fast-cmd", "make unit"], "tests/py/test_zorblat.py"
    (tmp_path / "tests" / "py").mkdir(parents=True)
    (tmp_path / test).write_text("def test_zorblat_frobs_a_nitz():\n    pass\n")
    argvs = {
        "red": ["red", s, test, "zorblat frobs a nitz"],
        "green": [*fast, "green", s, test, "zorblat frobs a nitz"],
        "refactor": [*fast, "--step-green", sha, "refactor", s, test, sha],
        "pin": ["--branch-base", "3f9a1c0", "pin", s, test, test + "::test_zorblat_frobs_a_nitz"],
        "plan": ["plan", s, str(ledger)],
        "rebase": ["rebase", s, sha, "4567def"],
        "transform": ["--fast-cmd", "m", "transform", s, str(tmp_path / "predicate.md"), sha],
        "diff": ["--step", "zorblat frobs a nitz", *fast, "--branch-base", sha, "diff", s, "4567def"],
        **{phase: [*fast, phase, s, test, sha]
           for phase in ("migrate", "contract-a", "contract-b", "dual-stub")},
    }
    fragment = (SCRIPTS / "prompts" / "_verify-output-contract.md").read_bytes().rstrip(b"\n")

    def verdict(argv):
        code = build_verify_prompt.main(argv)
        out, _ = capsysbinary.readouterr()
        return code, out.rstrip(b"\n").endswith(fragment), out.count(fragment)

    assert {phase: verdict(argv) for phase, argv in argvs.items()} == dict.fromkeys(argvs, (0, True, 1))


def test_4544_refactor_bounds_its_files_by_step_green_and_reviews_from_base_sha_and_refuses_a_missing_bad_or_misplaced_step_green(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"spec\n")
    s, base_sha, step_green = str(spec), "aaaaaaa1111111", "bbbbbbb2222222"

    def run(argv):
        code = build_verify_prompt.main(argv)
        return (code, *capsysbinary.readouterr())

    code, out, _ = run(["--step-green", step_green, "--fast-cmd", "m", "refactor", s, "t", base_sha])
    missing = run(["--fast-cmd", "m", "refactor", s, "t", base_sha])
    bad = run(["--step-green", "BBBB222", "--fast-cmd", "m", "refactor", s, "t", base_sha])
    misplaced = run(["--step-green", step_green, "--fast-cmd", "m", "green", s, "t", "test_x"])
    assert {
        "code": code,
        "bounds": f"git diff --name-only {step_green}^ {step_green}".encode() in out,
        "green commit": f"git diff {step_green}^ {step_green}".encode() in out,
        "reviewed range": f"git diff {base_sha}..HEAD".encode() in out,
        "no bounds from base": f"{base_sha}^".encode() in out,
        "missing": missing,
        "bad": bad,
        "misplaced": misplaced,
    } == {
        "code": 0, "bounds": True, "green commit": True, "reviewed range": True, "no bounds from base": False,
        "missing": (2, b"", b"build-verify-prompt: refactor needs --step-green <sha>, the step's green tick\n" + USAGE),
        "bad": (2, b"", b"build-verify-prompt: --step-green needs 7-40 lowercase hex characters, got 'BBBB222'\n" + USAGE),
        "misplaced": (2, b"", b"build-verify-prompt: --step-green is the refactor phase's alone, not green's\n" + USAGE),
    }


def test_the_refactor_prompt_carries_the_near_duplicates_command_on_the_step_green_sha_not_the_base_4583(
        tmp_path, capsysbinary, build_verify_prompt):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    green, base = "1a2b3c4d5e6f", "6f5e4d3c2b1a"
    assert build_verify_prompt.main(
        ["--step-green", green, "--fast-cmd", "make unit", "refactor", str(spec), "tests/test_x.py", base]) == 0
    prompt = capsysbinary.readouterr()[0].decode("utf-8", "surrogateescape")

    assert f"{SCRIPTS}/near-duplicates.sh {green}" in prompt
    assert f"near-duplicates.sh {base}" not in prompt
