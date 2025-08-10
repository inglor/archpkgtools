"""Test CPU topology detection."""

import subprocess
from unittest.mock import MagicMock, patch

from archpkgtools.pkgops import cpu_topology


def test_cpu_topology_fallback() -> None:
    """Test CPU topology detection fallback when lscpu detection fails."""
    with patch('subprocess.run') as mock_run, \
         patch("os.cpu_count") as mock_cpu_count:
        # Make lscpu fail
        mock_run.side_effect = subprocess.CalledProcessError(1, 'lscpu')
        mock_cpu_count.return_value = 4

        big_cores, little_cores = cpu_topology.get_cpu_topology()
        assert big_cores == [0, 1, 2, 3]
        assert little_cores == []


def test_get_optimal_worker_count_fallback() -> None:
    """Test get_optimal_worker_count fallback when no cores detected."""
    with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_get_topology:
        mock_get_topology.return_value = ([], [])  # No cores detected

        worker_count = cpu_topology.get_optimal_worker_count()
        assert worker_count == 1  # Should ensure at least one worker


def test_get_optimal_worker_count_with_percentages() -> None:
    """Test get_optimal_worker_count with different worker percentages."""
    with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_get_topology:
        # Setup: 8 P-cores, 4 E-cores
        mock_get_topology.return_value = (list(range(8)), list(range(8, 12)))

        # Test 50% P-cores only
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=False, worker_percent=0.5)
        assert worker_count == 4  # 50% of 8 P-cores = 4

        # Test 80% P-cores only (default)
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=False, worker_percent=0.8)
        assert worker_count == 6  # 80% of 8 P-cores = 6.4 → 6

        # Test 100% P-cores only
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=False, worker_percent=1.0)
        assert worker_count == 8  # 100% of 8 P-cores = 8

        # Test 50% all cores
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=True, worker_percent=0.5)
        assert worker_count == 6  # 50% of 8 P + 50% of 4 E = 4 + 2 = 6

        # Test 100% all cores
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=True, worker_percent=1.0)
        assert worker_count == 12  # 100% of 8 P + 100% of 4 E = 8 + 4 = 12


def test_get_optimal_worker_count_edge_cases() -> None:
    """Test get_optimal_worker_count edge cases with percentages."""
    with patch("archpkgtools.pkgops.cpu_topology.get_cpu_topology") as mock_get_topology:
        # Setup: 1 P-core, 1 E-core
        mock_get_topology.return_value = ([0], [1])

        # Test low percentage still returns at least 1 worker
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=False, worker_percent=0.1)
        assert worker_count == 1  # max(1, int(1 * 0.1)) = max(1, 0) = 1

        # Test with only E-cores available
        mock_get_topology.return_value = ([], [0, 1, 2, 3])
        worker_count = cpu_topology.get_optimal_worker_count(include_little_cores=False, worker_percent=0.8)
        assert worker_count == 1  # No P-cores, ensure at least 1 worker


LSCPU_OUTPUT = '''CPU NODE SOCKET CORE L1d:L1i:L2:L3 ONLINE    MAXMHZ   MINMHZ       MHZ
  0    0      0    0 0:0:0:0          yes 4500.0000 400.0000  400.0000
  1    0      0    0 0:0:0:0          yes 4500.0000 400.0000  400.3450
  2    0      0    1 4:4:1:0          yes 4500.0000 400.0000  416.7210
  3    0      0    1 4:4:1:0          yes 4500.0000 400.0000  400.0000
  4    0      0    2 8:8:2:0          yes 4500.0000 400.0000  400.1790
  5    0      0    2 8:8:2:0          yes 4500.0000 400.0000  400.0000
  6    0      0    3 12:12:3:0        yes 4500.0000 400.0000  400.1800
  7    0      0    3 12:12:3:0        yes 4500.0000 400.0000  400.0000
  8    0      0    4 16:16:4:0        yes 3300.0000 400.0000  868.8110
  9    0      0    5 17:17:4:0        yes 3300.0000 400.0000  520.5410
 10    0      0    6 18:18:4:0        yes 3300.0000 400.0000 1616.8530
 11    0      0    7 19:19:4:0        yes 3300.0000 400.0000  730.9790
 12    0      0    8 20:20:5:0        yes 3300.0000 400.0000 1698.7850
 13    0      0    9 21:21:5:0        yes 3300.0000 400.0000 1701.2290
 14    0      0   10 22:22:5:0        yes 3300.0000 400.0000 1699.9709
 15    0      0   11 23:23:5:0        yes 3300.0000 400.0000 1702.5930
'''


