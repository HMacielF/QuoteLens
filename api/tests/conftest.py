import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quotelens.store import CosmosStore, MemoryStore

STORES = ["memory"] + (["cosmos"] if os.environ.get("COSMOS_ENDPOINT") else [])


@pytest.fixture(params=STORES)
def store(request):
    if request.param == "memory":
        return MemoryStore()
    return CosmosStore(os.environ["COSMOS_ENDPOINT"], os.environ["COSMOS_KEY"], "quotelens-test")


@pytest.fixture(autouse=True)
def no_real_extraction(monkeypatch):
    """Tests never call Azure, even if the shell has the extraction settings."""
    for name in ("EXTRACTION_ENDPOINT", "EXTRACTION_DEPLOYMENT", "EXTRACTION_KEY"):
        monkeypatch.delenv(name, raising=False)
