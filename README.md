# agent-reflog

Like git reflog, but for AI agent sessions.

## What it does

agent-reflog parses Claude Code JSONL session logs to reconstruct a forensic timeline of file
operations performed by an agent. When an agent session goes wrong — overwrites a file, loses
edits, or crashes mid-task — agent-reflog lets you inspect exactly what happened and replay or
rewind those changes to recover your work.

## Install

```bash
pip install agent-reflog
# or with colored output:
pip install agent-reflog[rich]
```

## Quick Start

```bash
# List recent sessions
reflog log

# Preview what an agent did
reflog show abc12345

# Replay lost edits (dry-run by default)
reflog replay abc12345

# Actually apply the changes
reflog replay abc12345 --apply

# Rewind agent changes from step 5 onward
reflog rewind abc12345 --apply --from 5
```

## How it works

agent-reflog reads JSONL session files from `~/.claude/projects/` and extracts tool call
records that represent file operations (reads, writes, edits). It builds an ordered log of
every operation the agent performed, including the before/after content where available,
so you can replay forward to recover lost changes or rewind backward to undo unwanted ones.

## Commands

| Command  | Description                                              |
|----------|----------------------------------------------------------|
| `log`    | List recent agent sessions with timestamps and summaries |
| `show`   | Show all file operations from a specific session         |
| `replay` | Re-apply file writes from a session (dry-run by default) |
| `rewind` | Undo agent file changes from a session or a given step   |

## Requirements

- Python 3.8+
- Claude Code session logs (`~/.claude/projects/`)

## License

MIT
