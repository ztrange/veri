"""In-process cases for the `pin` phase's test ids: verify.py's `pin` phase, through build_verify_prompt.py, takes 1 to
5 test ids after the spec file (PRD 044.2, D8, SC650)."""
import importlib

import pytest
from test_verify import BRANCH, answering_leaf, write_inputs

STEP = "the zorblat is frobbed ⟦criterion 7⟧"


def test_pin_phase_builds_the_pin_prompt_for_5_tracked_ids_carrying_every_id_space_separated(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    ids = []
    for k in range(1, 6):
        (tmp_path / "tests" / f"test_{k}.py").write_text("def test_case(): pass\n")
        ids.append(f"tests/test_{k}.py::test_case")
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", *ids])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (0, 1), capfdbinary.readouterr().err
    assert " ".join(ids) in prompts[0]


def test_pin_phase_refuses_6_tracked_test_ids_with_2_launching_no_verifier(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    ids = []
    for k in range(1, 7):
        (tmp_path / "tests" / f"test_{k}.py").write_text("def test_case(): pass\n")
        ids.append(f"tests/test_{k}.py::test_case")
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", *ids])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (2, 0)
    assert "at most 5" in capfdbinary.readouterr().err.decode()


def test_pin_phase_refuses_an_untracked_test_id_with_2(tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "tests" / "test_1.py").write_text("def test_case(): pass\n")
    ids = ["tests/test_1.py::test_case", "tests/test_ghost.py::test_case"]
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", *ids])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (2, 0)
    assert "tests/test_ghost.py is not tracked" in capfdbinary.readouterr().err.decode()


def test_pin_phase_refuses_a_free_text_argument_with_2_launching_no_verifier(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "tests" / "test_1.py").write_text("def test_case(): pass\n")
    ids = ["tests/test_1.py::test_case", "the existing case already covers it"]
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", *ids])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (2, 0)
    assert "'the existing case already covers it' is not a test id" in capfdbinary.readouterr().err.decode()


def _git_ls_files(tracked, untracked):
    """`git ls-files -z` as git answers it: the <tracked> paths, plus the <untracked> ones only when asked `--others`."""
    def answer(line, **_):
        listed = list(tracked) + (list(untracked) if "--others" in line.split() else [])
        return 0, "".join(path + "\0" for path in listed), ""
    return answer


def _write_cases(directory, *files):
    """Each of <files> under <directory>, defining `test_case`: a pin id must name a case its file defines (#4891)."""
    for name in files:
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text("def test_case(): pass\n")


def test_4779_a_pin_test_id_in_a_new_file_red_never_staged_is_judged_not_refused(tmp_path, monkeypatch, fake_processes):
    """PRD 044.2: Red writes a PASSES test in a new file and never stages it, and verify-pin runs before the step's
    `test: pin` commit, so an id whose file is untracked but present in the worktree is a test id, not a refusal."""
    monkeypatch.chdir(tmp_path)
    _write_cases(tmp_path, "tests/test_1.py", "tests/test_new.py")
    fake_processes.answers({"git ls-files": _git_ls_files(["spec.md", "tests/test_1.py"], ["tests/test_new.py"])})
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")

    refusal = build_verify_prompt.pin_ids_refusal(("tests/test_1.py::test_case", "tests/test_new.py::test_case"))

    assert refusal == ""


def test_4779_a_pin_test_id_whose_file_is_neither_tracked_nor_in_the_worktree_is_still_refused(tmp_path, monkeypatch, fake_processes):
    monkeypatch.chdir(tmp_path)
    _write_cases(tmp_path, "tests/test_1.py", "tests/test_new.py")
    fake_processes.answers({"git ls-files": _git_ls_files(["spec.md", "tests/test_1.py"], ["tests/test_new.py"])})
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")

    refusal = build_verify_prompt.pin_ids_refusal(("tests/test_new.py::test_case", "tests/test_ghost.py::test_case"))

    assert "tests/test_ghost.py is not" in refusal


def test_4779_a_failing_git_ls_files_refuses_the_pin_ids_naming_the_listing(tmp_path, monkeypatch, fake_processes):
    """A pin whose tracked files cannot be listed cannot check its ids: refused, never judged over an empty listing."""
    monkeypatch.chdir(tmp_path)
    fake_processes.answers({"git ls-files": (128, "", "fatal: not a git repository\n")})
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")

    refusal = build_verify_prompt.pin_ids_refusal(("tests/test_1.py::test_case",))

    assert refusal.startswith("build-verify-prompt: pin cannot list the tracked files: ")


GS_FILE = "backend/src/routes/admin-gs-history.test.ts"
GS_DESCRIBE = "GET /admin/gs-history (PRD 024.3)"
GS_TITLE = ("?q= with a product-scoped user fills the page from that product's rows only, beyond its first 50, "
            "each Hospitalización row with its parentesco from its columns")


def _write_gs_file(directory):
    path = directory / GS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('describe("%s", () => {\n  it("%s", async () => {\n    expect(1).toBe(1);\n  });\n});\n'
                    % (GS_DESCRIBE, GS_TITLE.replace('"', '\\"')))


def test_4891_a_vitest_pin_id_naming_a_case_under_its_describe_is_judged_spaces_and_all(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    """gs-marketplace #2723 bailed no-verdict: a Vitest id is `<file>::<describe> > <title>`, spaces, parentheses, `?`
    and `=` included, and the case it names exists in the file, so it is a test id, not free text."""
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    _write_gs_file(tmp_path)
    test_id = "%s::%s > %s" % (GS_FILE, GS_DESCRIBE, GS_TITLE)
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", test_id])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (0, 1), capfdbinary.readouterr().err
    assert test_id in prompts[0]


def test_4891_python_pin_ids_a_function_a_class_method_and_a_parametrized_case_are_still_judged(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "tests" / "test_py.py").write_text(
        "import pytest\n\n\ndef test_x(): pass\n\n\nclass TestClass:\n    def test_y(self): pass\n\n\n"
        "@pytest.mark.parametrize('v', ['a-b'])\ndef test_z(v): pass\n")
    ids = ["tests/test_py.py::test_x", "tests/test_py.py::TestClass::test_y", "tests/test_py.py::test_z[a-b]"]
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", *ids])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (0, 1), capfdbinary.readouterr().err
    assert " ".join(ids) in prompts[0]


@pytest.mark.parametrize("case", [
    "the existing case already covers it",
    "%s > %s" % ("the existing case already covers it", GS_TITLE),
    "%s > %s" % (GS_DESCRIBE, "a title the file never defines"),
    GS_TITLE + " because it already covers the criterion",
])
def test_4891_a_vitest_pin_id_naming_no_case_of_its_file_is_refused_with_2_launching_no_verifier(
        case, tmp_path, monkeypatch, capfdbinary, fake_processes):
    """The id is checked against the file, every ` > ` part of it: a describe the file does not open is free text."""
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    _write_gs_file(tmp_path)
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", "%s::%s" % (GS_FILE, case)])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (2, 0)
    refusal = "pin test id '%s::%s': %s does not define %s" % (GS_FILE, case, GS_FILE, case)
    assert refusal in capfdbinary.readouterr().err.decode()


def test_4891_a_python_pin_id_naming_no_case_of_its_file_is_refused_with_2_launching_no_verifier(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "tests" / "test_1.py").write_text("def test_case(): pass\n")
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", "tests/test_1.py::test_ghost"])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (2, 0)
    assert "tests/test_1.py does not define test_ghost" in capfdbinary.readouterr().err.decode()


def test_4891_a_pin_id_spanning_two_lines_is_refused_with_2_though_its_first_line_names_a_real_case(
        tmp_path, monkeypatch, capfdbinary, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    _write_gs_file(tmp_path)
    test_id = "%s::%s > %s\nit already covers the criterion" % (GS_FILE, GS_DESCRIBE, GS_TITLE)
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\ncovered")
    verify = importlib.import_module("veri.verify")

    code = verify.main([*BRANCH, "--step", STEP, "pin", "spec.md", test_id])

    prompts = [prompt for leaf, prompt in launches if leaf == "verify-pin"]
    assert (code, len(prompts)) == (2, 0)
    assert "is not a test id" in capfdbinary.readouterr().err.decode()


def test_4891_a_pin_id_holding_whitespace_over_a_file_kind_case_reader_cannot_read_is_still_free_text(
        tmp_path, monkeypatch, fake_processes):
    """Only a file case_reader reads can show an id's spaces name a case; over any other the shape rule stands."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "zorblat.test.sh").write_text("@test 'frobs a nitz' { true; }\n")
    fake_processes.answers({"git ls-files": _git_ls_files(["tests/zorblat.test.sh"], [])})
    build_verify_prompt = importlib.import_module("veri.build_verify_prompt")

    refusals = [build_verify_prompt.pin_ids_refusal((test_id,))
                for test_id in ("tests/zorblat.test.sh::frobs a nitz", "tests/zorblat.test.sh::frobs_a_nitz")]

    assert refusals == ["build-verify-prompt: pin argument 'tests/zorblat.test.sh::frobs a nitz' is not a test id", ""]
