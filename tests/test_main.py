"""Tests for main.py module."""

import os
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from archpkgtools.main import (
    Colors,
    format_with_color,
    handle_ssh_setup,
    main,
    parse_arguments,
    print_package_results,
    print_summary_stats,
    validate_and_prepare_directories,
)


class TestColors:
    """Test Colors class functionality."""

    def test_supports_color_with_color(self):
        """Test color support detection when colors are supported."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("sys.stdout.isatty", return_value=True):
                assert Colors.supports_color() is True

    def test_supports_color_no_color_env(self):
        """Test color support detection when NO_COLOR is set."""
        with patch.dict(os.environ, {"NO_COLOR": "1"}):
            with patch("sys.stdout.isatty", return_value=True):
                assert Colors.supports_color() is False

    def test_supports_color_not_tty(self):
        """Test color support detection when not a TTY."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("sys.stdout.isatty", return_value=False):
                assert Colors.supports_color() is False

    def test_supports_color_dumb_terminal(self):
        """Test color support detection with dumb terminal."""
        with patch.dict(os.environ, {"TERM": "dumb"}):
            with patch("sys.stdout.isatty", return_value=True):
                assert Colors.supports_color() is False

    def test_supports_color_unknown_terminal(self):
        """Test color support detection with unknown terminal."""
        with patch.dict(os.environ, {"TERM": "unknown"}):
            with patch("sys.stdout.isatty", return_value=True):
                assert Colors.supports_color() is False


class TestFormatWithColor:
    """Test format_with_color function."""

    def test_format_with_color_enabled(self):
        """Test formatting with colors enabled."""
        result = format_with_color("test", Colors.RED, True)
        expected = f"{Colors.RED}test{Colors.RESET}"
        assert result == expected

    def test_format_with_color_disabled(self):
        """Test formatting with colors disabled."""
        result = format_with_color("test", Colors.RED, False)
        assert result == "test"


class TestParseArguments:
    """Test argument parsing."""

    def test_parse_arguments_defaults(self):
        """Test parsing with default arguments."""
        with patch("sys.argv", ["archpkgtools"]):
            args = parse_arguments()
            assert args.directories == ["."]
            assert args.verbose is False
            assert args.jobs is None
            assert args.no_git is False
            assert args.ssh_add is False
            assert args.no_color is False
            assert args.worker_percent == 0.8

    def test_parse_arguments_custom(self):
        """Test parsing with custom arguments."""
        with patch(
            "sys.argv",
            [
                "archpkgtools",
                "dir1",
                "dir2",
                "-v",
                "-j",
                "4",
                "--no-git",
                "--ssh-add",
                "--no-color",
                "--worker-percent",
                "0.5",
            ],
        ):
            args = parse_arguments()
            assert args.directories == ["dir1", "dir2"]
            assert args.verbose is True
            assert args.jobs == 4
            assert args.no_git is True
            assert args.ssh_add is True
            assert args.no_color is True
            assert args.worker_percent == 0.5


class TestValidateAndPrepareDirectories:
    """Test directory validation and preparation."""

    def test_validate_and_prepare_directories_success(self):
        """Test successful directory validation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test directories
            test_dir = Path(tmpdir) / "test_parent"
            test_dir.mkdir()
            subdir1 = test_dir / "subdir1"
            subdir1.mkdir()
            subdir2 = test_dir / "subdir2"
            subdir2.mkdir()

            result = validate_and_prepare_directories([str(test_dir)])
            assert len(result) == 2
            assert subdir1 in result
            assert subdir2 in result

    def test_validate_and_prepare_directories_nonexistent(self):
        """Test validation with non-existent directory."""
        with patch("logging.getLogger") as mock_logger:
            mock_log = Mock()
            mock_logger.return_value = mock_log

            with pytest.raises(SystemExit):
                validate_and_prepare_directories(["/nonexistent/path"])

            mock_log.error.assert_called()

    def test_validate_and_prepare_directories_not_dir(self):
        """Test validation with file instead of directory."""
        with tempfile.NamedTemporaryFile() as tmpfile:
            with patch("logging.getLogger") as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log

                with pytest.raises(SystemExit):
                    validate_and_prepare_directories([tmpfile.name])

                mock_log.error.assert_called()

    def test_validate_and_prepare_directories_no_subdirs(self):
        """Test validation with directory containing no subdirectories."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("logging.getLogger") as mock_logger:
                mock_log = Mock()
                mock_logger.return_value = mock_log

                with pytest.raises(SystemExit):
                    validate_and_prepare_directories([tmpdir])

                mock_log.error.assert_called_with("No subdirectories found")


