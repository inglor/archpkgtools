#!/usr/bin/env python3
"""Cleanup utilities for archpkgtools."""

import logging
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


def clean_build_artifacts(directory: Path) -> bool:
    """Clean build artifacts from package directory."""
    artifacts = [
        "src/",
        "pkg/",
        "*.pkg.tar.*",
        "*.log",
    ]

    cleaned = []

    try:
        for pattern in artifacts:
            if pattern.endswith("/"):
                # Directory
                artifact_path = directory / pattern.rstrip("/")
                if artifact_path.exists() and artifact_path.is_dir():
                    shutil.rmtree(artifact_path)
                    cleaned.append(str(artifact_path))
            else:
                # File pattern
                for file in directory.glob(pattern):
                    if file.is_file():
                        file.unlink()
                        cleaned.append(str(file))

        if cleaned:
            logger.info(f"Cleaned {len(cleaned)} artifacts from {directory.name}")

        return True

    except Exception as e:
        logger.error(f"Failed to clean artifacts in {directory.name}: {e}")
        return False
