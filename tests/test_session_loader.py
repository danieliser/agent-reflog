from __future__ import annotations

import json
from pathlib import Path

import pytest

from reflog import session_loader


def test_find_project_key_basic():
    assert session_loader.find_project_key("/Users/foo/bar") == "-Users-foo-bar"


def test_find_project_key_windows():
    # Windows drive letter colon preserved — matches implementation; Claude Code's actual Windows behavior is unverified
    result = session_loader.find_project_key("C:\\Users\\foo")
    assert result == "C:-Users-foo"


def test_list_sessions(tmp_project_dir):
    sessions = session_loader.list_sessions(tmp_project_dir)
    assert len(sessions) == 3


def test_list_sessions_sorted_by_modified_desc(tmp_project_dir):
    sessions = session_loader.list_sessions(tmp_project_dir)
    # Verify sorted descending by modified
    modified_times = [s.modified for s in sessions]
    assert modified_times == sorted(modified_times, reverse=True)
    # Most recent is the auth session
    assert sessions[0].session_id == "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


def test_list_sessions_with_limit(tmp_project_dir):
    sessions = session_loader.list_sessions(tmp_project_dir, limit=1)
    assert len(sessions) == 1


def test_list_sessions_branch_filter(tmp_project_dir):
    sessions = session_loader.list_sessions(tmp_project_dir, branch="fix/auth-timeout")
    assert len(sessions) == 2
    for s in sessions:
        assert s.git_branch == "fix/auth-timeout"


def test_list_sessions_missing_index(tmp_path):
    empty_dir = tmp_path / "nonexistent"
    sessions = session_loader.list_sessions(empty_dir)
    assert sessions == []


def test_resolve_session_id_full(tmp_project_dir):
    full_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    result = session_loader.resolve_session_id(tmp_project_dir, full_id)
    assert result is not None
    assert result.stem == full_id


def test_resolve_session_id_prefix(tmp_project_dir):
    result = session_loader.resolve_session_id(tmp_project_dir, "a1b2c3d4")
    assert result is not None
    assert result.stem == "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


def test_resolve_session_id_ambiguous(tmp_project_dir):
    # Create a second file with same prefix to force ambiguity
    second = tmp_project_dir / "a1b2c3d4-0000-0000-0000-000000000000.jsonl"
    second.write_text("{}\n")
    result = session_loader.resolve_session_id(tmp_project_dir, "a1b2c3d4")
    assert result is None


def test_resolve_session_id_too_short(tmp_project_dir):
    result = session_loader.resolve_session_id(tmp_project_dir, "a1b2c3")
    assert result is None


def test_load_session_messages(tmp_project_dir):
    jsonl_path = tmp_project_dir / "a1b2c3d4-e5f6-7890-abcd-ef1234567890.jsonl"
    messages = session_loader.load_session_messages(jsonl_path)
    # 5 lines in sample-session.jsonl (user + 4 assistant)
    assert len(messages) == 5
    assert messages[0]["type"] == "user"
    assert messages[1]["type"] == "assistant"
