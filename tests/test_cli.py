"""Tests for the CLI module."""

import pytest
from src.cli.main import cli


class TestLogsCommand:
    def test_logs_tail_non_negative_default(self, monkeypatch):
        """Default tail value should be 50 (positive)."""
        monkeypatch.setattr("sys.argv", ["ao", "logs", "agent-123"])
        # Should not raise
        cli()

    def test_logs_tail_negative_raises(self, monkeypatch):
        """Negative tail should be rejected."""
        monkeypatch.setattr("sys.argv", ["ao", "logs", "agent-123", "--tail", "-5"])
        with pytest.raises(SystemExit):
            cli()

    def test_logs_tail_zero_accepted(self, monkeypatch):
        """Tail of 0 should be accepted."""
        monkeypatch.setattr("sys.argv", ["ao", "logs", "agent-123", "--tail", "0"])
        # Should not raise
        cli()
