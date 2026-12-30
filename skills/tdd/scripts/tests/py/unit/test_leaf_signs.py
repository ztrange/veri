"""In-process cases for veri/leaf_signs.py: the signs that tell whether a running leaf is stuck."""
import importlib


def test_poll_interval_is_the_text_veri_poll_is_set_to_even_when_no_number(monkeypatch):
    monkeypatch.setenv("VERI_POLL", " often ")

    assert importlib.import_module("veri.leaf_signs").poll_interval() == " often "
