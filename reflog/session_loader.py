from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from reflog.models import SessionInfo


def find_project_key(cwd: str) -> str:
    """Convert filesystem path to Claude Code project key.

    Example: /Users/foo/bar -> -Users-foo-bar
    """
    # Normalize to forward slashes (handles Windows backslashes)
    normalized = cwd.replace(os.sep, "/").replace("\\", "/")
    return normalized.replace("/", "-")


def get_project_dir(cwd: str) -> Path:
    """Return ~/.claude/projects/<project-key>/"""
    project_key = find_project_key(cwd)
    return Path.home() / ".claude" / "projects" / project_key


def list_sessions(
    project_dir: Path, limit: int = 20, branch: str | None = None
) -> list[SessionInfo]:
    """Read sessions-index.json, sort by modified descending, optionally filter by branch."""
    index_path = project_dir / "sessions-index.json"
    if not index_path.exists():
        return []

    try:
        with index_path.open() as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return []

    entries = data.get("entries", [])

    if branch is not None:
        entries = [e for e in entries if e.get("gitBranch") == branch]

    entries.sort(key=lambda e: e.get("modified", ""), reverse=True)
    entries = entries[:limit]

    sessions = []
    for e in entries:
        sessions.append(
            SessionInfo(
                session_id=e.get("sessionId", ""),
                summary=e.get("summary", ""),
                created=e.get("created", ""),
                modified=e.get("modified", ""),
                message_count=e.get("messageCount", 0),
                git_branch=e.get("gitBranch", ""),
                first_prompt=e.get("firstPrompt", ""),
                full_path=e.get("fullPath", ""),
            )
        )
    return sessions


def load_session_messages(jsonl_path: Path) -> list[dict]:
    """Stream-parse JSONL file line by line. Skip malformed lines with warning."""
    messages = []
    with jsonl_path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                messages.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"Warning: skipping malformed line {lineno} in {jsonl_path}: {e}", file=sys.stderr)
    return messages


def resolve_session_id(project_dir: Path, partial_id: str) -> Path | None:
    """Resolve a full UUID or 8+ char prefix to a JSONL file path.

    Returns the matching path, or None if no match or ambiguous.
    """
    if len(partial_id) < 8:
        return None

    matches = [
        p for p in project_dir.glob("*.jsonl")
        if p.stem.startswith(partial_id)
    ]

    if len(matches) == 1:
        return matches[0]
    return None
