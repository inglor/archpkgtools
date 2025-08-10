"""Test gitops module."""

import os
import subprocess
from pathlib import Path
from typing import Generator
from unittest.mock import MagicMock, patch

import pytest

from archpkgtools.pkgops.gitops import (
    check_ssh_agent,
    is_git_repo,
    reset_and_pull,
    run_git_command,
)


@pytest.fixture
def mock_directory(tmp_path: Path) -> Path:
    """Create a temporary directory for testing."""
    return tmp_path


@pytest.fixture
def mock_env() -> Generator[os._Environ[str], None, None]:
    """Mock environment variables."""
    with patch.dict(os.environ, {"SSH_AUTH_SOCK": "/tmp/ssh-agent.sock"}):
        yield os.environ


def test_check_ssh_agent_no_sock() -> None:
    """Test check_ssh_agent when SSH_AUTH_SOCK is not set."""
    with patch.dict(os.environ, clear=True):
        assert check_ssh_agent() is False


def test_check_ssh_agent_with_keys(mock_env: os._Environ[str]) -> None:
    """Test check_ssh_agent when SSH agent has keys."""
    with patch("subprocess.run") as mock_run:
        mock_process = MagicMock()
        mock_process.returncode = 0
        mock_process.stdout = "2048 SHA256:xyz... /home/user/.ssh/id_rsa (RSA)"
        mock_run.return_value = mock_process

        assert check_ssh_agent() is True


def test_check_ssh_agent_no_keys(mock_env: os._Environ[str]) -> None:
    """Test check_ssh_agent when SSH agent has no keys."""
    with patch("subprocess.run") as mock_run:
        mock_process = MagicMock()
        mock_process.returncode = 0
        mock_process.stdout = "The agent has no identities"
        mock_run.return_value = mock_process

        assert check_ssh_agent() is False


def test_check_ssh_agent_failure(mock_env: os._Environ[str]) -> None:
    """Test check_ssh_agent when ssh-add command fails."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = Exception("Command failed")
        assert check_ssh_agent() is False


def test_run_git_command_success(
    mock_directory: Path, mock_env: os._Environ[str]
) -> None:
    """Test run_git_command with successful execution."""
    with patch("subprocess.run") as mock_run:
        mock_process = MagicMock()
        mock_process.stdout = "command output"
        mock_run.return_value = mock_process

        success, output = run_git_command(mock_directory, ["status"])
        assert success is True
        assert output == "command output"

        # Verify environment variables were set correctly
        args, kwargs = mock_run.call_args
        assert kwargs["env"]["GIT_SSH_COMMAND"] == (
            "ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new"
        )
        assert kwargs["env"]["GIT_TERMINAL_PROMPT"] == "0"


def test_run_git_command_no_ssh_auth_sock(mock_directory: Path) -> None:
    """Test run_git_command without SSH_AUTH_SOCK."""
    with patch.dict("os.environ", {}, clear=True), patch("subprocess.run") as mock_run:
        mock_process = MagicMock()
        mock_process.stdout = "command output"
        mock_run.return_value = mock_process

        success, output = run_git_command(mock_directory, ["status"])

        assert success is True
        assert output == "command output"

        # Verify GIT_SSH_COMMAND was not set but GIT_TERMINAL_PROMPT was
        args, kwargs = mock_run.call_args
        assert "GIT_SSH_COMMAND" not in kwargs["env"]
        assert kwargs["env"]["GIT_TERMINAL_PROMPT"] == "0"


def test_run_git_command_failure(
    mock_directory: Path, mock_env: os._Environ[str]
) -> None:
    """Test run_git_command with failed execution."""
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = subprocess.CalledProcessError(
            1, ["git", "status"], stderr="error message"
        )

        success, output = run_git_command(mock_directory, ["status"])
        assert success is False
        assert output == "error message"


def test_is_git_repo_true(mock_directory: Path) -> None:
    """Test is_git_repo when .git directory exists."""
    git_dir = mock_directory / ".git"
    git_dir.mkdir()

    assert is_git_repo(mock_directory) is True


def test_is_git_repo_false(mock_directory: Path) -> None:
    """Test is_git_repo when .git directory does not exist."""
    assert is_git_repo(mock_directory) is False


def test_reset_and_pull_not_git_repo(mock_directory: Path) -> None:
    """Test reset_and_pull on a non-git repository."""
    assert reset_and_pull(mock_directory) is False


def test_reset_and_pull_success(
    mock_directory: Path, mock_env: os._Environ[str]
) -> None:
    """Test successful reset_and_pull operation."""
    # Create .git directory
    git_dir = mock_directory / ".git"
    git_dir.mkdir()

    with patch("archpkgtools.pkgops.gitops.check_ssh_agent") as mock_check_ssh:
        mock_check_ssh.return_value = True

        with patch("archpkgtools.pkgops.gitops.run_git_command") as mock_run_git:
            mock_run_git.return_value = (True, "")

            assert reset_and_pull(mock_directory) is True

            # Verify both git commands were called
            assert mock_run_git.call_count == 2
            calls = mock_run_git.call_args_list
            assert calls[0][0][1] == ["reset", "--hard", "HEAD"]
            assert calls[1][0][1] == ["pull"]


def test_reset_and_pull_auth_failure(
    mock_directory: Path, mock_env: os._Environ[str]
) -> None:
    """Test reset_and_pull with authentication failure."""
    # Create .git directory
    git_dir = mock_directory / ".git"
    git_dir.mkdir()

    with patch("archpkgtools.pkgops.gitops.check_ssh_agent") as mock_check_ssh:
        mock_check_ssh.return_value = False

        with patch("archpkgtools.pkgops.gitops.run_git_command") as mock_run_git:
            mock_run_git.side_effect = [
                (True, ""),  # reset succeeds
                (False, "could not read Username"),  # pull fails with auth error
            ]

            assert reset_and_pull(mock_directory) is False
