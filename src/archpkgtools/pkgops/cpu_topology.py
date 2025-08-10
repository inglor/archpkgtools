#!/usr/bin/env python3
"""CPU topology detection utilities."""

import logging
import os
import subprocess
from typing import List, Tuple

logger = logging.getLogger("archpkgtools.pkgops.cpu_topology")


def _parse_lscpu_output(
    require_core_column: bool = True,
) -> List[Tuple[int, int, float]]:
    """Parse lscpu output and return list of (cpu, core, maxmhz) tuples."""
    try:
        result = subprocess.run(
            ["lscpu", "--all", "--extended"],
            capture_output=True,
            text=True,
            check=True,
        )
        lines = result.stdout.splitlines()

        # Find header and column indices
        cpu_idx = core_idx = maxmhz_idx = None
        for line in lines:
            if "CPU" in line and "MAXMHZ" in line:
                # Check if CORE column is required and present
                if require_core_column and "CORE" not in line:
                    continue

                header = line.strip().split()
                cpu_idx = header.index("CPU")
                if require_core_column:
                    core_idx = header.index("CORE")
                maxmhz_idx = header.index("MAXMHZ")
                break

        required_indices = [cpu_idx, maxmhz_idx]
        if require_core_column:
            required_indices.append(core_idx)

        if any(idx is None for idx in required_indices):
            logger.warning("lscpu parsing: required columns not found in header")
            return []

        # Parse data lines - now we know all indices are not None
        cpu_data = []
        max_idx = max(idx for idx in required_indices if idx is not None)
        for line in lines:
            parts = line.split()
            if len(parts) <= max_idx:
                continue

            try:
                cpu = int(parts[cpu_idx])  # type: ignore
                core = int(parts[core_idx]) if require_core_column else -1  # type: ignore
                mhz = float(parts[maxmhz_idx])  # type: ignore
                cpu_data.append((cpu, core, mhz))
            except (ValueError, IndexError):
                continue

        return cpu_data

    except Exception as e:
        logger.warning(f"lscpu parsing failed: {e}")
        return []


def _detect_cores_from_lscpu(
    use_hyperthreading: bool = True,
) -> Tuple[List[int], List[int]]:
    """Detect P-cores and E-cores using lscpu data."""
    cpu_data = _parse_lscpu_output(require_core_column=use_hyperthreading)
    if not cpu_data:
        return [], []

    if use_hyperthreading:
        return _analyze_hyperthreading_data(cpu_data)
    else:
        return _analyze_frequency_data(cpu_data)


def _analyze_hyperthreading_data(
    cpu_data: List[Tuple[int, int, float]],
) -> Tuple[List[int], List[int]]:
    """Analyze CPU data using hyperthreading logic."""
    # Group by core id
    core_groups = {}
    for cpu, core, mhz in cpu_data:
        if core not in core_groups:
            core_groups[core] = []
        core_groups[core].append((cpu, mhz))

    p_cores = []
    e_cores = []

    for _core, cpu_list in core_groups.items():
        cpus = [cpu for cpu, mhz in cpu_list]
        if len(cpus) == 2:
            # Hyperthreaded: P-core
            p_cores.extend(cpus)
        elif len(cpus) == 1:
            # Not hyperthreaded: E-core
            e_cores.extend(cpus)

    p_cores.sort()
    e_cores.sort()

    if p_cores or e_cores:
        logger.debug(
            f"lscpu hyperthreading: Detected {len(p_cores)} P-core threads "
            f"(CPUs {p_cores}), {len(e_cores)} E-cores (CPUs {e_cores})"
        )

    return p_cores, e_cores


def _analyze_frequency_data(
    cpu_data: List[Tuple[int, int, float]],
) -> Tuple[List[int], List[int]]:
    """Analyze CPU data using frequency-based grouping."""
    # Group CPUs by frequency
    freq_groups = {}
    for cpu, _core, mhz in cpu_data:
        if mhz not in freq_groups:
            freq_groups[mhz] = []
        freq_groups[mhz].append(cpu)

    # Find the two most common frequencies
    freq_items = sorted(freq_groups.items(), key=lambda x: len(x[1]), reverse=True)

    if len(freq_items) < 2:
        logger.warning(
            "lscpu frequency detection: could not detect distinct P/E core frequencies"
        )
        return [], []

    # Higher frequency = P-cores, lower frequency = E-cores
    freq1, cpus1 = freq_items[0]
    freq2, cpus2 = freq_items[1]

    if freq1 > freq2:
        p_cores, e_cores = sorted(cpus1), sorted(cpus2)
        p_freq, e_freq = freq1, freq2
    else:
        p_cores, e_cores = sorted(cpus2), sorted(cpus1)
        p_freq, e_freq = freq2, freq1

    logger.debug(
        f"lscpu frequency: Detected {len(p_cores)} P-cores at {p_freq}MHz "
        f"(CPUs {p_cores}), {len(e_cores)} E-cores at {e_freq}MHz (CPUs {e_cores})"
    )
    return p_cores, e_cores


def get_optimal_worker_count(
    include_little_cores: bool = False, worker_percent: float = 0.8
) -> int:
    """Get the optimal number of worker threads based on CPU topology.

    Args:
        include_little_cores: Whether to include E-cores in the calculation
        worker_percent: Percentage of cores to use (0.0-1.0, default 0.8 for 80%)
    """
    big_cores, little_cores = get_cpu_topology()

    # Calculate percentage of each core type
    p_core_workers = max(1, int(len(big_cores) * worker_percent))
    e_core_workers = (
        max(1, int(len(little_cores) * worker_percent)) if little_cores else 0
    )

    percent_text = f"{int(worker_percent * 100)}%"

    if include_little_cores and little_cores:
        worker_count = p_core_workers + e_core_workers
        logger.debug(
            f"Using {percent_text} of all cores: {worker_count} workers "
            f"({p_core_workers}/{len(big_cores)} P-cores + "
            f"{e_core_workers}/{len(little_cores)} E-cores)"
        )
    else:
        worker_count = p_core_workers
        logger.debug(
            f"Using {percent_text} of P-cores: {worker_count} workers "
            f"({p_core_workers}/{len(big_cores)} P-cores)"
        )

    return worker_count


def get_cpu_topology() -> Tuple[List[int], List[int]]:
    """Get CPU topology, separating P and E cores using lscpu methods."""
    # 1. Try lscpu-based detection with hyperthreading logic
    p_cores, e_cores = _detect_cores_from_lscpu(use_hyperthreading=True)
    if p_cores or e_cores:
        return p_cores, e_cores

    # 2. Fallback: frequency-based detection from lscpu
    p_cores, e_cores = _detect_cores_from_lscpu(use_hyperthreading=False)
    if p_cores or e_cores:
        return p_cores, e_cores

    # 3. Final fallback: treat all cores as P-cores
    logger.warning("Could not detect P/E cores, treating all cores as P-cores")
    return (list(range(os.cpu_count() or 1)), [])
