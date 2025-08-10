#!/usr/bin/env python3
"""Tests for cpu_topology module."""

import subprocess
from unittest.mock import Mock, patch

import pytest

from archpkgtools.pkgops.cpu_topology import (
    _analyze_frequency_data,
    _analyze_hyperthreading_data,
    _detect_cores_from_lscpu,
    _parse_lscpu_output,
    get_cpu_topology,
    get_optimal_worker_count,
)


@pytest.fixture
def mock_lscpu_hybrid():
    """Mock lscpu output for a hybrid CPU with P-cores and E-cores."""
    return """CPU NODE SOCKET CORE L1d:L1i:L2:L3 ONLINE    MAXMHZ    MINMHZ      MHZ
  0    0      0    0 0:0:0:0          yes 3700.0000  400.0000  400.000
  1    0      0    0 0:0:0:0          yes 3700.0000  400.0000  400.000
  2    0      0    1 4:4:1:0          yes 3700.0000  400.0000  400.000
  3    0      0    1 4:4:1:0          yes 3700.0000  400.0000  400.000
  4    0      0    2 8:8:2:0          yes 3700.0000  400.0000  400.000
  5    0      0    2 8:8:2:0          yes 3700.0000  400.0000  400.000
  6    0      0    3 12:12:3:0        yes 3700.0000  400.0000  400.000
  7    0      0    3 12:12:3:0        yes 3700.0000  400.0000  400.000
  8    0      0    4 16:16:4:0        yes 2800.0000  400.0000  400.000
  9    0      0    5 17:17:4:0        yes 2800.0000  400.0000  400.000
 10    0      0    6 18:18:4:0        yes 2800.0000  400.0000  400.000
 11    0      0    7 19:19:4:0        yes 2800.0000  400.0000  400.000"""


@pytest.fixture
def mock_lscpu_no_core():
    """Mock lscpu output without CORE column."""
    return """CPU NODE SOCKET L1d:L1i:L2:L3 ONLINE    MAXMHZ    MINMHZ      MHZ
  0    0      0 0:0:0:0          yes 3700.0000  400.0000  400.000
  1    0      0 0:0:0:0          yes 3700.0000  400.0000  400.000
  2    0      0 4:4:1:0          yes 2800.0000  400.0000  400.000
  3    0      0 4:4:1:0          yes 2800.0000  400.0000  400.000"""


@pytest.fixture
def mock_lscpu_uniform():
    """Mock lscpu output for a uniform CPU (all same frequency)."""
    return """CPU NODE SOCKET CORE L1d:L1i:L2:L3 ONLINE    MAXMHZ    MINMHZ      MHZ
  0    0      0    0 0:0:0:0          yes 3000.0000  1000.0000  1000.000
  1    0      0    1 1:1:1:0          yes 3000.0000  1000.0000  1000.000
  2    0      0    2 2:2:2:0          yes 3000.0000  1000.0000  1000.000
  3    0      0    3 3:3:3:0          yes 3000.0000  1000.0000  1000.000"""


class TestParseLscpuOutput:
    """Test lscpu output parsing."""

    def test_parse_lscpu_hybrid_with_core(self, mock_lscpu_hybrid):
        """Test parsing hybrid CPU output with CORE column."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout=mock_lscpu_hybrid, returncode=0)
            result = _parse_lscpu_output(require_core_column=True)

        # Should return (cpu, core, maxmhz) tuples
        assert len(result) == 12
        assert result[0] == (0, 0, 3700.0)
        assert result[1] == (1, 0, 3700.0)  # Same core as CPU 0
        assert result[8] == (8, 4, 2800.0)
        assert result[11] == (11, 7, 2800.0)

    def test_parse_lscpu_no_core_column(self, mock_lscpu_no_core):
        """Test parsing lscpu output without CORE column."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout=mock_lscpu_no_core, returncode=0)
            result = _parse_lscpu_output(require_core_column=False)

        # Should return (cpu, -1, maxmhz) tuples when no core column
        assert len(result) == 4
        assert result[0] == (0, -1, 3700.0)
        assert result[2] == (2, -1, 2800.0)

    def test_parse_lscpu_subprocess_error(self):
        """Test handling of subprocess errors."""
        with patch(
            "subprocess.run", side_effect=subprocess.CalledProcessError(1, "lscpu")
        ):
            result = _parse_lscpu_output()
        assert result == []

    def test_parse_lscpu_malformed_output(self):
        """Test handling of malformed lscpu output."""
        malformed_output = "CPU CORE\n0 invalid_core"
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout=malformed_output, returncode=0)
            result = _parse_lscpu_output()
        assert result == []


