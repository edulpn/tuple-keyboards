"""For every test."""
import os

import pytest

from tuple_kb.backends import cad


@pytest.fixture(autouse=True)
def one_at_a_time(monkeypatch):
    """When tests run side by side, each builds one solid after the other, or together they would need more memory than CI has."""
    if int(os.environ.get("PYTEST_XDIST_WORKER_COUNT", 1)) > 1:
        monkeypatch.setattr(cad, "AT_ONCE", 1)
