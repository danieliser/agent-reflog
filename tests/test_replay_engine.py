from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from reflog import replay_engine
from reflog.models import FileOperation


def make_edit_op(file_path: str, old_string: str, new_string: str, step: int = 1, replace_all: bool = False) -> FileOperation:
    return FileOperation(
        timestamp="2026-02-25T10:00:00.000Z",
        tool="Edit",
        file_path=file_path,
        input_data={
            "file_path": file_path,
            "old_string": old_string,
            "new_string": new_string,
            "replace_all": replace_all,
        },
        tool_call_id=f"toolu_edit_{step:03d}",
        step_number=step,
    )


def make_write_op(file_path: str, content: str, step: int = 1) -> FileOperation:
    return FileOperation(
        timestamp="2026-02-25T10:00:00.000Z",
        tool="Write",
        file_path=file_path,
        input_data={
            "file_path": file_path,
            "content": content,
        },
        tool_call_id=f"toolu_write_{step:03d}",
        step_number=step,
    )


def test_replay_edit_success(tmp_path):
    f = tmp_path / "auth.py"
    f.write_text("def authenticate(user):\n    timeout = 30\n    return True\n")

    op = make_edit_op(
        str(f),
        old_string="timeout = 30",
        new_string="timeout = 60",
    )
    results = replay_engine.replay([op], dry_run=False)
    assert len(results) == 1
    assert results[0].status == "SUCCESS"
    assert "timeout = 60" in f.read_text()


def test_replay_edit_conflict(tmp_path):
    f = tmp_path / "auth.py"
    f.write_text("def authenticate(user):\n    timeout = 999\n    return True\n")

    op = make_edit_op(
        str(f),
        old_string="timeout = 30",
        new_string="timeout = 60",
    )
    results = replay_engine.replay([op], dry_run=False)
    assert results[0].status == "CONFLICT"


def test_replay_edit_already_applied(tmp_path):
    f = tmp_path / "auth.py"
    f.write_text("def authenticate(user):\n    timeout = 60\n    return True\n")

    op = make_edit_op(
        str(f),
        old_string="timeout = 30",
        new_string="timeout = 60",
    )
    results = replay_engine.replay([op], dry_run=False)
    assert results[0].status == "ALREADY_APPLIED"


def test_replay_edit_file_not_found(tmp_path):
    op = make_edit_op(
        str(tmp_path / "nonexistent.py"),
        old_string="timeout = 30",
        new_string="timeout = 60",
    )
    results = replay_engine.replay([op], dry_run=False)
    assert results[0].status == "CONFLICT"
    assert "not found" in (results[0].error_msg or "").lower()


def test_replay_write_new_file(tmp_path):
    target = tmp_path / "new_module.py"
    assert not target.exists()

    op = make_write_op(str(target), "# new module\nVALUE = 42\n")
    results = replay_engine.replay([op], dry_run=False)
    assert results[0].status == "SUCCESS"
    assert target.exists()
    assert "VALUE = 42" in target.read_text()


def test_replay_write_existing_file(tmp_path):
    target = tmp_path / "existing.py"
    target.write_text("old content\n")

    op = make_write_op(str(target), "new content\n")
    results = replay_engine.replay([op], dry_run=False)
    assert results[0].status == "SUCCESS"
    assert results[0].error_msg is not None
    assert "file exists" in results[0].error_msg.lower()
    assert target.read_text() == "new content\n"


def test_replay_dry_run(tmp_path):
    f = tmp_path / "auth.py"
    original = "timeout = 30\n"
    f.write_text(original)

    op = make_edit_op(str(f), old_string="timeout = 30", new_string="timeout = 60")
    results = replay_engine.replay([op], dry_run=True)
    assert results[0].status == "SUCCESS"
    # File should NOT be modified in dry-run
    assert f.read_text() == original


def test_replay_edit_oserror(tmp_path):
    f = tmp_path / "readonly.py"
    f.write_text("timeout = 30\n")
    # Make read-only
    f.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)

    op = make_edit_op(str(f), old_string="timeout = 30", new_string="timeout = 60")
    try:
        results = replay_engine.replay([op], dry_run=False)
        # Should either raise or return ERROR status
        assert results[0].status == "ERROR"
    except OSError:
        pass
    finally:
        # Restore permissions for cleanup
        f.chmod(stat.S_IRUSR | stat.S_IWUSR)
