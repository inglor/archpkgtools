"""Test runner module."""

from pathlib import Path
from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

from archpkgtools.pkgops.runner import (
    PackageProcessor,
    run_all,
)


@pytest.fixture
def mock_directory(tmp_path: Path) -> Path:
    """Create a temporary directory for testing."""
    return tmp_path


@pytest.fixture
def mock_package_dir(mock_directory: Path) -> Path:
    """Create a mock package directory with PKGBUILD and .nvchecker.toml."""
    pkgbuild = mock_directory / "PKGBUILD"
    pkgbuild.touch()
    nvchecker = mock_directory / ".nvchecker.toml"
    nvchecker.touch()
    git_dir = mock_directory / ".git"
    git_dir.mkdir()
    return mock_directory


def test_process_single_package_no_pkgbuild(mock_directory: Path) -> None:
    """Test process_single_package without PKGBUILD."""
    processor = PackageProcessor()
    result = processor.process_single_package(mock_directory)

    assert result["checked"] is False
    assert result["skipped"] is True
    assert result["skip_reason"] == "No PKGBUILD found"


def test_process_single_package_git_failure(mock_package_dir: Path) -> None:
    """Test process_single_package with git reset/pull failure."""
    processor = PackageProcessor()

    with patch("archpkgtools.pkgops.runner.reset_and_pull") as mock_reset_pull:
        mock_reset_pull.return_value = False

        result = processor.process_single_package(mock_package_dir)

        assert result["failed"] is True
        assert "Git reset/pull failed" in result["error"]


def test_process_single_package_skip_git(mock_package_dir: Path) -> None:
    """Test process_single_package with git operations skipped."""
    processor = PackageProcessor(skip_git=True)

    with patch("archpkgtools.pkgops.runner.reset_and_pull") as mock_reset_pull, patch(
        "archpkgtools.pkgops.runner.pkgctl_version_check"
    ) as mock_version_check:
        mock_version_check.return_value = {
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
            "out_of_date": False,
        }

        result = processor.process_single_package(mock_package_dir)

        mock_reset_pull.assert_not_called()
        assert result["checked"] is True
        assert result["upgraded"] is False
        assert result["failed"] is False


def test_process_single_package_version_check_failure(mock_package_dir: Path) -> None:
    """Test process_single_package with version check failure."""
    processor = PackageProcessor(skip_git=True)

    with patch("archpkgtools.pkgops.runner.pkgctl_version_check") as mock_version_check:
        mock_version_check.return_value = None

        result = processor.process_single_package(mock_package_dir)

        assert result["failed"] is True
        assert "version check failed" in result["error"]


def test_process_single_package_needs_update_success(mock_package_dir: Path) -> None:
    """Test process_single_package with successful update."""
    processor = PackageProcessor(skip_git=True)

    with patch(
        "archpkgtools.pkgops.runner.pkgctl_version_check"
    ) as mock_version_check, patch(
        "archpkgtools.pkgops.runner.needs_update"
    ) as mock_needs_update, patch(
        "archpkgtools.pkgops.runner.pkgctl_version_upgrade"
    ) as mock_upgrade:
        mock_version_check.return_value = {
            "local_version": "1.0.0",
            "upstream_version": "1.1.0",
            "out_of_date": True,
        }
        mock_needs_update.return_value = True
        mock_upgrade.return_value = True

        result = processor.process_single_package(mock_package_dir)

        assert result["checked"] is True
        assert result["upgraded"] is True
        assert result["failed"] is False
        assert result["local_version"] == "1.0.0"
        assert result["upstream_version"] == "1.1.0"


