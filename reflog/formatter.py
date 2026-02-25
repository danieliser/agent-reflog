from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

from reflog.models import FileOperation, ReplayResult, RewindResult, SessionInfo

try:
    from rich.console import Console
    from rich.table import Table
    from rich.text import Text

    HAS_RICH = True
    console = Console()
except ImportError:
    HAS_RICH = False
    console = None


def _truncate(s: str, max_len: int) -> str:
    if len(s) > max_len:
        return s[: max_len - 3] + "..."
    return s


def _relative_path(file_path: str) -> str:
    try:
        rel = os.path.relpath(file_path)
        if len(rel) <= len(os.path.basename(file_path)):
            return rel
        # If relpath is longer than basename, use basename with parent dir
        parent = os.path.basename(os.path.dirname(file_path))
        base = os.path.basename(file_path)
        if parent:
            return os.path.join(parent, base)
        return base
    except ValueError:
        # On Windows, relpath can fail across drives
        return os.path.basename(file_path)


def format_session_list(
    sessions: list[SessionInfo], op_counts: dict[str, int] | None = None
) -> str:
    rows = []
    for s in sessions:
        try:
            dt = datetime.fromisoformat(s.modified)
            date_str = dt.strftime("%Y-%m-%d %H:%M")
        except (ValueError, TypeError):
            date_str = str(s.modified)[:16]

        session_id_short = s.session_id[:8]
        ops = str(op_counts[s.session_id]) if op_counts and s.session_id in op_counts else "-"
        summary = _truncate(s.summary, 50)
        rows.append((date_str, session_id_short, str(s.message_count), ops, s.git_branch, summary))

    if HAS_RICH:
        from io import StringIO

        table = Table(show_header=True, header_style="bold")
        table.add_column("Date/Time")
        table.add_column("Session ID")
        table.add_column("Messages", justify="right")
        table.add_column("Ops", justify="right")
        table.add_column("Branch")
        table.add_column("Summary")

        for row in rows:
            table.add_row(*row)

        sio = StringIO()
        rich_console = Console(file=sio, highlight=False)
        rich_console.print(table)
        return sio.getvalue()
    else:
        # Plain text aligned columns
        headers = ("Date/Time", "Session", "Msgs", "Ops", "Branch", "Summary")
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                col_widths[i] = max(col_widths[i], len(cell))

        def fmt_row(row):
            parts = [cell.ljust(col_widths[i]) for i, cell in enumerate(row)]
            return "  ".join(parts).rstrip()

        lines = [fmt_row(headers)]
        lines.append("  ".join("-" * w for w in col_widths))
        for row in rows:
            lines.append(fmt_row(row))
        return "\n".join(lines) + "\n"


def format_operations(operations: list[FileOperation]) -> str:
    lines = []
    for op in operations:
        rel = _relative_path(op.file_path)
        if op.tool == "Edit":
            old_len = len(op.input_data.get("old_string", ""))
            new_len = len(op.input_data.get("new_string", ""))
            size_info = f"old: {old_len} chars → new: {new_len} chars"
        elif op.tool == "Write":
            content_len = len(op.input_data.get("content", ""))
            size_info = f"{content_len} bytes"
        else:
            size_info = ""

        lines.append(f"{op.step_number}. {op.tool}: {rel}  {size_info}")

    lines.append(f"\n({len(operations)} file operations total)")
    return "\n".join(lines)


def format_replay_results(results: list[ReplayResult], dry_run: bool = False) -> str:

    lines = []
    if dry_run:
        lines.append("DRY RUN — use --apply to write changes\n")

    applied = 0
    conflicts = 0

    for r in results:
        rel = _relative_path(r.operation.file_path)
        status = r.status

        if status == "SUCCESS":
            applied += 1
            if HAS_RICH:
                icon = "[green][OK][/green]"
            else:
                icon = "[OK]"
            detail = ""
        elif status == "CONFLICT":
            conflicts += 1
            if HAS_RICH:
                icon = "[red][CONFLICT][/red]"
            else:
                icon = "[CONFLICT]"
            detail = f" — {r.error_msg}" if r.error_msg else ""
        elif status in ("ALREADY_APPLIED", "SKIPPED"):
            if HAS_RICH:
                icon = "[yellow][SKIP][/yellow]"
            else:
                icon = "[SKIP]"
            detail = f" ({status.lower()})"
        else:  # ERROR
            if HAS_RICH:
                icon = "[red][ERROR][/red]"
            else:
                icon = "[ERROR]"
            detail = f" — {r.error_msg}" if r.error_msg else ""

        lines.append(f"{icon} {r.operation.tool}: {rel}{detail}")

    footer = f"Applied: {applied} / {len(results)} operations"
    if conflicts:
        footer += f"  {conflicts} conflicts"
    lines.append(footer)

    if HAS_RICH:
        from io import StringIO
        from rich.console import Console as _Console
        from rich.markup import render

        sio = StringIO()
        rich_console = _Console(file=sio, highlight=False)
        for line in lines:
            rich_console.print(line)
        return sio.getvalue()

    return "\n".join(lines) + "\n"


def format_rewind_results(results: list[RewindResult], dry_run: bool = False) -> str:
    lines = []
    if dry_run:
        lines.append("DRY RUN — use --apply to write changes\n")
    reverted = 0
    conflicts = 0

    for r in results:
        rel = _relative_path(r.operation.file_path)
        status = r.status

        if status == "REVERSED":
            reverted += 1
            if HAS_RICH:
                icon = "[green][OK][/green]"
            else:
                icon = "[OK]"
            detail = ""
        elif status == "CONFLICT":
            conflicts += 1
            if HAS_RICH:
                icon = "[red][CONFLICT][/red]"
            else:
                icon = "[CONFLICT]"
            detail = f" — {r.error_msg}" if r.error_msg else ""
        elif status == "CANNOT_REVERSE":
            if HAS_RICH:
                icon = "[yellow][SKIP][/yellow]"
            else:
                icon = "[SKIP]"
            detail = " (cannot reverse)"
        else:  # ERROR
            if HAS_RICH:
                icon = "[red][ERROR][/red]"
            else:
                icon = "[ERROR]"
            detail = f" — {r.error_msg}" if r.error_msg else ""

        lines.append(f"{icon} {r.operation.tool}: {rel}{detail}")

    footer = f"Reverted: {reverted} / {len(results)} operations"
    lines.append(footer)

    if HAS_RICH:
        from io import StringIO
        from rich.console import Console as _Console

        sio = StringIO()
        rich_console = _Console(file=sio, highlight=False)
        for line in lines:
            rich_console.print(line)
        return sio.getvalue()

    return "\n".join(lines) + "\n"
