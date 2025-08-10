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


@pytest.fixture
def mock_package_dir_no_nvchecker(mock_directory: Path) -> Path:
    """Create a mock package directory with PKGBUILD but no .nvchecker.toml."""
    pkgbuild = mock_directory / "PKGBUILD"
    pkgbuild.touch()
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


def test_process_single_package_no_nvchecker(
    mock_package_dir_no_nvchecker: Path,
) -> None:
    """Test process_single_package without .nvchecker.toml."""
    processor = PackageProcessor(skip_git=True)
    result = processor.process_single_package(mock_package_dir_no_nvchecker)

    assert result["checked"] is False
    assert result["skipped"] is True
    assert result["skip_reason"] == "No .nvchecker.toml found"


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


def test_process_single_package_exception_handling(mock_package_dir: Path) -> None:
    """Test process_single_package with exception during processing."""
    processor = PackageProcessor(skip_git=True)

    with patch("archpkgtools.pkgops.runner.has_pkgbuild") as mock_has_pkgbuild:
        # Simulate an exception being raised
        mock_has_pkgbuild.side_effect = Exception("Test exception")

        result = processor.process_single_package(mock_package_dir)

        assert result["failed"] is True
        assert "Test exception" in result["error"]


def test_run_all_empty_directories() -> None:
    """Test run_all with empty directory list."""
    result = run_all([])
    assert result["total_processed"] == 0
    assert result["checked"] == 0
    assert result["upgraded"] == 0
    assert result["failed"] == 0
    assert result["skipped"] == 0
    assert result["results"] == []


def test_run_all_cpu_topology_exception(mock_package_dir: Path) -> None:
    """Test run_all when CPU topology detection throws an exception."""
    with patch("archpkgtools.pkgops.runner.HAVE_CPU_TOPOLOGY", True), patch(
        "archpkgtools.pkgops.runner.get_cpu_topology"
    ) as mock_cpu_topology, patch(
        "archpkgtools.pkgops.runner.PackageProcessor"
    ) as MockProcessor, patch(
        "os.cpu_count"
    ) as mock_cpu_count:

        # Simulate exception in get_cpu_topology
        mock_cpu_topology.side_effect = Exception("CPU detection failed")
        mock_cpu_count.return_value = 4

        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor
        mock_processor.process_single_package.return_value = {
            "dir": mock_package_dir.name,
            "checked": True,
            "upgraded": False,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
        }

        result = run_all([mock_package_dir])

        assert result["total_processed"] == 1
        # Should fall back to os.cpu_count()
        mock_cpu_count.assert_called()


def test_run_all_no_cpu_topology(mock_package_dir: Path) -> None:
    """Test run_all when CPU topology detection is not available."""
    with patch("archpkgtools.pkgops.runner.HAVE_CPU_TOPOLOGY", False), patch(
        "archpkgtools.pkgops.runner.PackageProcessor"
    ) as MockProcessor, patch(
        "os.cpu_count"
    ) as mock_cpu_count:

        mock_cpu_count.return_value = 2

        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor
        mock_processor.process_single_package.return_value = {
            "dir": mock_package_dir.name,
            "checked": True,
            "upgraded": False,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
        }

        result = run_all([mock_package_dir])

        assert result["total_processed"] == 1
        # Should use os.cpu_count() when HAVE_CPU_TOPOLOGY is False
        mock_cpu_count.assert_called()


def test_run_all_os_cpu_count_none(mock_package_dir: Path) -> None:
    """Test run_all when os.cpu_count() returns None."""
    with patch("archpkgtools.pkgops.runner.HAVE_CPU_TOPOLOGY", False), patch(
        "archpkgtools.pkgops.runner.PackageProcessor"
    ) as MockProcessor, patch(
        "os.cpu_count"
    ) as mock_cpu_count:

        mock_cpu_count.return_value = None  # Can happen on some systems

        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor
        mock_processor.process_single_package.return_value = {
            "dir": mock_package_dir.name,
            "checked": True,
            "upgraded": False,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
        }

        result = run_all([mock_package_dir])

        assert result["total_processed"] == 1
        # Should handle None gracefully and default to 1


def test_run_all_single_directory(mock_package_dir: Path) -> None:
    """Test run_all with a single directory."""
    with patch("archpkgtools.pkgops.runner.PackageProcessor") as MockProcessor, patch(
        "archpkgtools.pkgops.runner.get_cpu_topology"
    ) as mock_cpu_topology, patch(
        "archpkgtools.pkgops.runner.get_optimal_worker_count"
    ) as mock_worker_count:
        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor
        # 4 P-cores, 4 E-cores
        mock_cpu_topology.return_value = ([0, 1, 2, 3], [4, 5, 6, 7])
        mock_worker_count.return_value = 4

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


