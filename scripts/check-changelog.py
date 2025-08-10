#!/usr/bin/env python3
"""
CHANGELOG.md validation script for pre-commit hooks.

This script checks if CHANGELOG.md has been updated when Python files are modified.
"""

import subprocess
import sys


def check_changelog():
    """Check if CHANGELOG.md is staged when Python files are modified."""
    print("📝 Checking CHANGELOG.md status...")

    try:
        # Get staged files
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            capture_output=True,
            text=True,
            check=True,
        )

        staged_files = [
            f.strip() for f in result.stdout.strip().split("\n") if f.strip()
        ]

        # Check for Python file changes
        py_changes = any(f.endswith(".py") for f in staged_files)
        changelog_staged = "CHANGELOG.md" in staged_files

        if py_changes and not changelog_staged:
            print("❌ Code changes detected but CHANGELOG.md not staged")
            print("Please update CHANGELOG.md to document your changes")
            return False

        if changelog_staged:
            print("✅ CHANGELOG.md is included in this commit")
        else:
            print("i  No Python changes detected, CHANGELOG.md check skipped")

        return True

    except subprocess.CalledProcessError as e:
        print(f"❌ Git command failed: {e}")
        return False
    except Exception as e:
        print(f"❌ CHANGELOG check failed: {e}")
        return False


if __name__ == "__main__":
    success = check_changelog()
    sys.exit(0 if success else 1)
