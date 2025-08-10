#!/usr/bin/env python3
"""
Coverage enforcement script for archpkgtools

This script runs the test suite with coverage and ensures
the coverage meets the minimum threshold of 90%.
"""

import re
import subprocess
import sys
from pathlib import Path


def main():
    """Main coverage enforcement function."""
    print("🔍 Enforcing coverage requirements...")

    # Get project root
    project_root = Path(__file__).parent.parent

    try:
        # Run tests with coverage using justfile
        print("📊 Running tests with coverage...")
        result = subprocess.run(
            ["just", "test-coverage"],
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode != 0:
            print("❌ Tests failed!")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return 1

        # Parse coverage output - look for the TOTAL line at the end
        coverage_match = re.search(
            r"TOTAL\s+.*?(\d+)%", result.stdout, re.MULTILINE | re.DOTALL
        )
        if not coverage_match:
            print("⚠️  Could not parse coverage percentage from output")
            print("Output:", result.stdout[-500:])  # Last 500 chars
            return 1

        coverage_percent = int(coverage_match.group(1))

        # Check threshold
        threshold = 90
        print(f"📈 Current coverage: {coverage_percent}%")
        print(f"🎯 Required threshold: {threshold}%")

        if coverage_percent < threshold:
            print("❌ COVERAGE REQUIREMENT NOT MET!")
            print(f"   Current: {coverage_percent}%")
            print(f"   Required: {threshold}%")
            print(f"   Shortfall: {threshold - coverage_percent}%")
            print()
            print("🔧 To fix this:")
            print("   1. Add more comprehensive tests")
            print("   2. Test edge cases and error paths")
            print("   3. Run 'just test-coverage' to see what's missing")
            return 1

        print("✅ Coverage requirement satisfied!")
        print(f"   Current: {coverage_percent}% >= {threshold}%")
        return 0

    except FileNotFoundError:
        print("❌ 'just' command not found")
        print("Please ensure 'just' is installed and the justfile exists")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
