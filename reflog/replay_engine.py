from __future__ import annotations

from pathlib import Path
from typing import Optional

from reflog.models import FileOperation, ReplayResult


def replay(operations: list[FileOperation], dry_run: bool = True) -> list[ReplayResult]:
    results = []
    for op in operations:
        if op.tool == "Edit":
            results.append(apply_edit(op, dry_run))
        elif op.tool == "Write":
            results.append(apply_write(op, dry_run))
    return results


def apply_edit(op: FileOperation, dry_run: bool) -> ReplayResult:
    path = Path(op.file_path)
    try:
        current_content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ReplayResult(operation=op, status="CONFLICT", error_msg="File not found")

    old_string = op.input_data.get("old_string", "")
    new_string = op.input_data.get("new_string", "")
    replace_all = op.input_data.get("replace_all", False)

    if old_string not in current_content:
        if new_string in current_content:
            return ReplayResult(operation=op, status="ALREADY_APPLIED")
        return ReplayResult(operation=op, status="CONFLICT", error_msg="old_string not found")

    if replace_all:
        new_content = current_content.replace(old_string, new_string)
    else:
        new_content = current_content.replace(old_string, new_string, 1)

    if not dry_run:
        try:
            path.write_text(new_content, encoding="utf-8")
        except OSError as e:
            return ReplayResult(operation=op, status="ERROR", error_msg=str(e))

    return ReplayResult(
        operation=op,
        status="SUCCESS",
        old_content=current_content,
        new_content=new_content,
    )


def apply_write(op: FileOperation, dry_run: bool) -> ReplayResult:
    content = op.input_data.get("content", "")
    path = Path(op.file_path)

    error_msg: Optional[str] = None
    if path.exists():
        error_msg = "file exists, will overwrite"

    if not dry_run:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        except OSError as e:
            return ReplayResult(operation=op, status="ERROR", error_msg=str(e))

    return ReplayResult(
        operation=op,
        status="SUCCESS",
        error_msg=error_msg,
        new_content=content,
    )