def test_lscpu_parsing_p_and_e_cores():
    mock_result = MagicMock()
    mock_result.stdout = LSCPU_OUTPUT
    with patch('subprocess.run', return_value=mock_result):
        p_cores, e_cores = cpu_topology._detect_cores_from_lscpu(use_hyperthreading=True)
        # Based on the implementation logic:
        # CPUs 0,1 are core 0 (2 CPUs = hyperthreaded = P-core)
        # CPUs 2,3 are core 1 (2 CPUs = hyperthreaded = P-core)
        # CPUs 4,5 are core 2 (2 CPUs = hyperthreaded = P-core)
        # CPUs 6,7 are core 3 (2 CPUs = hyperthreaded = P-core)
        # CPUs 8-15 are cores 4-11 (1 CPU each = not hyperthreaded = E-core)
        assert p_cores == [0, 1, 2, 3, 4, 5, 6, 7]
        assert e_cores == [8, 9, 10, 11, 12, 13, 14, 15]


def test_lscpu_with_successful_detection():
    """Test that when lscpu successfully detects cores, it returns the correct results."""
    mock_result = MagicMock()
    mock_result.stdout = LSCPU_OUTPUT

    with patch('subprocess.run', return_value=mock_result):
        big_cores, little_cores = cpu_topology.get_cpu_topology()

        # Should get lscpu results
        assert big_cores == [0, 1, 2, 3, 4, 5, 6, 7]
        assert little_cores == [8, 9, 10, 11, 12, 13, 14, 15]


def test_frequency_based_detection():
    """Test CPU topology detection based on frequency alone when hyperthreading detection fails."""
    # Simulate lscpu output without CORE column (hyperthreading detection fails)
    FREQ_ONLY_OUTPUT = '''CPU NODE SOCKET L1d:L1i:L2:L3 ONLINE    MAXMHZ   MINMHZ       MHZ
  0    0      0 0:0:0:0          yes 4500.0000 400.0000  400.0000
  1    0      0 0:0:0:0          yes 4500.0000 400.0000  400.3450
  2    0      0 4:4:1:0          yes 4500.0000 400.0000  416.7210
  3    0      0 4:4:1:0          yes 4500.0000 400.0000  400.0000
  4    0      0 8:8:2:0          yes 3300.0000 400.0000  400.1790
  5    0      0 8:8:2:0          yes 3300.0000 400.0000  400.0000
  6    0      0 12:12:3:0        yes 3300.0000 400.0000  400.1800
  7    0      0 12:12:3:0        yes 3300.0000 400.0000  400.0000
'''

    def mock_subprocess_run(args, **kwargs):
        mock_result = MagicMock()
        mock_result.stdout = FREQ_ONLY_OUTPUT
        return mock_result

    with patch('subprocess.run', side_effect=mock_subprocess_run):
        big_cores, little_cores = cpu_topology.get_cpu_topology()

        # Should detect P-cores (4500MHz) and E-cores (3300MHz) based on frequency
        assert set(big_cores) == {0, 1, 2, 3}
        assert set(little_cores) == {4, 5, 6, 7}


def test_get_cores_from_frequency_direct():
    """Test the _detect_cores_from_lscpu function directly with frequency mode."""
    FREQ_OUTPUT = '''CPU NODE SOCKET L1d:L1i:L2:L3 ONLINE    MAXMHZ   MINMHZ       MHZ
  0    0      0 0:0:0:0          yes 4500.0000 400.0000  400.0000
  1    0      0 0:0:0:0          yes 4500.0000 400.0000  400.3450
  2    0      0 4:4:1:0          yes 4500.0000 400.0000  416.7210
  3    0      0 4:4:1:0          yes 4500.0000 400.0000  400.0000
  4    0      0 8:8:2:0          yes 3300.0000 400.0000  400.1790
  5    0      0 8:8:2:0          yes 3300.0000 400.0000  400.0000
  6    0      0 12:12:3:0        yes 3300.0000 400.0000  400.1800
  7    0      0 12:12:3:0        yes 3300.0000 400.0000  400.0000
'''

    mock_result = MagicMock()
    mock_result.stdout = FREQ_OUTPUT

    with patch('subprocess.run', return_value=mock_result):
        p_cores, e_cores = cpu_topology._detect_cores_from_lscpu(use_hyperthreading=False)

        # Should group by frequency: 4500MHz (P-cores) and 3300MHz (E-cores)
        assert p_cores == [0, 1, 2, 3]
        assert e_cores == [4, 5, 6, 7]
