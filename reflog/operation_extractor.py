import json
import sys
from pathlib import Path

from reflog.models import FileOperation


def extract_operations(messages: list[dict]) -> list[FileOperation]:
    """Extract Edit/Write tool_use blocks from assistant messages."""
    operations = []
    step_number = 1

    for message in messages:
        if not isinstance(message, dict):
            continue

        if message.get("type") != "assistant":
            continue

        msg = message.get("message")
        if not isinstance(msg, dict):
            continue

        content = msg.get("content")
        if not isinstance(content, list):
            continue

        timestamp = message.get("timestamp", "")

        for block in content:
            if not isinstance(block, dict):
                continue

            if block.get("type") != "tool_use":
                continue

            name = block.get("name")
            if name not in ("Edit", "Write"):
                continue

            if "input" not in block:
                print(f"Warning: tool_use block missing 'input' key (id={block.get('id')})", file=sys.stderr)
                continue

            input_data = block["input"]
            file_path = input_data.get("file_path", "")
            if not file_path:
                print(f"Warning: tool_use block has empty file_path (id={block.get('id')})", file=sys.stderr)
                continue
            tool_call_id = block.get("id", "")

            if name == "Edit":
                old_string = input_data.get("old_string", "")
                new_string = input_data.get("new_string", "")
                if old_string == new_string:
                    continue

            operations.append(FileOperation(
                timestamp=timestamp,
                tool=name,
                file_path=file_path,
                input_data=input_data,
                tool_call_id=tool_call_id,
                step_number=step_number,
            ))
            step_number += 1

    return operations


def count_operations_by_session(project_dir: Path) -> dict[str, int]:
    """Count file operations per session in a project directory."""
    result = {}

    for jsonl_file in project_dir.glob("*.jsonl"):
        session_id = jsonl_file.stem
        count = 0

        try:
            with open(jsonl_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        message = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    if not isinstance(message, dict):
                        continue
                    if message.get("type") != "assistant":
                        continue

                    msg = message.get("message")
                    if not isinstance(msg, dict):
                        continue

                    content = msg.get("content")
                    if not isinstance(content, list):
                        continue

                    for block in content:
                        if not isinstance(block, dict):
                            continue
                        if block.get("type") == "tool_use" and block.get("name") in ("Edit", "Write"):
                            if "input" not in block:
                                continue
                            if block.get("name") == "Edit":
                                inp = block["input"]
                                if inp.get("old_string", "") == inp.get("new_string", ""):
                                    continue
                            count += 1
        except OSError:
            continue

        result[session_id] = count

    return result
