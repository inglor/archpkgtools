#!/usr/bin/env python3
"""Git operations for archpkgtools."""

import logging
import os
import subprocess
from pathlib import Path
from typing import Tuple

logger = logging.getLogger(__name__)


def check_ssh_agent() -> bool:
    """Check if SSH agent is running and has keys loaded."""
    ssh_auth_sock = os.environ.get("SSH_AUTH_SOCK")
    if not ssh_auth_sock:
        logger.warning("SSH_AUTH_SOCK not set, SSH agent might not be running")
        return False

    try:
        result = subprocess.run(
            ["ssh-add", "-l"], capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            logger.warning("SSH agent is not running or has no keys loaded")
            return False
        if "The agent has no identities" in result.stdout:
            logger.warning("SSH agent has no keys loaded")
            return False
        return True
    except Exception as e:
        logger.warning(f"Failed to check SSH agent: {e}")
        return False


def run_git_command(directory: Path, command: "list[str]") -> Tuple[bool, str]:
    """Run a git command in the specified directory."""
    try:
        # Create environment with GIT_SSH_COMMAND to avoid password prompts
        env = os.environ.copy()

        # Use GIT_SSH_COMMAND to avoid password prompts if SSH_AUTH_SOCK is available
        if "SSH_AUTH_SOCK" in env:
            env["GIT_SSH_COMMAND"] = (
                "ssh -o BatchMode=yes -o StrictHostKeyChecking=accept-new"
            )

        # Add GIT_TERMINAL_PROMPT=0 to prevent git from prompting for credentials
        env["GIT_TERMINAL_PROMPT"] = "0"

        result = subprocess.run(
            ["git", *command],
            cwd=directory,
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return True, result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"Git command failed in {directory}: {e.stderr}")
        return False, e.stderr.strip()


def is_git_repo(directory: Path) -> bool:
    """Check if directory is a git repository."""
    return (directory / ".git").exists()


def reset_and_pull(directory: Path) -> bool:
    """Revert local changes and pull from upstream."""
    if not is_git_repo(directory):
        logger.warning(f"{directory} is not a git repository")
        return False

    logger.debug(f"Resetting and pulling {directory.name}")

    # Check SSH agent before doing git operations
    ssh_agent_available = check_ssh_agent()
    if not ssh_agent_available:
        logger.warning(
            "SSH agent not available or no keys loaded. "
            "Git operations requiring authentication may fail."
        )

    # Reset any local changes
    success, _ = run_git_command(directory, ["reset", "--hard", "HEAD"])
    if not success:
        return False

    # Pull from upstream
    success, output = run_git_command(directory, ["pull"])
    if not success and "could not read Username" in output:
        logger.error(
            f"Authentication failed for {directory.name}. "
            "Make sure SSH agent is running with your keys loaded."
        )

    return success
