from __future__ import annotations

import sys
from io import StringIO

import pytest

from reflog.cli import build_parser


def test_parser_log():
    parser = build_parser()
    args = parser.parse_args(["log", "--limit", "5", "--branch", "main"])
    assert args.command == "log"
    assert args.limit == 5
    assert args.branch == "main"


def test_parser_show():
    parser = build_parser()
    args = parser.parse_args(["show", "a1b2c3d4"])
    assert args.command == "show"
    assert args.session_id == "a1b2c3d4"


def test_parser_replay():
    parser = build_parser()
    args = parser.parse_args(["replay", "a1b2c3d4", "--apply"])
    assert args.command == "replay"
    assert args.session_id == "a1b2c3d4"
    assert args.apply is True


def test_parser_rewind():
    parser = build_parser()
    args = parser.parse_args(["rewind", "a1b2c3d4", "--apply", "--from", "5"])
    assert args.command == "rewind"
    assert args.session_id == "a1b2c3d4"
    assert args.apply is True
    assert args.from_step == 5


def test_no_subcommand():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.command is None


def test_version(capsys):
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "0.1.0" in captured.out