class TestHandleSshSetup:
    """Test SSH setup handling."""

    @patch("archpkgtools.main.check_ssh_agent")
    def test_handle_ssh_setup_no_git(self, mock_check_ssh):
        """Test SSH setup when git operations are disabled."""
        handle_ssh_setup(no_git=True, ssh_add=False)
        mock_check_ssh.assert_not_called()

    @patch("archpkgtools.main.check_ssh_agent")
    @patch("os.system")
    @patch("logging.getLogger")
    def test_handle_ssh_setup_ssh_add(self, mock_logger, mock_system, mock_check_ssh):
        """Test SSH setup with ssh-add option."""
        mock_check_ssh.return_value = False
        mock_log = Mock()
        mock_logger.return_value = mock_log

        handle_ssh_setup(no_git=False, ssh_add=True)

        mock_check_ssh.assert_called_once()
        mock_system.assert_called_once_with("ssh-add")
        mock_log.info.assert_called_with("Running ssh-add to add keys to SSH agent")

    @patch("archpkgtools.main.check_ssh_agent")
    @patch("logging.getLogger")
    def test_handle_ssh_setup_no_keys_warning(self, mock_logger, mock_check_ssh):
        """Test SSH setup warning when no keys are loaded."""
        mock_check_ssh.return_value = False
        mock_log = Mock()
        mock_logger.return_value = mock_log

        handle_ssh_setup(no_git=False, ssh_add=False)

        mock_check_ssh.assert_called_once()
        mock_log.warning.assert_called()


