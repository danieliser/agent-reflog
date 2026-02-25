from __future__ import annotations

import json
from pathlib import Path

import pytest

from reflog import operation_extractor, session_loader

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_sample_messages():
    return session_loader.load_session_messages(FIXTURES_DIR / "sample-session.jsonl")


def test_extract_edit_operations():
    messages = load_sample_messages()
    ops = operation_extractor.extract_operations(messages)
    edit_ops = [op for op in ops if op.tool == "Edit"]
    assert len(edit_ops) == 2
    # First edit: authenticate timeout change
    assert edit_ops[0].file_path == "/tmp/test-project/src/auth.py"
    assert "timeout = 30" in edit_ops[0].input_data["old_string"]
    assert "timeout = 60" in edit_ops[0].input_data["new_string"]
    # Second edit: MAX_RETRIES
    assert edit_ops[1].file_path == "/tmp/test-project/src/auth.py"
    assert edit_ops[1].input_data["old_string"] == "MAX_RETRIES = 3"
    assert edit_ops[1].input_data["new_string"] == "MAX_RETRIES = 5"


def test_extract_write_operations():
    messages = load_sample_messages()
    ops = operation_extractor.extract_operations(messages)
    write_ops = [op for op in ops if op.tool == "Write"]
    assert len(write_ops) == 1
    assert write_ops[0].file_path == "/tmp/test-project/src/auth_config.py"
    assert "TIMEOUT = 60" in write_ops[0].input_data["content"]


def test_ignores_non_file_ops():
    messages = load_sample_messages()
    ops = operation_extractor.extract_operations(messages)
    tools = {op.tool for op in ops}
    assert "Read" not in tools


def test_step_numbering():
    messages = load_sample_messages()
    ops = operation_extractor.extract_operations(messages)
    step_numbers = [op.step_number for op in ops]
    assert step_numbers == list(range(1, len(ops) + 1))


def test_skips_noop_edits():
    messages = load_sample_messages()
    ops = operation_extractor.extract_operations(messages)
    # The noop edit (old_string == new_string) should not appear
    noop_ids = {op.tool_call_id for op in ops}
    assert "toolu_edit_noop" not in noop_ids


def test_handles_malformed_content():
    # Message with string content (not list) should be skipped
    messages = [
        {
            "type": "assistant",
            "timestamp": "2026-02-25T10:00:00.000Z",
            "message": {
                "role": "assistant",
                "content": "This is a plain string, not a list",
            },
        }
    ]
    ops = operation_extractor.extract_operations(messages)
    assert ops == []