def test_run_all_explicit_job_count(mock_package_dir: Path) -> None:
    """Test run_all with explicit job count specified."""
    with patch("archpkgtools.pkgops.runner.PackageProcessor") as MockProcessor, patch(
        "archpkgtools.pkgops.runner.get_optimal_worker_count"
    ) as mock_worker_count:
        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor

        mock_processor.process_single_package.return_value = {
            "dir": mock_package_dir.name,
            "checked": True,
            "upgraded": False,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
        }

        # Test with explicit job count - should not call get_optimal_worker_count
        result = run_all([mock_package_dir], jobs=6)

        mock_worker_count.assert_not_called()
        assert result["total_processed"] == 1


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


def test_run_all_filters_hidden_directories(tmp_path: Path) -> None:
    """Test that run_all filters out hidden directories (starting with '.')."""
    # Create visible package directory
    visible_pkg = tmp_path / "visible_package"
    visible_pkg.mkdir()
    (visible_pkg / "PKGBUILD").touch()

    # Create hidden directory that should be filtered out
    hidden_dir = tmp_path / ".hidden_directory"
    hidden_dir.mkdir()
    (hidden_dir / "PKGBUILD").touch()

    # Create non-directory file that should be filtered out
    non_dir_file = tmp_path / "not_a_directory.txt"
    non_dir_file.touch()

    with patch("archpkgtools.pkgops.runner.PackageProcessor") as MockProcessor:
        mock_processor = MagicMock()
        MockProcessor.return_value = mock_processor

        mock_processor.process_single_package.return_value = {
            "dir": "visible_package",
            "checked": True,
            "upgraded": False,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
        }

        result = run_all([visible_pkg, hidden_dir, non_dir_file], jobs=1)

        # Should only process visible package directory
        assert result["total_processed"] == 1
        assert len(result["results"]) == 1
        # Should only be called once for the visible package
        assert mock_processor.process_single_package.call_count == 1


def test_process_single_package_git_repo_but_skip_git(mock_package_dir: Path) -> None:
    """Test process_single_package with git repo but git operations skipped."""
    processor = PackageProcessor(skip_git=True)

    with patch("archpkgtools.pkgops.runner.is_git_repo") as mock_is_git, patch(
        "archpkgtools.pkgops.runner.reset_and_pull"
    ) as mock_reset_pull, patch(
        "archpkgtools.pkgops.runner.pkgctl_version_check"
    ) as mock_version_check:
        mock_is_git.return_value = True
        mock_version_check.return_value = {
            "local_version": "1.0.0",
            "upstream_version": "1.0.0",
            "out_of_date": False,
        }

        result = processor.process_single_package(mock_package_dir)

        # Should not call reset_and_pull when skip_git=True, even if it's a git repo
        mock_reset_pull.assert_not_called()
        assert result["checked"] is True
        assert result["failed"] is False


def test_import_fallback_simulation() -> None:
    """Test the import fallback logic by testing HAVE_CPU_TOPOLOGY=False scenario."""
    # This test simulates what happens when the import fails
    # The actual import fallback logic (lines 29-39) is tested by
    # exercising the dummy functions when HAVE_CPU_TOPOLOGY is False

    from archpkgtools.pkgops.runner import HAVE_CPU_TOPOLOGY

    # If CPU topology is available, we can test the fallback by mocking
    if HAVE_CPU_TOPOLOGY:
        with patch("archpkgtools.pkgops.runner.HAVE_CPU_TOPOLOGY", False):
            # Test that the dummy get_optimal_worker_count function would work
            # This exercises the fallback logic
            from archpkgtools.pkgops.runner import run_all

            with patch(
                "archpkgtools.pkgops.runner.PackageProcessor"
            ) as MockProcessor, patch("os.cpu_count") as mock_cpu_count:
                mock_cpu_count.return_value = 8

                mock_processor = MagicMock()
                MockProcessor.return_value = mock_processor
                mock_processor.process_single_package.return_value = {
                    "dir": "test",
                    "checked": True,
                    "upgraded": False,
                    "failed": False,
                    "error": None,
                    "skipped": False,
                    "skip_reason": None,
                    "local_version": "1.0.0",
                    "upstream_version": "1.0.0",
                }

                # Create a temporary directory for testing
                import tempfile
                from pathlib import Path

                with tempfile.TemporaryDirectory() as tmpdir:
                    test_dir = Path(tmpdir)
                    (test_dir / "PKGBUILD").touch()
                    result = run_all([test_dir])

                    assert result["total_processed"] == 1
                    # Should use os.cpu_count() when HAVE_CPU_TOPOLOGY is False
                    mock_cpu_count.assert_called()
    else:
        # If CPU topology is not available, HAVE_CPU_TOPOLOGY is already False
        # and we're already using the fallback logic
        assert HAVE_CPU_TOPOLOGY is False