class TestAnalyzeHyperthreadingData:
    """Test hyperthreading analysis."""

    def test_analyze_hyperthreading_hybrid(self):
        """Test hyperthreading analysis on hybrid CPU data."""
        # Mock data: cores 0-3 are hyperthreaded (P-cores), cores 4-7 are not (E-cores)
        cpu_data = [
            (0, 0, 3700.0),
            (1, 0, 3700.0),  # Core 0: hyperthreaded
            (2, 1, 3700.0),
            (3, 1, 3700.0),  # Core 1: hyperthreaded
            (4, 2, 3700.0),
            (5, 2, 3700.0),  # Core 2: hyperthreaded
            (6, 3, 3700.0),
            (7, 3, 3700.0),  # Core 3: hyperthreaded
            (8, 4, 2800.0),  # Core 4: not hyperthreaded
            (9, 5, 2800.0),  # Core 5: not hyperthreaded
            (10, 6, 2800.0),  # Core 6: not hyperthreaded
            (11, 7, 2800.0),  # Core 7: not hyperthreaded
        ]

        p_cores, e_cores = _analyze_hyperthreading_data(cpu_data)

        assert p_cores == [0, 1, 2, 3, 4, 5, 6, 7]  # 8 P-core threads
        assert e_cores == [8, 9, 10, 11]  # 4 E-cores

    def test_analyze_hyperthreading_uniform(self):
        """Test hyperthreading analysis on uniform CPU data."""
        # All cores hyperthreaded
        cpu_data = [
            (0, 0, 3000.0),
            (1, 0, 3000.0),
            (2, 1, 3000.0),
            (3, 1, 3000.0),
        ]

        p_cores, e_cores = _analyze_hyperthreading_data(cpu_data)

        assert p_cores == [0, 1, 2, 3]
        assert e_cores == []


class TestAnalyzeFrequencyData:
    """Test frequency-based analysis."""

    def test_analyze_frequency_hybrid(self):
        """Test frequency analysis on hybrid CPU data."""
        cpu_data = [
            (0, -1, 3700.0),
            (1, -1, 3700.0),  # High frequency
            (2, -1, 3700.0),
            (3, -1, 3700.0),
            (4, -1, 2800.0),
            (5, -1, 2800.0),  # Low frequency
            (6, -1, 2800.0),
            (7, -1, 2800.0),
        ]

        p_cores, e_cores = _analyze_frequency_data(cpu_data)

        assert p_cores == [0, 1, 2, 3]  # Higher frequency = P-cores
        assert e_cores == [4, 5, 6, 7]  # Lower frequency = E-cores

    def test_analyze_frequency_single_group(self):
        """Test frequency analysis with only one frequency group."""
        cpu_data = [
            (0, -1, 3000.0),
            (1, -1, 3000.0),
            (2, -1, 3000.0),
            (3, -1, 3000.0),
        ]

        p_cores, e_cores = _analyze_frequency_data(cpu_data)

        assert p_cores == []
        assert e_cores == []


class TestDetectCoresFromLscpu:
    """Test core detection from lscpu."""

    def test_detect_cores_hyperthreading_success(self, mock_lscpu_hybrid):
        """Test successful core detection using hyperthreading method."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout=mock_lscpu_hybrid, returncode=0)
            p_cores, e_cores = _detect_cores_from_lscpu(use_hyperthreading=True)

        assert len(p_cores) == 8  # 4 P-cores * 2 threads each
        assert len(e_cores) == 4  # 4 E-cores * 1 thread each

    def test_detect_cores_frequency_success(self, mock_lscpu_no_core):
        """Test successful core detection using frequency method."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout=mock_lscpu_no_core, returncode=0)
            p_cores, e_cores = _detect_cores_from_lscpu(use_hyperthreading=False)

        assert len(p_cores) == 2  # Higher frequency CPUs
        assert len(e_cores) == 2  # Lower frequency CPUs

    def test_detect_cores_lscpu_failure(self):
        """Test core detection when lscpu fails."""
        with patch(
            "subprocess.run", side_effect=subprocess.CalledProcessError(1, "lscpu")
        ):
            p_cores, e_cores = _detect_cores_from_lscpu()

        assert p_cores == []
        assert e_cores == []


