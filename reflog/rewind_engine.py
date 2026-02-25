from __future__ import annotations

from pathlib import Path

from reflog.models import FileOperation, RewindResult


def rewind(
    operations: list[FileOperation],
    dry_run: bool = True,
    from_step: int | None = None,
) -> list[RewindResult]:
    if from_step is not None:
        operations = [op for op in operations if op.step_number >= from_step]

    operations = list(reversed(operations))

    results = []
    for op in operations:
        if op.tool == "Edit":
            results.append(reverse_edit(op, dry_run))
        elif op.tool == "Write":
            results.append(
                RewindResult(
                    operation=op,
                    status="CANNOT_REVERSE",
                    error_msg=(
                        "Write operations cannot be reversed — JSONL does not capture "
                        "original file content. Delete manually if needed."
                    ),
                )
            )
    return results


def reverse_edit(op: FileOperation, dry_run: bool) -> RewindResult:
    path = Path(op.file_path)
    try:
        current_content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return RewindResult(operation=op, status="CONFLICT", error_msg="File not found")

    old_string = op.input_data.get("old_string", "")
    new_string = op.input_data.get("new_string", "")
    replace_all = op.input_data.get("replace_all", False)

    if new_string not in current_content:
        if old_string in current_content:
            return RewindResult(
                operation=op,
                status="REVERSED",
                error_msg="Already reversed",
            )
        return RewindResult(
            operation=op,
            status="CONFLICT",
            error_msg="Expected text not found — file may have been modified externally",
        )

    if replace_all:
        reversed_content = current_content.replace(new_string, old_string)
    else:
        reversed_content = current_content.replace(new_string, old_string, 1)

    if not dry_run:
        try:
            path.write_text(reversed_content, encoding="utf-8")
        except OSError as e:
            return RewindResult(operation=op, status="ERROR", error_msg=str(e))

    return RewindResult(operation=op, status="REVERSED")
