"""Test bootstrap: isolated SQLite file plus app client fixtures."""

from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
for candidate in (str(ROOT), str(ROOT / "tests")):
    if candidate not in sys.path:
        sys.path.insert(0, candidate)

TEST_DIR = pathlib.Path(tempfile.mkdtemp(prefix="pantrykeep-tests-"))
os.environ["PANTRYKEEP_DB_PATH"] = str(TEST_DIR / "test.db")
os.environ["PANTRYKEEP_SECRET_KEY"] = "cenius-dev-test-secret-4b7d1e9c2a85f360"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main as pantrykeep_app  # noqa: E402


@pytest.fixture()
def client():
    with TestClient(pantrykeep_app.app) as test_client:
        yield test_client


@pytest.fixture()
def fresh_client():
    """A second browser-like client with its own cookie jar."""
    with TestClient(pantrykeep_app.app) as test_client:
        yield test_client
