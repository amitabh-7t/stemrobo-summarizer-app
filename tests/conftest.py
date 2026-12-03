import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SAMPLES = ROOT / "samples"


@pytest.fixture
def sample():
    return lambda name: (name, (SAMPLES / name).read_bytes())


def pytest_addoption(parser):
    parser.addoption("--run-models", action="store_true", help="run slow tests that load the real HF models")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-models"):
        return
    skip = pytest.mark.skip(reason="needs --run-models (downloads/loads ~4 GB of models)")
    for it in items:
        if "models" in it.keywords:
            it.add_marker(skip)
