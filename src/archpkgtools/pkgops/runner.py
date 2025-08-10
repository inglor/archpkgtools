#!/usr/bin/env python3
"""Main runner for archpkgtools operations."""

import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional

from tqdm import tqdm

# Add explicit imports for CPU topology
try:
    from archpkgtools.pkgops.cpu_topology import (
        get_cpu_topology,
        get_optimal_worker_count,
    )
    HAVE_CPU_TOPOLOGY = True
    logger = logging.getLogger("archpkgtools.pkgops.runner")
    logger.debug("CPU topology module imported successfully at startup")
except ImportError as e:
    HAVE_CPU_TOPOLOGY = False
    logger = logging.getLogger("archpkgtools.pkgops.runner")
    logger.error(f"Failed to import CPU topology module: {e}")
    logger.debug(f"sys.path: {sys.path}")

from .gitops import is_git_repo, reset_and_pull
from .pkgctl import (
    has_nvchecker,
    has_pkgbuild,
    needs_update,
    pkgctl_version_check,
    pkgctl_version_upgrade,
)


def _log_debug_startup() -> None:
    """Log debug information at startup."""
    try:
        import os
        logger.debug("=== Debug Info ===")
        logger.debug(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'not set')}")
        logger.debug(f"Current module: {__name__}")
        logger.debug(f"Logger effective level: {logger.getEffectiveLevel()}")
        logger.debug(f"Root logger level: {logging.getLogger().getEffectiveLevel()}")
        logger.debug("=================")
    except Exception as e:
        logger.error(f"Error in debug logging: {e}")


class PackageProcessor:
    """Process packages with configurable behavior."""

    def __init__(self, skip_git: bool = False):
        """Initialize processor with options.

        Args:
            skip_git: If True, skip all Git operations
        """
        self.skip_git = skip_git

    def process_single_package(self, directory: Path) -> Dict[str, Any]:
        """Process a single package directory."""
        result = {
            "dir": directory.name,
            "checked": False,
            "upgraded": False,
            "failed": False,
            "error": None,
            "skipped": False,
            "skip_reason": None,
            "local_version": None,
            "upstream_version": None,
        }

        try:
            logger.debug(f"Processing {directory.name}")

            # Check if directory has PKGBUILD
            if not has_pkgbuild(directory):
                result["skipped"] = True
                result["skip_reason"] = "No PKGBUILD found"
                return result

            # Reset and pull if it's a git repo (unless skipped)
            if not self.skip_git and is_git_repo(directory):
                if not reset_and_pull(directory):
                    result["failed"] = True
                    result["error"] = "Failed to reset and pull git repository"
                    return result

            # Check if .nvchecker.toml exists
            if not has_nvchecker(directory):
                result["skipped"] = True
                result["skip_reason"] = "No .nvchecker.toml found"
                return result

            # Run pkgctl version check
            version_check_result = pkgctl_version_check(directory)
            if version_check_result is None:
                result["failed"] = True
                result["error"] = "pkgctl version check failed"
                return result

            # Store version information
            result["local_version"] = version_check_result.get("local_version")
            result["upstream_version"] = version_check_result.get("upstream_version")
            result["checked"] = True

            # Check if update is needed
            if needs_update(version_check_result):
                logger.debug(
                    "Package %s needs update: %s → %s",
                    directory.name,
                    result["local_version"],
                    result["upstream_version"]
                )

                # Run pkgctl version upgrade
                if pkgctl_version_upgrade(directory):
                    result["upgraded"] = True
                    logger.debug(f"Successfully upgraded {directory.name}")
                else:
                    result["failed"] = True
                    result["error"] = "pkgctl version upgrade failed"
            else:
                logger.debug(
                    "Package %s is up to date (%s)",
                    directory.name,
                    result["local_version"]
                )

        except Exception as e:
            logger.error(f"Error processing {directory.name}: {e}")
            result["failed"] = True
            result["error"] = str(e)

        return result


def run_all(
    directories: List[Path],
    jobs: Optional[int] = None,
    skip_git: bool = False,
    use_all_cores: bool = True,
    worker_percent: float = 0.8
) -> Dict[str, Any]:
    """Run package operations on all directories with progress bar.

    Args:
        directories: List of directories to process
        jobs: Number of parallel jobs (defaults to number of big cores)
        skip_git: If True, skip all Git operations
        use_all_cores: If True, use both big and little cores. 
                      Default is False (use only big cores).
        worker_percent: Percentage of cores to use (0.0-1.0, default 0.8 for 80%)
    """
    _log_debug_startup()
    logger.info(f"Processing {len(directories)} directories")
    logger.debug("Determining number of worker threads...")

    if jobs is None:
        if HAVE_CPU_TOPOLOGY:
            # First get and log the CPU topology
            logger.debug("Getting CPU topology...")
            try:
                big_cores, little_cores = get_cpu_topology()
                logger.info("CPU Topology:")
                logger.info(f"  Performance cores: {len(big_cores)} threads {big_cores}")
                logger.info(f"  Efficiency cores: {len(little_cores)} cores {little_cores}")

                # Now get the worker count
                logger.debug("Calculating worker count...")
                jobs = get_optimal_worker_count(include_little_cores=use_all_cores, worker_percent=worker_percent)
                percent_text = f"{int(worker_percent * 100)}%"
                logger.info(f"Using {jobs} worker threads ({percent_text} of {'all cores' if use_all_cores else 'P-cores only'})")
            except Exception as e:
                logger.error(f"Failed to determine CPU topology: {e}")
                logger.debug("Stack trace:", exc_info=True)
                # Fallback to using cpu_count
                jobs = os.cpu_count() or 1
                logger.info(f"Falling back to {jobs} workers based on cpu_count()")
        else:
            # CPU topology module not available
            logger.warning("CPU topology detection not available")
            jobs = os.cpu_count() or 1
            logger.info(f"Using {jobs} workers based on cpu_count()")

    processor = PackageProcessor(skip_git=skip_git)

    results: List[Optional[Dict[str, Any]]] = [None] * len(directories)
    checked_count = 0
    upgraded_count = 0
    failed_count = 0
    skipped_count = 0

    # Filter directories that contain packages (have PKGBUILD)
    package_dirs = [d for d in directories if d.is_dir() and not d.name.startswith(".")]

    with ThreadPoolExecutor(max_workers=jobs) as executor:
        future_to_idx = {
            executor.submit(processor.process_single_package, d): i
            for i, d in enumerate(package_dirs)
        }

        with tqdm(
            total=len(package_dirs),
            desc=f"Processing packages [jobs={jobs}]",
            unit="pkg",
        ) as pbar:
            for future in as_completed(future_to_idx):
                idx = future_to_idx[future]
                result = future.result()
                results[idx] = result

                if result["checked"]:
                    checked_count += 1
                if result["upgraded"]:
                    upgraded_count += 1
                if result["failed"]:
                    failed_count += 1
                if result["skipped"]:
                    skipped_count += 1

                pbar.set_postfix(
                    {
                        "checked": checked_count,
                        "upgraded": upgraded_count,
                        "failed": failed_count,
                    }
                )
                pbar.update(1)

    summary = {
        "total_processed": len(package_dirs),
        "checked": checked_count,
        "upgraded": upgraded_count,
        "failed": failed_count,
        "skipped": skipped_count,
        "results": [r for r in results if r is not None],
    }

    return summary
