"""Test utils module."""

import logging
from pathlib import Path
from unittest.mock import patch

import pytest

from archpkgtools.pkgops.utils import (
    find_pkgbuild,
    format_duration,
    setup_logging,
)


@pytest.fixture
def mock_directory(tmp_path: Path) -> Path:
    """Create a temporary directory for testing."""
    return tmp_path


def test_setup_logging_verbose() -> None:
    """Test setup_logging with verbose flag."""
    with patch("logging.basicConfig") as mock_basic_config:
        setup_logging(verbose=True)
        mock_basic_config.assert_called_once()
        args, kwargs = mock_basic_config.call_args
        assert kwargs["level"] == logging.DEBUG


def test_setup_logging_non_verbose() -> None:
    """Test setup_logging without verbose flag."""
    with patch("logging.basicConfig") as mock_basic_config:
        setup_logging(verbose=False)
        mock_basic_config.assert_called_once()
        args, kwargs = mock_basic_config.call_args
        assert kwargs["level"] == logging.INFO


def test_find_pkgbuild_exists(mock_directory: Path) -> None:
    """Test find_pkgbuild when PKGBUILD exists."""
    pkgbuild_path = mock_directory / "PKGBUILD"
    pkgbuild_path.touch()

    result = find_pkgbuild(mock_directory)
    assert result == pkgbuild_path


def test_find_pkgbuild_not_exists(mock_directory: Path) -> None:
    """Test find_pkgbuild when PKGBUILD does not exist."""
    result = find_pkgbuild(mock_directory)
    assert result is None


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        (0.123, "123ms"),
        (0.0045, "5ms"),  # rounds to nearest ms
        (1.5, "1.5s"),
        (45.7, "45.7s"),
        (65.3, "1m 5.3s"),
        (3661.7, "61m 1.7s"),
    ],
)
def test_format_duration(seconds: float, expected: str) -> None:
    """Test format_duration with various inputs."""
    assert format_duration(seconds) == expected
