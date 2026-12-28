"""Every develop and verify prompt names the veri scripts it tells a leaf to run by absolute path."""
import importlib
import os
import re

import pytest

SHA = "abc1234"


@pytest.fixture(autouse=True)
def runs_issue_number(monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "5259")


def develop_argvs(bdp, spec, extra):
    for phase in (p for p in bdp.PHASES if p != "revise"):
        if phase == "legacy":
            yield [phase, spec, "make test", extra]
            continue
        tails = [["1", "2"]] if phase == "over-budget" else [[extra] * n for n in range(20)]
        yield next(argv for argv in ([phase, spec, "the step", "make test", *tail] for tail in tails)
                   if isinstance(bdp.arguments(argv), bdp.Arguments))
    for revised in bdp.REVISE_PHASES:
        yield ["revise", revised, spec, "the step", "make test", extra, *([extra] if revised == "diff" else [])]


@pytest.fixture
def rendered(tmp_path, fake_processes, monkeypatch):
    spec = tmp_path / "spec.md"
    spec.write_bytes(b"# spec\nthe issue body\n")
    extra = tmp_path / "extra.md"
    extra.write_bytes(b"x\n")
    bdp = importlib.import_module("veri.build_develop_prompt")
    bvp = importlib.import_module("veri.build_verify_prompt")
    monkeypatch.setattr(importlib.import_module("veri.verify_prompt_slots"), "touching_cases", lambda path: b"")
    prompts, refused = [], []
    fake_processes.answers(
        {"git ls-files": (0, "", ""), "git cat-file": (0, "", ""), "git rev-parse": (0, SHA + "\n", "")})
    for argv in develop_argvs(bdp, str(spec), str(extra)):
        parsed = bdp.arguments(argv)
        assert isinstance(parsed, bdp.Arguments), (argv, parsed.message)
        text = bdp.render(parsed, bdp.fragments(parsed.phase, parsed.revised_phase, parsed.args[1], False))
        assert isinstance(text, bytes), (argv, text.message)
        prompts.append((f"develop {' '.join(argv[:2])}", text))
    for phase in bvp.PHASES + bvp.INTERFACE_PHASES + bvp.VERIFY_ONLY_PHASES:
        test_path = {"diff": SHA, "rebase": SHA, "branch": ""}.get(phase, str(extra))
        code, text = bvp.build(bvp.Request(
            "the step", "" if phase == "surround" else "make unit", phase, str(spec), test_path,
            "" if phase == "diff" else SHA, branch_base=SHA, step_green=SHA if phase == "refactor" else "",
            root=str(tmp_path)))
        if code:
            refused.append(phase)
        else:
            prompts.append((f"verify {phase}", text))
    assert refused == []
    return prompts


def bare_and_runnable(prompts, script):
    name = re.escape(script.encode())
    bare = [label for label, text in prompts if re.search(rb"(?<![/\w.-])" + name, text)]
    paths = {path for _, text in prompts for path in re.findall(rb"/\S*?" + name, text)}
    return len(prompts) > 30, bare, bool(paths) and all(os.access(p.decode(), os.X_OK) for p in paths)


def test_rendered_prompts_name_affected_suites_by_absolute_path(rendered):
    assert bare_and_runnable(rendered, "affected-suites.sh") == (True, [], True)


def test_rendered_prompts_name_tests_frozen_by_absolute_path(rendered):
    assert bare_and_runnable(rendered, "tests-frozen.sh") == (True, [], True)
