from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FileOperation:
    timestamp: str
    tool: str  # "Edit" | "Write"
    file_path: str
    input_data: dict
    tool_call_id: str
    step_number: int

    def __repr__(self) -> str:
        return (
            f"FileOperation(step={self.step_number}, tool={self.tool!r}, "
            f"file={os.path.basename(self.file_path)!r})"
        )


@dataclass
class ReplayResult:
    operation: FileOperation
    status: str  # "SUCCESS" | "CONFLICT" | "ALREADY_APPLIED" | "SKIPPED" | "ERROR"
    error_msg: Optional[str] = None
    old_content: Optional[str] = None
    new_content: Optional[str] = None


@dataclass
class RewindResult:
    operation: FileOperation
    status: str  # "REVERSED" | "CONFLICT" | "CANNOT_REVERSE" | "ERROR"
    error_msg: Optional[str] = None


@dataclass
class SessionInfo:
    session_id: str
    summary: str
    created: str
    modified: str
    message_count: int
    git_branch: str
    first_prompt: str
    full_path: str