def test_process_single_package_upgrade_failure(mock_package_dir: Path) -> None:
    """Test process_single_package with upgrade failure."""
    processor = PackageProcessor(skip_git=True)

    with patch(
        "archpkgtools.pkgops.runner.pkgctl_version_check"
    ) as mock_version_check, patch(
        "archpkgtools.pkgops.runner.needs_update"
    ) as mock_needs_update, patch(
        "archpkgtools.pkgops.runner.pkgctl_version_upgrade"
    ) as mock_upgrade:
        mock_version_check.return_value = {
            "local_version": "1.0.0",
            "upstream_version": "1.1.0",
            "out_of_date": True,
        }
        mock_needs_update.return_value = True
        mock_upgrade.return_value = False

        result = processor.process_single_package(mock_package_dir)

        assert result["checked"] is True
        assert result["upgraded"] is False
        assert result["failed"] is True
        assert "upgrade failed" in result["error"]


def test_run_all_empty_directories() -> None:
    """Test run_all with empty directory list."""
    result = run_all([])
    assert result["total_processed"] == 0
    assert result["checked"] == 0
    assert result["upgraded"] == 0
    assert result["failed"] == 0
    assert result["skipped"] == 0
    assert result["results"] == []


def test_run_all_single_directory(mock_package_dir: Path) -> None:
    """Test run_all with a single directory."""
    with patch("archpkgtools.pkgops.runner.PackageProcessor") as MockProcessor, patch(
        "archpkgtools.pkgops.runner.get_optimal_worker_count"
    ) as mock_worker_count:
        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor
        mock_worker_count.return_value = 4  # Simulate 4 big cores

        mock_processor.process_single_package.return_value = {
            "dir": mock_package_dir.name,
            "checked": True,
            "upgraded": True,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": "1.0.0",
            "upstream_version": "1.1.0",
        }

        # Test with default settings (all cores)
        result = run_all([mock_package_dir])
        mock_worker_count.assert_called_with(
            include_little_cores=True, worker_percent=0.8
        )
        assert result["total_processed"] == 1
        assert result["checked"] == 1
        assert result["upgraded"] == 1
        assert result["failed"] == 0
        assert result["skipped"] == 0
        assert len(result["results"]) == 1

        # Test with P-cores only (explicitly disabled E-cores)
        result = run_all([mock_package_dir], use_all_cores=False)
        mock_worker_count.assert_called_with(
            include_little_cores=False, worker_percent=0.8
        )


def test_run_all_multiple_directories(mock_package_dir: Path) -> None:
    """Test run_all with multiple directories."""
    # Create two more package directories
    pkg2 = mock_package_dir.parent / "pkg2"
    pkg2.mkdir()
    (pkg2 / "PKGBUILD").touch()
    (pkg2 / ".nvchecker.toml").touch()

    pkg3 = mock_package_dir.parent / "pkg3"
    pkg3.mkdir()
    (pkg3 / "PKGBUILD").touch()
    (pkg3 / ".nvchecker.toml").touch()

    with patch("archpkgtools.pkgops.runner.PackageProcessor") as MockProcessor:
        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor

        # Simulate different outcomes for different packages
        def side_effect(directory: Path) -> Dict[str, Any]:
            if directory == mock_package_dir:
                return {
                    "dir": directory.name,
                    "checked": True,
                    "upgraded": True,
                    "failed": False,
                    "error": None,
                    "skipped": False,
                    "skip_reason": None,
                    "local_version": "1.0.0",
                    "upstream_version": "1.1.0",
                }
            elif directory == pkg2:
                return {
                    "dir": directory.name,
                    "checked": True,
                    "upgraded": False,
                    "failed": False,
                    "error": None,
                    "skipped": False,
                    "skip_reason": None,
                    "local_version": "1.0.0",
                    "upstream_version": "1.0.0",
                }
            else:  # pkg3
                return {
                    "dir": directory.name,
                    "checked": False,
                    "upgraded": False,
                    "failed": True,
                    "error": "Test error",
                    "skipped": False,
                    "skip_reason": None,
                    "local_version": None,
                    "upstream_version": None,
                }

        mock_processor.process_single_package.side_effect = side_effect

        result = run_all([mock_package_dir, pkg2, pkg3], jobs=2)

        assert result["total_processed"] == 3
        assert result["checked"] == 2
        assert result["upgraded"] == 1
        assert result["failed"] == 1
        assert result["skipped"] == 0
        assert len(result["results"]) == 3
