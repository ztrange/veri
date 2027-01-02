"""In-process pins on what a revise or exhausted prompt makes of the rejection reason file."""
import importlib

import pytest
from build_develop_prompt_support import runs_issue_number  # noqa: F401

SENTENCE = (b" You may edit the cases the `TEST_CHANGE:` lines of the rejection reason name, and the helpers they call, "
            b"only to put the lost check back.")
FROZEN = b"Frozen test text, which you may not edit, so not yours to fix: "
TEXT_LINES = (b"REJECT\n"
              b"TEST_TEXT: tests/test_a.py:7\n"
              b"TEST_TEXT:tests/test_b.py:8\n"
              b"TEST_TEXT:\t  tests/test_c.py:9\n"
              b"the verifier wrote TEST_TEXT: tests/test_d.py:10\n"
              b"veri/prod.py:12 a value is untested")


@pytest.fixture
def prompt(tmp_path, capsysbinary, monkeypatch):
    monkeypatch.chdir(tmp_path)
    module = importlib.import_module("veri.build_develop_prompt")
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\n")
    reason = tmp_path / "reason.md"

    def run(phase, text):
        reason.write_bytes(text + b"\n")
        head = ["exhausted"] if phase == "exhausted" else ["revise", phase]
        code = module.main([*head, str(spec), "s", "make test", str(reason)])
        out, err = capsysbinary.readouterr()
        assert (code, err) == (0, b"")
        return out

    return run


def _between(out, start, end):
    return out.split(start, 1)[1].split(end, 1)[0]


def _reason_held(out):
    return _between(out, b"### The verifier's rejection reason (address exactly this)\n\n",
                    b"\n\n### When the step is too big for one green")


def _exhausted_reason_held(out):
    after = out.split(b"### The verifier's last rejection reason\n\n", 1)[1]
    return after.split(b"\n\n### The issue's behavior spec", 1)[0]


def _edit_line(out):
    return _between(out, b"2. Edit a test only as the phase you are redoing allows. ", b"\n3. ")


@pytest.mark.parametrize("text", [
    b"a check was lost\nTEST_CHANGE: tests/test_a.py::test_a",
    b"a check was lost\nTEST_CHANGE:tests/test_a.py::test_a",
    b"TEST_CHANGE: tests/test_a.py::test_a\nTEST_CHANGE: tests/test_b.py::test_b",
    b"TEST_CHANGE: tests/test_a.py lost a check\nTEST_CHANGE: tests/test_b.py::test_b",
    b"TEST_CHANGE: ::test_a",
    b"TEST_CHANGE: tests/test_a.py::t",
], ids=["one line", "no blank after the colon", "two lines", "only the second names a case",
        "only a blank before the separator", "one character after the separator"])
def test_a_refactor_revise_grants_the_test_edit_once_for_a_change_line_naming_a_case(prompt, text):
    base = _edit_line(prompt("refactor", b"rejected"))
    out = prompt("refactor", text)

    assert (_reason_held(out), _edit_line(out), out.count(SENTENCE)) == (text, base + SENTENCE, 1)


@pytest.mark.parametrize("text", [
    b"a check was lost\nTEST_CHANGE: tests/test_a.py lost its check",
    b"TEST_CHANGE: tests/test_a.py::",
    b"TEST_CHANGE:::test_a",
    b"the verifier wrote TEST_CHANGE: tests/test_a.py::test_a",
    b"  TEST_CHANGE: tests/test_a.py::test_a",
    b"TEST_CHANGE: tests/test_a.py\ntests/test_a.py::test_a",
    b"a check was lost in tests/test_a.py::test_a",
], ids=["no separator", "nothing after the separator", "nothing before the separator", "quoted mid line", "indented",
        "case on the next line", "no change line"])
def test_a_refactor_revise_grants_no_test_edit_without_a_change_line_naming_a_case(prompt, text):
    base = _edit_line(prompt("refactor", b"rejected"))
    out = prompt("refactor", text)

    assert (_reason_held(out), _edit_line(out), out.count(SENTENCE)) == (text, base, 0)


@pytest.mark.parametrize("phase", ["red", "green", "contract-a", "surround"])
def test_a_revise_of_another_phase_adds_no_sentence_for_a_change_line_naming_a_case(prompt, phase):
    text = b"a check was lost\nTEST_CHANGE: tests/test_a.py::test_a"
    base = _edit_line(prompt(phase, b"rejected"))
    out = prompt(phase, text)

    assert (_reason_held(out), _edit_line(out), out.count(SENTENCE)) == (text, base, 0)


@pytest.mark.parametrize("phase, held", [("green", _reason_held), ("exhausted", _exhausted_reason_held)])
def test_a_green_revise_and_an_exhausted_prompt_reword_each_test_text_line(prompt, phase, held):
    out = prompt(phase, TEXT_LINES)

    assert held(out) == (b"REJECT\n" +
                         FROZEN + b"tests/test_a.py:7\n" +
                         FROZEN + b"tests/test_b.py:8\n" +
                         FROZEN + b"tests/test_c.py:9\n"
                         b"the verifier wrote TEST_TEXT: tests/test_d.py:10\n"
                         b"veri/prod.py:12 a value is untested")


@pytest.mark.parametrize("phase", ["red", "refactor"])
def test_a_red_and_a_refactor_revise_keep_test_text_lines_as_written(prompt, phase):
    assert _reason_held(prompt(phase, TEXT_LINES)) == TEXT_LINES
