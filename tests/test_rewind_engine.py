from __future__ import annotations

from pathlib import Path

import pytest

from reflog import rewind_engine
from reflog.models import FileOperation


def make_edit_op(file_path: str, old_string: str, new_string: str, step: int = 1) -> FileOperation:
    return FileOperation(
        timestamp="2026-02-25T10:00:00.000Z",
        tool="Edit",
        file_path=file_path,
        input_data={
            "file_path": file_path,
            "old_string": old_string,
            "new_string": new_string,
            "replace_all": False,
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


def test_rewind_edit(tmp_path):
    f = tmp_path / "auth.py"
    # File currently has new_string (post-edit state)
    f.write_text("timeout = 60\n")

    op = make_edit_op(str(f), old_string="timeout = 30", new_string="timeout = 60")
    results = rewind_engine.rewind([op], dry_run=False)
    assert results[0].status == "REVERSED"
    assert f.read_text() == "timeout = 30\n"


def test_rewind_write_cannot_reverse(tmp_path):
    op = make_write_op(str(tmp_path / "new_file.py"), "some content\n")
    results = rewind_engine.rewind([op], dry_run=False)
    assert results[0].status == "CANNOT_REVERSE"


def test_rewind_from_step(tmp_path):
    f1 = tmp_path / "file1.py"
    f2 = tmp_path / "file2.py"
    f3 = tmp_path / "file3.py"

    # All files have new_string applied
    f1.write_text("value = 2\n")
    f2.write_text("value = 4\n")
    f3.write_text("value = 6\n")

    ops = [
        make_edit_op(str(f1), old_string="value = 1", new_string="value = 2", step=1),
        make_edit_op(str(f2), old_string="value = 3", new_string="value = 4", step=2),
        make_edit_op(str(f3), old_string="value = 5", new_string="value = 6", step=3),
    ]

    # from_step=2 means only reverse steps 2 and 3
    results = rewind_engine.rewind(ops, dry_run=False, from_step=2)
    assert len(results) == 2
    # Step 1 was not reversed
    assert f1.read_text() == "value = 2\n"
    # Steps 2 and 3 were reversed
    assert f2.read_text() == "value = 3\n"
    assert f3.read_text() == "value = 5\n"


def test_rewind_reverse_order(tmp_path):
    f = tmp_path / "auth.py"
    # Simulate: step1 changed "A" -> "B", step2 changed "B" -> "C"
    # Current state is "C\n" (both applied)
    f.write_text("C\n")

    ops = [
        make_edit_op(str(f), old_string="A", new_string="B", step=1),
        make_edit_op(str(f), old_string="B", new_string="C", step=2),
    ]

    # Rewind reverses in reverse order: step2 first (C->B), then step1 (B->A)
    results = rewind_engine.rewind(ops, dry_run=False)
    assert len(results) == 2
    # Both should succeed
    assert results[0].status == "REVERSED"
    assert results[1].status == "REVERSED"
    assert f.read_text() == "A\n"


def test_rewind_dry_run(tmp_path):
    f = tmp_path / "auth.py"
    original = "timeout = 60\n"
    f.write_text(original)

    op = make_edit_op(str(f), old_string="timeout = 30", new_string="timeout = 60")
    results = rewind_engine.rewind([op], dry_run=True)
    assert results[0].status == "REVERSED"
    # File should NOT be modified in dry-run
    assert f.read_text() == original


def test_rewind_already_reversed(tmp_path):
    f = tmp_path / "auth.py"
    # File already has old_string (already reversed state)
    f.write_text("timeout = 30\n")

    op = make_edit_op(str(f), old_string="timeout = 30", new_string="timeout = 60")
    results = rewind_engine.rewind([op], dry_run=False)
    assert results[0].status == "REVERSED"
    assert results[0].error_msg is not None
    assert "reversed" in results[0].error_msg.lower() or "already" in results[0].error_msg.lower()
