"""Shared fixtures. Tests that need a run set IM_RUN_DIR (a run's OUT_DIR) and IM_ROR_DIR (the unzipped ROR snapshot);
without them they are skipped. See README.md, "Testing"."""

import json
import os
from pathlib import Path

import pytest

from institution_mapping.pipeline import RULES


@pytest.fixture(scope="session")
def settings():
    return json.loads((RULES / "settings.json").read_text(encoding="utf-8"))


def _env_dir(name):
    path = os.environ.get(name)
    if not path:
        pytest.skip(f"set {name} to run this test")
    return Path(path)


@pytest.fixture(scope="session")
def run_dir():
    return _env_dir("IM_RUN_DIR")


@pytest.fixture(scope="session")
def ror_dir():
    return _env_dir("IM_ROR_DIR")
