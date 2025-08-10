#!/usr/bin/env python3
"""Package control operations using pkgctl for archpkgtools."""

import json
import logging
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


def run_command(command: "list[str]", cwd: Path) -> "tuple[bool, str]":
    """Run a shell command and return success status and output."""
    try:
        result = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, check=True
        )
        return True, result.stdout.strip()
    except subprocess.CalledProcessError as e:
        logger.error(f"Command failed: {' '.join(command)}: {e.stderr}")
        return False, e.stderr.strip()


def has_nvchecker(directory: Path) -> bool:
    """Check if directory has .nvchecker.toml file."""
    return (directory / ".nvchecker.toml").exists()


def has_pkgbuild(directory: Path) -> bool:
    """Check if directory has PKGBUILD file."""
    return (directory / "PKGBUILD").exists()


def pkgctl_version_check(directory: Path) -> Optional[Dict[str, Any]]:
    """Run pkgctl version check --json and return parsed result."""
    if not has_nvchecker(directory):
        return None

    success, output = run_command(["pkgctl", "version", "check", "--json"], directory)
    if not success:
        logger.error(f"pkgctl version check failed in {directory}")
        return None

    try:
        result = json.loads(output)
        # The output is a list with at least one item for the package
        if isinstance(result, list) and len(result) > 0:
            return result[0]  # Return the first package entry
        return result if isinstance(result, dict) else None
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse pkgctl output in {directory}: {e}")
        return None


def pkgctl_version_upgrade(directory: Path) -> bool:
    """Run pkgctl version upgrade."""
    success, output = run_command(["pkgctl", "version", "upgrade"], directory)
    if success:
        logger.debug(f"Successfully upgraded package in {directory}")
    else:
        logger.error(f"Failed to upgrade package in {directory}: {output}")
    return success


def needs_update(version_check_result: Optional[Dict[str, Any]]) -> bool:
    """Check if package needs update based on pkgctl version check result."""
    if not version_check_result or not isinstance(version_check_result, dict):
        return False

    # First check for the 'out_of_date' field which is the correct indicator
    # from pkgctl version check --json output
    if "out_of_date" in version_check_result:
        return version_check_result.get("out_of_date", False)

    # Alternative methods as fallbacks
    if "outdated" in version_check_result:
        return version_check_result.get("outdated", False)

    if "status" in version_check_result:
        return version_check_result.get("status") == "outdated"

    # Compare versions if available
    local_version = version_check_result.get("local_version")
    upstream_version = version_check_result.get("upstream_version")
    if local_version and upstream_version:
        return local_version != upstream_version

    # Legacy fallback
    current = version_check_result.get("current_version")
    latest = version_check_result.get("latest_version")
    if current and latest:
        return current != latest

    return False
