"""Helpers the in-process build_develop_prompt suites share."""
import re

import pytest

from conftest import SCRIPTS

NAMED_REVISABLE = {"migrate", "contract-a", "contract-b", "rebase"}


def want_revise(module, capsysbinary):
    capsysbinary.readouterr()
    assert module.main(["revise", "<unknown>", "spec", "s", "c", "reason"]) == 2
    err = capsysbinary.readouterr().err
    want = re.search(rb"\(want ([^)]*)\)", err).group(1).decode()
    assert NAMED_REVISABLE <= set(want.split("|"))
    return want


def revisable_phases(module, capsysbinary):
    return want_revise(module, capsysbinary).split("|")


def _fragment(name, after_include=False):
    text = (SCRIPTS / "prompts" / name).read_bytes()
    if after_include:
        text = text.split(b"}}", 1)[1]
    return re.sub(rb"\s+", b" ", text).strip()


@pytest.fixture(autouse=True)
def runs_issue_number(monkeypatch):
    monkeypatch.setenv("VERI_ISSUE", "3123")


def _spec(tmp_path, extra=""):
    spec = tmp_path / "spec.md"
    spec.write_text('zorblat("Frob & Nitz/Quux") must return "frob-nitz-quux" — see {ref}\\n done.\n' + extra)
    return str(spec)