class TestGetCpuTopology:
    """Test main CPU topology detection function."""

    def test_get_cpu_topology_hyperthreading_success(self, mock_lscpu_hybrid):
        """Test successful topology detection with hyperthreading method."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(stdout=mock_lscpu_hybrid, returncode=0)
            p_cores, e_cores = get_cpu_topology()

        assert len(p_cores) > 0
        assert len(e_cores) > 0

    def test_get_cpu_topology_frequency_fallback(self, mock_lscpu_no_core):
        """Test fallback to frequency method."""
        with patch("subprocess.run") as mock_run:
            # First call (hyperthreading) returns no CORE column
            # Second call (frequency) succeeds
            mock_run.return_value = Mock(stdout=mock_lscpu_no_core, returncode=0)
            p_cores, e_cores = get_cpu_topology()

        assert len(p_cores) > 0
        assert len(e_cores) > 0

    def test_get_cpu_topology_final_fallback(self):
        """Test final fallback when all lscpu methods fail."""
        with patch(
            "subprocess.run", side_effect=subprocess.CalledProcessError(1, "lscpu")
        ):
            with patch("os.cpu_count", return_value=4):
                p_cores, e_cores = get_cpu_topology()

        assert p_cores == [0, 1, 2, 3]  # All cores as P-cores
        assert e_cores == []

    def test_get_cpu_topology_os_cpu_count_none(self):
        """Test final fallback when os.cpu_count() returns None."""
        with patch(
            "subprocess.run", side_effect=subprocess.CalledProcessError(1, "lscpu")
        ):
            with patch("os.cpu_count", return_value=None):
                p_cores, e_cores = get_cpu_topology()

        assert p_cores == [0]  # Single core fallback
        assert e_cores == []


class TestGetOptimalWorkerCount:
    """Test optimal worker count calculation."""

    def test_get_optimal_worker_count_default(self):
        """Test default worker count calculation (80% of P-cores only)."""
        with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_topo:
            mock_topo.return_value = ([0, 1, 2, 3], [4, 5])  # 4 P-cores, 2 E-cores

            result = get_optimal_worker_count()

            # 80% of 4 P-cores = 3.2 -> 3 workers
            assert result == 3
            mock_topo.assert_called_once()

    def test_get_optimal_worker_count_include_e_cores(self):
        """Test worker count with E-cores included."""
        with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_topo:
            mock_topo.return_value = ([0, 1, 2, 3], [4, 5])  # 4 P-cores, 2 E-cores

            result = get_optimal_worker_count(include_little_cores=True)

            # 80% of 4 P-cores (3) + 80% of 2 E-cores (1) = 4 workers
            assert result == 4

    def test_get_optimal_worker_count_custom_percent(self):
        """Test worker count with custom percentage."""
        with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_topo:
            mock_topo.return_value = ([0, 1, 2, 3, 4, 5], [])  # 6 P-cores, 0 E-cores

            result = get_optimal_worker_count(worker_percent=0.5)

            # 50% of 6 P-cores = 3 workers
            assert result == 3

    def test_get_optimal_worker_count_minimum_one(self):
        """Test that at least 1 worker is returned."""
        with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_topo:
            mock_topo.return_value = ([0], [])  # 1 P-core, 0 E-cores

            result = get_optimal_worker_count(worker_percent=0.1)

            # 10% of 1 P-core = 0.1 -> 1 worker (minimum)
            assert result == 1

    def test_get_optimal_worker_count_no_e_cores(self):
        """Test worker count when no E-cores are available."""
        with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_topo:
            mock_topo.return_value = ([0, 1, 2, 3], [])  # 4 P-cores, 0 E-cores

            result = get_optimal_worker_count(include_little_cores=True)

            # Only P-cores available: 80% of 4 = 3 workers
            assert result == 3
