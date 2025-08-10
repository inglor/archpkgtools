"""Test pkgctl module."""

import json
import subprocess
from pathlib import Path
from typing import Any, Dict
from unittest.mock import patch

import pytest

from archpkgtools.pkgops.pkgctl import (
    has_nvchecker,
    has_pkgbuild,
    needs_update,
    pkgctl_version_check,
    pkgctl_version_upgrade,
    run_command,
)


@pytest.fixture
def mock_directory(tmp_path: Path) -> Path:
    """Create a temporary directory for testing."""
    return tmp_path


def test_run_command_success(mock_directory: Path) -> None:
    """Test run_command with successful execution."""
    with patch("subprocess.run") as mock_run:
        mock_process = mock_run.return_value
        mock_process.stdout = "command output"
        mock_process.returncode = 0

        success, output = run_command(["ls", "-l"], mock_directory)
        assert success is True
        assert output == "command output"


def test_run_command_failure(mock_directory: Path) -> None:
    """Test run_command with failed execution."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["invalid", "command"], stderr="error message"
        )

        success, output = run_command(["invalid", "command"], mock_directory)
        assert success is False
        assert output == "error message"


def test_has_nvchecker_true(mock_directory: Path) -> None:
    """Test has_nvchecker when .nvchecker.toml exists."""
    nvchecker_file = mock_directory / ".nvchecker.toml"
    nvchecker_file.touch()

    assert has_nvchecker(mock_directory) is True


def test_has_nvchecker_false(mock_directory: Path) -> None:
    """Test has_nvchecker when .nvchecker.toml does not exist."""
    assert has_nvchecker(mock_directory) is False


def test_has_pkgbuild_true(mock_directory: Path) -> None:
    """Test has_pkgbuild when PKGBUILD exists."""
    pkgbuild_file = mock_directory / "PKGBUILD"
    pkgbuild_file.touch()

    assert has_pkgbuild(mock_directory) is True


def test_has_pkgbuild_false(mock_directory: Path) -> None:
    """Test has_pkgbuild when PKGBUILD does not exist."""
    assert has_pkgbuild(mock_directory) is False


def test_pkgctl_version_check_no_nvchecker(mock_directory: Path) -> None:
    """Test pkgctl_version_check without .nvchecker.toml."""
    assert pkgctl_version_check(mock_directory) is None


def test_pkgctl_version_check_success(mock_directory: Path) -> None:
    """Test pkgctl_version_check with successful execution."""
    # Create .nvchecker.toml
    nvchecker_file = mock_directory / ".nvchecker.toml"
    nvchecker_file.touch()

    mock_result = [
        {
            "name": "test-package",
            "local_version": "1.0.0",
            "upstream_version": "1.1.0",
            "out_of_date": True,
        }
    ]

    with patch("subprocess.run") as mock_run:
        mock_process = mock_run.return_value
        mock_process.stdout = json.dumps(mock_result)

        result = pkgctl_version_check(mock_directory)
        assert result == mock_result[0]


def test_pkgctl_version_check_command_failure(mock_directory: Path) -> None:
    """Test pkgctl_version_check when command fails."""
    # Create .nvchecker.toml
    nvchecker_file = mock_directory / ".nvchecker.toml"
    nvchecker_file.touch()

    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["pkgctl", "version", "check"], stderr="error message"
        )

        assert pkgctl_version_check(mock_directory) is None


def test_pkgctl_version_check_invalid_json(mock_directory: Path) -> None:
    """Test pkgctl_version_check with invalid JSON output."""
    # Create .nvchecker.toml
    nvchecker_file = mock_directory / ".nvchecker.toml"
    nvchecker_file.touch()

    with patch("subprocess.run") as mock_run:
        mock_process = mock_run.return_value
        mock_process.stdout = "invalid json"

        assert pkgctl_version_check(mock_directory) is None


def test_pkgctl_version_upgrade_success(mock_directory: Path) -> None:
    """Test pkgctl_version_upgrade with successful execution."""
    with patch("subprocess.run") as mock_run:
        mock_process = mock_run.return_value
        mock_process.stdout = "upgrade successful"

        assert pkgctl_version_upgrade(mock_directory) is True


def test_pkgctl_version_upgrade_failure(mock_directory: Path) -> None:
    """Test pkgctl_version_upgrade with failed execution."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["pkgctl", "version", "upgrade"], stderr="upgrade failed"
        )

        assert pkgctl_version_upgrade(mock_directory) is False


@pytest.mark.parametrize(
    ("result", "expected"),
    [
        ({"out_of_date": True}, True),
        ({"out_of_date": False}, False),
        ({"outdated": True}, True),
        ({"outdated": False}, False),
        ({"status": "outdated"}, True),
        ({"status": "up-to-date"}, False),
        ({"local_version": "1.0.0", "upstream_version": "1.1.0"}, True),
        ({"local_version": "1.0.0", "upstream_version": "1.0.0"}, False),
        ({"current_version": "1.0.0", "latest_version": "1.1.0"}, True),
        ({"current_version": "1.0.0", "latest_version": "1.0.0"}, False),
        ({}, False),
        (None, False),
    ],
)
def test_needs_update(result: Dict[str, Any], expected: bool) -> None:
    """Test needs_update with various inputs."""
    assert needs_update(result) is expected
