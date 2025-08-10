# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- CHANGELOG.md file to track project changes
- Remove Arch Linux specific .gitignore section
- New helper functions for better code organization
- Improved type annotations with quoted generic types

### Changed
- **Consolidated duplicate code**: Removed duplicate `is_git_repo` function from utils.py (kept in gitops.py)
- **Improved error handling consistency**: Simplified error messages and made them more consistent across modules
- **Simplified logging setup**: Removed excessive debug logging statements and verbose startup information
- **Streamlined color handling in main.py**: Added helper function to reduce code duplication
- **Reduced code complexity**: Extracted helper functions to improve maintainability
- **Improved import organization**: Fixed import order and moved imports to top of files
- **Better line length management**: Reformatted long lines for better readability
- **Restored sophisticated CPU topology detection**: Reverted to original complex lscpu parsing logic to preserve E-core/P-core detection capabilities as requested

### Removed
- Duplicate `is_git_repo` function from utils.py
- Excessive debug logging statements that cluttered output
- Verbose startup debug information

### Fixed
### Fixed
- Import order and organization
- Consistent error handling patterns
- Type hint coverage improvements
- Configured ruff complexity threshold to 15 for balanced code quality enforcement
- Reduced main function complexity by extracting helper functions for argument parsing, directory validation, SSH setup, and summary printing

### Technical Details
- Reduced codebase complexity while maintaining all functionality
- Restored sophisticated CPU topology detection with lscpu parsing, frequency analysis, and hyperthreading logic
- All 79 tests continue to pass with 91% coverage
- Code is now more maintainable while preserving advanced CPU detection capabilities

## [0.1.0] - 2025-08-10

### Added
- Initial release of archpkgtools
- Package checking and upgrading using pkgctl
- Git repository management
- Parallel processing with CPU topology detection
- Progress bar with statistics
- Comprehensive test suite with 91% coverage
