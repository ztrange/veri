"""In-process cases for veri/verify.py: the test-change phase's one leaf."""
import importlib

from verify_support import (
    BRANCH,
    answering_leaf,
    no_ambient_leaf_args,  # noqa: F401
    record,
    write_inputs,
)


def test_main_test_change_over_three_ids_launches_one_verify_test_change_leaf_and_journals_its_verdict_6483(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("VERI_ISSUE", "931")
    monkeypatch.setenv("VERI_STEP", "5")
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nevery check is kept")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("{{TEST_CHANGES}}\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(verify.build_verify_prompt, "PROMPTS", str(prompts))
    monkeypatch.setattr(verify.build_verify_prompt, "test_change", lambda ids: "\n".join(ids).encode())
    ids = ["tests/x.py::test_one", "tests/x.py::test_two", "tests/x.py::test_three"]

    code = verify.main([*BRANCH, "test-change", "spec.md", *ids])

    assert (code, [(leaf, [i for i in ids if i in prompt]) for leaf, prompt in launches], events.records()) == (
        0, [("verify-test-change", ids)],
        [record("verdict", "verdict=PASS", "reason=every check is kept", issue="931", step="5", phase="test-change")])


def test_main_test_change_over_six_ids_launches_one_leaf_naming_all_six_6483(
        tmp_path, monkeypatch, events, fake_processes):
    monkeypatch.chdir(tmp_path)
    write_inputs(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    launches = answering_leaf(monkeypatch, fake_processes, b"VERDICT: PASS\nevery check is kept")
    events.refuse_event_sh()
    verify = importlib.import_module("veri.verify")
    prompts = tmp_path / "prompts-6483"
    prompts.mkdir()
    (prompts / "verify-test-change.md").write_text("{{TEST_CHANGES}}\n")
    (prompts / "_shared.md").write_text("shared\n")
    (prompts / "_verify-output-contract.md").write_text("contract\n")
    monkeypatch.setattr(verify.build_verify_prompt, "PROMPTS", str(prompts))
    monkeypatch.setattr(verify.build_verify_prompt, "test_change", lambda ids: "\n".join(ids).encode())
    ids = [f"tests/x.py::test_case_{n}" for n in range(1, 7)]

    code = verify.main([*BRANCH, "test-change", "spec.md", *ids])

    assert (code, [(leaf, [i for i in ids if i in prompt]) for leaf, prompt in launches]) == (
        0, [("verify-test-change", ids)])
