#!/usr/bin/env python3
"""Logging and utility functions for archpkgtools."""

import logging
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Optional


def setup_logging(verbose: bool = False) -> None:
    """Set up logging configuration."""
    # Clear any existing handlers to avoid duplicate logging
    root = logging.getLogger()
    if root.handlers:
        for handler in root.handlers:
            root.removeHandler(handler)

    level = logging.DEBUG if verbose else logging.INFO

    # Configure the root logger
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )

    # Configure our package loggers
    for module in ["runner", "cpu_topology", "utils", "pkgctl", "gitops", "cleanup"]:
        logger_name = f"archpkgtools.pkgops.{module}"
        module_logger = logging.getLogger(logger_name)
        module_logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    # (Removed unconditional DEBUG set for cpu_topology and runner loggers)

    # Log the logging setup itself
    logger = logging.getLogger("archpkgtools.pkgops.utils")
    logger.debug("Logging setup complete")
    logger.debug(f"Root logger level: {logging.getLogger().getEffectiveLevel()}")
    logger.debug(f"Verbose mode: {verbose}")


def find_pkgbuild(directory: Path) -> Optional[Path]:
    """Find PKGBUILD file in directory."""
    pkgbuild = directory / "PKGBUILD"
    return pkgbuild if pkgbuild.exists() else None


def is_git_repo(directory: Path) -> bool:
    """Check if directory is a git repository."""
    return (directory / ".git").exists()


def format_duration(seconds: float) -> str:
    """Format duration in human-readable format."""
    if seconds < 1:
        ms = Decimal(str(seconds * 1000)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        return f"{int(ms)}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    else:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}m {remaining_seconds:.1f}s"
