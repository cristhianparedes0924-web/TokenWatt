import json
import sys
from pathlib import Path
import pytest

# Ensure src/ is on sys.path for direct imports
repo_root = Path(__file__).resolve().parent.parent
src_dir = repo_root / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def openrouter_trimmed_payload():
    path = FIXTURES_DIR / "openrouter_trimmed.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def vastai_trimmed_payload():
    path = FIXTURES_DIR / "vastai_trimmed.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def temp_db_path(tmp_path):
    return str(tmp_path / "test_tokenwatt.db")
