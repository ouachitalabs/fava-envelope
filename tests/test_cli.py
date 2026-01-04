"""Tests for the fava-envelope CLI."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from fava_envelope.cli.__main__ import cli


@pytest.fixture
def runner():
    """Provide a Click CLI test runner."""
    return CliRunner()


class TestCliValidFile:
    """Tests for CLI with valid beancount files."""

    def test_valid_beancount_file_exits_successfully(
        self, runner, valid_beancount_file: Path
    ):
        """A valid beancount file should process with exit code 0."""
        result = runner.invoke(cli, [str(valid_beancount_file)])

        assert result.exit_code == 0

    def test_valid_file_produces_output(self, runner, valid_beancount_file: Path):
        """CLI should produce tree output for a valid file."""
        result = runner.invoke(cli, [str(valid_beancount_file)])

        assert result.output.strip() != ""

    def test_basic_file_with_envelope_config(self, runner, basic_beancount_file: Path):
        """A beancount file with envelope configuration should process."""
        result = runner.invoke(cli, [str(basic_beancount_file)])

        assert result.exit_code == 0


class TestCliNonExistentFile:
    """Tests for CLI with non-existent files."""

    def test_nonexistent_file_exits_with_error(self, runner):
        """A non-existent file should result in non-zero exit code."""
        result = runner.invoke(cli, ["/nonexistent/path/file.beancount"])

        assert result.exit_code != 0

    def test_nonexistent_file_shows_error_message(self, runner):
        """A non-existent file should show an error message."""
        result = runner.invoke(cli, ["/nonexistent/path/file.beancount"])

        assert (
            "does not exist" in result.output.lower()
            or "error" in result.output.lower()
        )


class TestCliEmptyFile:
    """Tests for CLI with empty beancount files."""

    def test_empty_file_handles_gracefully(self, runner, empty_beancount_file: Path):
        """An empty beancount file should be handled without crashing."""
        result = runner.invoke(cli, [str(empty_beancount_file)])

        # Empty file should not crash - either exits 0 or handles gracefully
        # The key is that it doesn't raise an unhandled exception
        assert result.exception is None or result.exit_code == 0

    def test_minimal_file_processes_successfully(
        self, runner, minimal_beancount_file: Path
    ):
        """A minimal beancount file with just options should process."""
        result = runner.invoke(cli, [str(minimal_beancount_file)])

        assert result.exit_code == 0


class TestCliWithDifferentFixtures:
    """Tests for CLI with various fixture files."""

    def test_multi_month_file(self, runner, multi_month_beancount_file: Path):
        """A multi-month beancount file should process."""
        result = runner.invoke(cli, [str(multi_month_beancount_file)])

        assert result.exit_code == 0

    def test_file_with_mappings(self, runner, with_mappings_beancount_file: Path):
        """A beancount file with account mappings should process."""
        result = runner.invoke(cli, [str(with_mappings_beancount_file)])

        assert result.exit_code == 0

    def test_multi_currency_file(self, runner, multi_currency_beancount_file: Path):
        """A multi-currency beancount file should process."""
        result = runner.invoke(cli, [str(multi_currency_beancount_file)])

        assert result.exit_code == 0
