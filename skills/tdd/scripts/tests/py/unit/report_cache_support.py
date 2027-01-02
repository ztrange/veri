"""What the cases for veri/report_cache.py share."""
import pytest


@pytest.fixture(autouse=True)
def _graphql_driver(monkeypatch):
    monkeypatch.setenv("VERI_GH_DRIVER", "graphql")