class TestPrintSummaryStats:
    """Test summary statistics printing."""

    @patch("logging.getLogger")
    def test_print_summary_stats(self, mock_logger):
        """Test printing summary statistics."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {
            "total_processed": 10,
            "checked": 8,
            "upgraded": 3,
            "failed": 1,
            "skipped": 4,
        }

        print_summary_stats(summary, use_colors=False, elapsed_time=5.5)

        # Check that info was called with expected messages
        assert mock_log.info.call_count == 2
        calls = [call[0][0] for call in mock_log.info.call_args_list]
        assert "Processed 10 directories in 5.5s" in calls[0]
        assert "Checked: 8, Upgraded: 3, Failed: 1, Skipped: 4" in calls[1]


class TestPrintPackageResults:
    """Test package results printing."""

    @patch("logging.getLogger")
    def test_print_package_results_empty(self, mock_logger):
        """Test printing empty package results."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {"results": []}

        print_package_results(summary, use_colors=False, verbose=False, logger=mock_log)

        # Should not log anything for empty results
        mock_log.info.assert_not_called()
        mock_log.warning.assert_not_called()

    @patch("logging.getLogger")
    def test_print_package_results_upgraded(self, mock_logger):
        """Test printing upgraded package results."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {
            "results": [
                {
                    "dir": "package1",
                    "skipped": False,
                    "failed": False,
                    "upgraded": True,
                    "local_version": "1.0.0",
                    "upstream_version": "1.1.0",
                },
                {
                    "dir": "package2",
                    "skipped": False,
                    "failed": False,
                    "upgraded": True,
                },
            ]
        }

        print_package_results(summary, use_colors=False, verbose=False, logger=mock_log)

        # Should log upgraded packages
        assert mock_log.info.call_count >= 2
        calls = [call[0][0] for call in mock_log.info.call_args_list]
        assert "Upgraded packages:" in calls[0]

    @patch("logging.getLogger")
    def test_print_package_results_upgraded_no_colors(self, mock_logger):
        """Test printing upgraded package results without colors."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {
            "results": [
                {
                    "dir": "package1",
                    "skipped": False,
                    "failed": False,
                    "upgraded": True,
                    "local_version": "1.0.0",
                    "upstream_version": "1.1.0",
                },
            ]
        }

        print_package_results(summary, use_colors=False, verbose=False, logger=mock_log)

        # Should log upgraded packages with version info but no colors
        mock_log.info.assert_called()
        calls = [call[0][0] for call in mock_log.info.call_args_list]

        # First call should be the header
        assert "Upgraded packages:" in calls[0]
        # Second call should contain the package with version info
        package_line = calls[1]
        assert "package1" in package_line
        assert "1.0.0 → 1.1.0" in package_line
        # Ensure no ANSI color codes are present
        assert Colors.GREEN not in package_line
        assert Colors.RESET not in package_line

    @patch("logging.getLogger")
    def test_print_package_results_failed(self, mock_logger):
        """Test printing failed package results."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {
            "results": [
                {
                    "dir": "package1",
                    "skipped": False,
                    "failed": True,
                    "upgraded": False,
                    "error": "Build failed",
                },
            ]
        }

        print_package_results(summary, use_colors=False, verbose=False, logger=mock_log)

        # Should log failed packages
        mock_log.warning.assert_called()

    @patch("logging.getLogger")
    def test_print_package_results_skipped_verbose(self, mock_logger):
        """Test printing skipped package results in verbose mode."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {
            "results": [
                {
                    "dir": "package1",
                    "skipped": True,
                    "failed": False,
                    "upgraded": False,
                    "skip_reason": "No PKGBUILD found",
                },
            ]
        }

        print_package_results(summary, use_colors=False, verbose=True, logger=mock_log)

        # Should log skipped packages in verbose mode
        calls = [call[0][0] for call in mock_log.info.call_args_list]
        assert any("Skipped packages:" in call for call in calls)

    @patch("logging.getLogger")
    def test_print_package_results_skipped_non_verbose(self, mock_logger):
        """Test printing skipped package results in non-verbose mode (silent)."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        summary = {
            "results": [
                {
                    "dir": "package1",
                    "skipped": True,
                    "failed": False,
                    "upgraded": False,
                    "skip_reason": "No PKGBUILD found",
                },
            ]
        }

        print_package_results(summary, use_colors=False, verbose=False, logger=mock_log)

        # Should NOT log skipped packages in non-verbose mode
        # No calls to info should be made since no upgraded/failed packages
        mock_log.info.assert_not_called()
        mock_log.warning.assert_not_called()


class TestMain:
    """Test main function."""

    @patch("archpkgtools.main.run_all")
    @patch("archpkgtools.main.validate_and_prepare_directories")
    @patch("archpkgtools.main.handle_ssh_setup")
    @patch("archpkgtools.main.setup_logging")
    @patch("archpkgtools.main.parse_arguments")
    def test_main_success(
        self,
        mock_parse_args,
        mock_setup_logging,
        mock_handle_ssh,
        mock_validate_dirs,
        mock_run_all,
    ):
        """Test successful main execution."""
        # Mock arguments
        mock_args = Mock()
        mock_args.verbose = False
        mock_args.worker_percent = 0.8
        mock_args.no_color = False
        mock_args.no_git = False
        mock_args.ssh_add = False
        mock_args.directories = ["."]
        mock_args.jobs = None
        mock_parse_args.return_value = mock_args

        # Mock directory validation
        mock_validate_dirs.return_value = [Path("/test/dir1"), Path("/test/dir2")]

        # Mock run_all result
        mock_summary = {
            "total_processed": 2,
            "checked": 2,
            "upgraded": 1,
            "failed": 0,
            "skipped": 0,
            "results": [],
        }
        mock_run_all.return_value = mock_summary

        with patch("archpkgtools.main.Colors.supports_color", return_value=True):
            result = main()

        assert result == 0
        mock_setup_logging.assert_called_once_with(False)
        mock_handle_ssh.assert_called_once()
        mock_validate_dirs.assert_called_once()
        mock_run_all.assert_called_once()

    @patch("archpkgtools.main.parse_arguments")
    @patch("archpkgtools.main.setup_logging")
    @patch("logging.getLogger")
    def test_main_invalid_worker_percent(
        self, mock_logger, mock_setup_logging, mock_parse_args
    ):
        """Test main with invalid worker percent."""
        mock_log = Mock()
        mock_logger.return_value = mock_log

        mock_args = Mock()
        mock_args.verbose = False
        mock_args.worker_percent = 1.5  # Invalid value > 1.0
        mock_parse_args.return_value = mock_args

        with pytest.raises(SystemExit):
            main()

        mock_log.error.assert_called_with("Worker percent must be between 0.0 and 1.0")

    @patch("archpkgtools.main.run_all")
    @patch("archpkgtools.main.validate_and_prepare_directories")
    @patch("archpkgtools.main.handle_ssh_setup")
    @patch("archpkgtools.main.setup_logging")
    @patch("archpkgtools.main.parse_arguments")
    def test_main_with_failures(
        self,
        mock_parse_args,
        mock_setup_logging,
        mock_handle_ssh,
        mock_validate_dirs,
        mock_run_all,
    ):
        """Test main execution with failures."""
        # Mock arguments
        mock_args = Mock()
        mock_args.verbose = False
        mock_args.worker_percent = 0.8
        mock_args.no_color = False
        mock_args.no_git = False
        mock_args.ssh_add = False
        mock_args.directories = ["."]
        mock_args.jobs = None
        mock_parse_args.return_value = mock_args

        # Mock directory validation
        mock_validate_dirs.return_value = [Path("/test/dir1")]

        # Mock run_all result with failures
        mock_summary = {
            "total_processed": 1,
            "checked": 1,
            "upgraded": 0,
            "failed": 1,
            "skipped": 0,
            "results": [],
        }
        mock_run_all.return_value = mock_summary

        with patch("archpkgtools.main.Colors.supports_color", return_value=False):
            result = main()

        assert result == 1  # Should return 1 when there are failures
