from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from reflog.models import FileOperation

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def tmp_project_dir(tmp_path):
    """Copy sessions-index.json and sample JSONL to tmp_path, returns path."""
    # Copy sessions index
    shutil.copy(FIXTURES_DIR / "sessions-index.json", tmp_path / "sessions-index.json")

    # Copy sample JSONL as the first session UUID
    session_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    shutil.copy(
        FIXTURES_DIR / "sample-session.jsonl",
        tmp_path / f"{session_id}.jsonl",
    )
    return tmp_path


@pytest.fixture
def sample_operations():
    """Return a hand-built list of 3 FileOperation objects for testing engines."""
    return [
        FileOperation(
            timestamp="2026-02-25T10:02:00.000Z",
            tool="Edit",
            file_path="/tmp/test-project/src/auth.py",
            input_data={
                "file_path": "/tmp/test-project/src/auth.py",
                "old_string": "def authenticate(user, password):\n    timeout = 30\n    return check_credentials(user, password, timeout)",
                "new_string": "def authenticate(user, password):\n    timeout = 60\n    return check_credentials(user, password, timeout)",
                "replace_all": False,
            },
            tool_call_id="toolu_edit_001",
            step_number=1,
        ),
        FileOperation(
            timestamp="2026-02-25T10:02:00.000Z",
            tool="Edit",
            file_path="/tmp/test-project/src/auth.py",
            input_data={
                "file_path": "/tmp/test-project/src/auth.py",
                "old_string": "MAX_RETRIES = 3",
                "new_string": "MAX_RETRIES = 5",
                "replace_all": False,
            },
            tool_call_id="toolu_edit_002",
            step_number=2,
        ),
        FileOperation(
            timestamp="2026-02-25T10:03:00.000Z",
            tool="Write",
            file_path="/tmp/test-project/src/auth_config.py",
            input_data={
                "file_path": "/tmp/test-project/src/auth_config.py",
                "content": "# Auth configuration\nTIMEOUT = 60\nMAX_RETRIES = 5\nSECRET_KEY = 'change-me-in-production'\n",
            },
            tool_call_id="toolu_write_001",
            step_number=3,
        ),
    ]


@pytest.fixture
def tmp_file_tree(tmp_path):
    """Create temp files matching the Edit operations' file_path targets with initial content."""
    auth_py = tmp_path / "auth.py"
    auth_py.write_text(
        "def authenticate(user, password):\n    timeout = 30\n    return check_credentials(user, password, timeout)\n\nMAX_RETRIES = 3\n",
        encoding="utf-8",
    )
    return tmp_path
