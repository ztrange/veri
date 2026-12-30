"""In-process cases for veri/leaf_signs.py: the signs that tell whether a running leaf is stuck."""
import importlib

import pytest


def test_poll_interval_is_the_text_veri_poll_is_set_to_even_when_no_number(monkeypatch):
    monkeypatch.setenv("VERI_POLL", " often ")

    assert importlib.import_module("veri.leaf_signs").poll_interval() == " often "


@pytest.mark.parametrize("setting", [None, ""], ids=["unset", "empty"])
def test_poll_interval_is_1_when_veri_poll_is_unset_or_empty(monkeypatch, setting):
    if setting is None:
        monkeypatch.delenv("VERI_POLL", raising=False)
    else:
        monkeypatch.setenv("VERI_POLL", setting)

    assert importlib.import_module("veri.leaf_signs").poll_interval() == "1"
