#!/usr/bin/env python3
"""Main entry point for archpkgtools."""

import argparse
import logging
import os
import sys
import time
from pathlib import Path

from archpkgtools.pkgops.gitops import check_ssh_agent
from archpkgtools.pkgops.runner import run_all
from archpkgtools.pkgops.utils import format_duration, setup_logging


# ANSI color codes for terminal output
class Colors:
    """ANSI color codes for terminal output."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    GRAY = "\033[90m"

    @staticmethod
    def supports_color():
        """Check if the terminal supports color output."""
        return (
            not os.environ.get("NO_COLOR")
            and sys.stdout.isatty()
            and os.environ.get("TERM") not in ["dumb", "unknown"]
        )


def format_with_color(text: str, color: str, use_colors: bool) -> str:
    """Format text with color if colors are enabled."""
    return f"{color}{text}{Colors.RESET}" if use_colors else text


def print_package_results(
    summary: dict, use_colors: bool, verbose: bool, logger
) -> None:
    """Print detailed package results."""
    # Group packages by status
    skipped_packages = []
    failed_packages = []
    upgraded_packages = []

    for result in summary["results"]:
        if result["skipped"]:
            skipped_packages.append(
                (result["dir"], result.get("skip_reason", "Unknown reason"))
            )
        elif result["failed"]:
            failed_packages.append(
                (result["dir"], result.get("error", "Unknown error"))
            )
        elif result["upgraded"]:
            upgraded_packages.append(result["dir"])

    # Print detailed summary with colors
    if upgraded_packages:
        header = format_with_color(
            "Upgraded packages:",
            f"{Colors.GREEN}{Colors.BOLD}",
            use_colors,
        )
        logger.info(header)

        for pkg in sorted(upgraded_packages):
            # Find version information
            package_result = next(
                (r for r in summary["results"] if r["dir"] == pkg), None
            )
            version_info = ""
            if (
                package_result
                and package_result.get("local_version")
                and package_result.get("upstream_version")
            ):
                local_ver = package_result["local_version"]
                upstream_ver = package_result["upstream_version"]
                if use_colors:
                    version_info = (
                        f" ({local_ver} → {Colors.GREEN}{upstream_ver}{Colors.RESET})"
                    )
                else:
                    version_info = f" ({local_ver} → {upstream_ver})"

            checkmark = format_with_color("✓", Colors.GREEN, use_colors)
            logger.info(f"  {checkmark} {pkg}{version_info}")

    if failed_packages:
        header = format_with_color(
            "Failed packages:",
            f"{Colors.RED}{Colors.BOLD}",
            use_colors,
        )
        logger.warning(header)

        for pkg, reason in sorted(failed_packages):
            x_mark = format_with_color("✗", Colors.RED, use_colors)
            pkg_name = format_with_color(pkg, Colors.BOLD, use_colors)
            logger.warning(f"  {x_mark} {pkg_name}: {reason}")

    if skipped_packages and verbose:
        header = format_with_color(
            "Skipped packages:",
            f"{Colors.YELLOW}{Colors.BOLD}",
            use_colors,
        )
        logger.info(header)

        for pkg, reason in sorted(skipped_packages):
            bullet = format_with_color("•", Colors.YELLOW, use_colors)
            reason_text = format_with_color(reason, Colors.GRAY, use_colors)
            logger.info(f"  {bullet} {pkg}: {reason_text}")


def main():
    """Main entry point for archpkgtools."""
    parser = argparse.ArgumentParser(
        description="Check and upgrade Arch Linux packages using pkgctl"
    )
    parser.add_argument(
        "directories",
        nargs="*",
        default=["."],
        help="Directories to scan for packages (default: current directory)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=None,
        help="Number of parallel jobs (default: auto-detect optimal)",
    )
    parser.add_argument(
        "--no-git",
        action="store_true",
        help="Skip Git operations (reset and pull)",
    )
    parser.add_argument(
        "--ssh-add",
        action="store_true",
        help=(
            "Run ssh-add before performing Git operations "
            "(prompts for key password once)"
        ),
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable colored output",
    )
    parser.add_argument(
        "--worker-percent",
        type=float,
        default=0.8,
        help=(
            "Percentage of CPU cores to use for workers "
            "(0.0-1.0, default: 0.8 for 80%%)"
        ),
    )

    args = parser.parse_args()
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)

    # Validate worker_percent
    if not 0.0 <= args.worker_percent <= 1.0:
        logger.error("Worker percent must be between 0.0 and 1.0")
        sys.exit(1)

    # Set up colored output
    use_colors = Colors.supports_color() and not args.no_color

    # Check if SSH agent has keys loaded
    if not args.no_git and not check_ssh_agent():
        if args.ssh_add:
            logger.info("Running ssh-add to add keys to SSH agent")
            os.system("ssh-add")
        else:
            logger.warning(
                "SSH agent has no keys loaded. Git operations requiring "
                "authentication may fail. Use --ssh-add to add keys or "
                "--no-git to skip Git operations."
            )

    # Convert directory paths to absolute Path objects
    directories = [Path(dir_path).absolute() for dir_path in args.directories]

    # Validate directories
    valid_directories = []
    for directory in directories:
        if not directory.exists():
            logger.error(f"Directory does not exist: {directory}")
            continue
        if not directory.is_dir():
            logger.error(f"Not a directory: {directory}")
            continue
        valid_directories.append(directory)

    if not valid_directories:
        logger.error("No valid directories provided")
        sys.exit(1)

    # Get all subdirectories for processing
    all_directories = []
    for directory in valid_directories:
        all_directories.extend([d for d in directory.iterdir() if d.is_dir()])

    if not all_directories:
        logger.error("No subdirectories found")
        sys.exit(1)

    logger.info(f"Found {len(all_directories)} directories to process")

    # Process all directories
    start_time = time.time()
    summary = run_all(
        all_directories,
        jobs=args.jobs,
        skip_git=args.no_git,
        worker_percent=args.worker_percent,
    )
    elapsed_time = time.time() - start_time

    # Print summary
    processed_msg = (
        f"Processed {summary['total_processed']} directories "
        f"in {format_duration(elapsed_time)}"
    )
    logger.info(processed_msg)

    # Print summary with colors
    checked_text = format_with_color(str(summary["checked"]), Colors.BLUE, use_colors)
    upgraded_text = format_with_color(
        str(summary["upgraded"]), Colors.GREEN, use_colors
    )
    failed_text = format_with_color(str(summary["failed"]), Colors.RED, use_colors)
    skipped_text = format_with_color(str(summary["skipped"]), Colors.YELLOW, use_colors)

    status_msg = (
        f"Checked: {checked_text}, Upgraded: {upgraded_text}, "
        f"Failed: {failed_text}, Skipped: {skipped_text}"
    )
    logger.info(status_msg)

    # Group packages by status
    skipped_packages = []
    failed_packages = []
    upgraded_packages = []

    for result in summary["results"]:
        if result["skipped"]:
            skipped_packages.append(
                (result["dir"], result.get("skip_reason", "Unknown reason"))
            )
        elif result["failed"]:
            failed_packages.append(
                (result["dir"], result.get("error", "Unknown error"))
            )
        elif result["upgraded"]:
            upgraded_packages.append(result["dir"])

    # Print detailed summary with colors
    if upgraded_packages:
        header = format_with_color(
            "Upgraded packages:", f"{Colors.GREEN}{Colors.BOLD}", use_colors
        )
        logger.info(header)

        for pkg in sorted(upgraded_packages):
            # Find version information
            package_result = next(
                (r for r in summary["results"] if r["dir"] == pkg), None
            )
            version_info = ""
            if (
                package_result
                and package_result.get("local_version")
                and package_result.get("upstream_version")
            ):
                local_ver = package_result["local_version"]
                upstream_ver = package_result["upstream_version"]
                if use_colors:
                    version_info = (
                        f" ({local_ver} → {Colors.GREEN}{upstream_ver}{Colors.RESET})"
                    )
                else:
                    version_info = f" ({local_ver} → {upstream_ver})"

            checkmark = format_with_color("✓", Colors.GREEN, use_colors)
            logger.info(f"  {checkmark} {pkg}{version_info}")

    if failed_packages:
        header = format_with_color(
            "Failed packages:", f"{Colors.RED}{Colors.BOLD}", use_colors
        )
        logger.warning(header)

        for pkg, reason in sorted(failed_packages):
            x_mark = format_with_color("✗", Colors.RED, use_colors)
            pkg_name = format_with_color(pkg, Colors.BOLD, use_colors)
            logger.warning(f"  {x_mark} {pkg_name}: {reason}")

    if skipped_packages and args.verbose:
        header = format_with_color(
            "Skipped packages:", f"{Colors.YELLOW}{Colors.BOLD}", use_colors
        )
        logger.info(header)

        for pkg, reason in sorted(skipped_packages):
            bullet = format_with_color("•", Colors.YELLOW, use_colors)
            reason_text = format_with_color(reason, Colors.GRAY, use_colors)
            logger.info(f"  {bullet} {pkg}: {reason_text}")

    # Return exit code based on failures
    return 1 if summary["failed"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
