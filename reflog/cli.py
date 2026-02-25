from __future__ import annotations

import argparse
import os
import sys

import reflog
from reflog import session_loader, operation_extractor, formatter, replay_engine, rewind_engine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Like git reflog, but for AI agent sessions. "
            "Forensic recovery of file operations from Claude Code JSONL session logs."
        )
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {reflog.__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")

    # log subcommand
    log_parser = subparsers.add_parser("log", help="List recent sessions")
    log_parser.add_argument("--limit", type=int, default=20, help="Max sessions to show (default: 20)")
    log_parser.add_argument("--project", type=str, default=None, help="Override cwd for project detection")
    log_parser.add_argument("--branch", type=str, default=None, help="Filter by git branch")
    log_parser.set_defaults(func=cmd_log)

    # show subcommand
    show_parser = subparsers.add_parser("show", help="Preview file operations in a session")
    show_parser.add_argument("session_id", help="Full UUID or 8+ char prefix")
    show_parser.add_argument("--project", type=str, default=None, help="Override cwd for project detection")
    show_parser.set_defaults(func=cmd_show)

    # replay subcommand
    replay_parser = subparsers.add_parser("replay", help="Replay file operations")
    replay_parser.add_argument("session_id", help="Full UUID or 8+ char prefix")
    replay_parser.add_argument(
        "--apply", action="store_true", default=False, help="Apply changes (default is dry-run)"
    )
    replay_parser.add_argument("--project", type=str, default=None, help="Override cwd for project detection")
    replay_parser.set_defaults(func=cmd_replay)

    # rewind subcommand
    rewind_parser = subparsers.add_parser("rewind", help="Rewind (reverse) file operations")
    rewind_parser.add_argument("session_id", help="Full UUID or 8+ char prefix")
    rewind_parser.add_argument(
        "--apply", action="store_true", default=False, help="Apply changes (default is dry-run)"
    )
    rewind_parser.add_argument(
        "--from", type=int, default=None, dest="from_step", help="Step number to start rewinding from"
    )
    rewind_parser.add_argument("--project", type=str, default=None, help="Override cwd for project detection")
    rewind_parser.set_defaults(func=cmd_rewind)

    return parser


def run(args) -> int:
    return args.func(args)


def cmd_log(args) -> int:
    cwd = args.project if args.project else os.getcwd()
    project_dir = session_loader.get_project_dir(cwd)
    sessions = session_loader.list_sessions(project_dir, limit=args.limit, branch=args.branch)

    if not sessions:
        print("No sessions found for this project.")
        print(f"Project dir: {project_dir}")
        return 1

    op_counts = operation_extractor.count_operations_by_session(project_dir)
    print(formatter.format_session_list(sessions, op_counts), end="")
    return 0


def cmd_show(args) -> int:
    cwd = args.project if args.project else os.getcwd()
    project_dir = session_loader.get_project_dir(cwd)

    jsonl_path = session_loader.resolve_session_id(project_dir, args.session_id)
    if jsonl_path is None:
        print(f"Error: session '{args.session_id}' not found or ambiguous.", file=sys.stderr)
        return 1

    messages = session_loader.load_session_messages(jsonl_path)
    operations = operation_extractor.extract_operations(messages)

    if not operations:
        print("No file operations found in this session.")
        return 0

    print(formatter.format_operations(operations))
    return 0


def cmd_replay(args) -> int:
    cwd = args.project if args.project else os.getcwd()
    project_dir = session_loader.get_project_dir(cwd)

    jsonl_path = session_loader.resolve_session_id(project_dir, args.session_id)
    if jsonl_path is None:
        print(f"Error: session '{args.session_id}' not found or ambiguous.", file=sys.stderr)
        return 1

    messages = session_loader.load_session_messages(jsonl_path)
    operations = operation_extractor.extract_operations(messages)

    dry_run = not args.apply
    results = replay_engine.replay(operations, dry_run=dry_run)
    print(formatter.format_replay_results(results, dry_run=dry_run), end="")

    if any(r.status == "CONFLICT" for r in results):
        return 2
    return 0


def cmd_rewind(args) -> int:
    cwd = args.project if args.project else os.getcwd()
    project_dir = session_loader.get_project_dir(cwd)

    jsonl_path = session_loader.resolve_session_id(project_dir, args.session_id)
    if jsonl_path is None:
        print(f"Error: session '{args.session_id}' not found or ambiguous.", file=sys.stderr)
        return 1

    messages = session_loader.load_session_messages(jsonl_path)
    operations = operation_extractor.extract_operations(messages)

    dry_run = not args.apply
    results = rewind_engine.rewind(operations, dry_run=dry_run, from_step=args.from_step)
    print(formatter.format_rewind_results(results, dry_run=dry_run), end="")

    return 0
