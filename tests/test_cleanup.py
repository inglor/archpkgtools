from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from archpkgtools.pkgops import cleanup


@pytest.fixture
def dummy_dir():
    dir_mock = MagicMock(spec=Path)
    dir_mock.name = "dummy"
    return dir_mock


@patch("archpkgtools.pkgops.cleanup.shutil.rmtree")
def test_clean_build_artifacts_removes_dirs(mock_rmtree, dummy_dir):
    # Explicitly mock src/ and pkg/ as directories
    src_dir = MagicMock(spec=Path)
    pkg_dir = MagicMock(spec=Path)
    src_dir.exists.return_value = True
    src_dir.is_dir.return_value = True
    pkg_dir.exists.return_value = True
    pkg_dir.is_dir.return_value = True

    # __truediv__ returns the correct mock for each dir
    def truediv_side_effect(arg):
        if arg == "src":
            return src_dir
        if arg == "pkg":
            return pkg_dir
        return MagicMock(spec=Path)

    dummy_dir.__truediv__.side_effect = truediv_side_effect

    # Patch glob to return empty for file patterns
    with patch.object(dummy_dir, "glob", return_value=[]):
        result = cleanup.clean_build_artifacts(dummy_dir)
        assert result is True
        mock_rmtree.assert_any_call(src_dir)
        mock_rmtree.assert_any_call(pkg_dir)
        assert mock_rmtree.call_count == 2


@patch("archpkgtools.pkgops.cleanup.shutil.rmtree")
def test_clean_build_artifacts_removes_files(mock_rmtree, dummy_dir):
    # Mock Path.glob for file patterns
    mock_file1 = MagicMock()
    mock_file1.is_file.return_value = True
    mock_file1.unlink.return_value = None
    mock_file2 = MagicMock()
    mock_file2.is_file.return_value = True
    mock_file2.unlink.return_value = None

    # Directory patterns should not exist or not be dirs
    fake_dir = MagicMock(spec=Path)
    fake_dir.exists.return_value = False
    fake_dir.is_dir.return_value = False

    def truediv_side_effect(arg):
        return fake_dir

    dummy_dir.__truediv__.side_effect = truediv_side_effect

    # Split long line for glob pattern
    files = [mock_file1, mock_file2]
    with patch.object(dummy_dir, "glob", return_value=files):
        result = cleanup.clean_build_artifacts(dummy_dir)
        assert result is True
        assert mock_file1.unlink.called
        assert mock_file2.unlink.called
        assert not mock_rmtree.called


def test_clean_build_artifacts_nothing_to_clean(dummy_dir):
    # No files or dirs to clean
    fake_dir = MagicMock(spec=Path)
    fake_dir.exists.return_value = False
    fake_dir.is_dir.return_value = False
    dummy_dir.__truediv__.side_effect = lambda arg: fake_dir

    with patch.object(dummy_dir, "glob", return_value=[]):
        result = cleanup.clean_build_artifacts(dummy_dir)
        assert result is True


def test_clean_build_artifacts_exception(dummy_dir):
    # Simulate exception in glob
    dummy_dir.__truediv__.side_effect = lambda arg: MagicMock(spec=Path)
    with patch.object(dummy_dir, "glob", side_effect=Exception("fail")):
        result = cleanup.clean_build_artifacts(dummy_dir)
        assert result is False
