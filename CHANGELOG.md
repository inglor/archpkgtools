# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- CHANGELOG.md file to track project changes
- New helper functions for better code organization
- Improved type annotations with quoted generic types
- Commit message style guide to memory/documentation
- Requirement to update CHANGELOG.md with every commit
- Requirement to maintain 90%+ test coverage before every commit
- New justfile commands: `test-pattern`, `build`, `install`, `check`, `setup`
- Build dependency (`build>=0.10.0`) to development dependencies
- Comprehensive tests for main.py module with 98% coverage
- **Comprehensive runner module test coverage**: Added 18 new test cases for runner module edge cases and error handling
- **Enhanced Beast Mode 3.1 configuration**: Added explicit memory instruction reading requirements with critical warnings and automatic triggers
- **Improved memory instruction enforcement**: Added verification protocol and failure prevention mechanisms to ensure consistent workflow adherence
- **Git hooks for coverage enforcement**: Traditional pre-commit hooks and pre-commit framework configuration that enforce 90%+ coverage requirement
- **Coverage enforcement script**: Standalone Python script (`scripts/check-coverage.py`) for manual coverage validation
- **Git hook management commands**: New justfile commands (`install-hooks`, `uninstall-hooks`, `pre-commit`, `check-coverage`) for hook lifecycle management
- **Git hooks documentation**: Comprehensive documentation in `docs/git-hooks.md` explaining hook functionality and usage

### Changed
-- **Consolidated duplicate code**: Removed duplicate `is_git_repo` function from utils.py (kept in gitops.py)
- **Switched project license from GPL-3.0-or-later to MIT License**: Updated LICENSE, pyproject.toml, and README.md accordingly
- **Improved error handling consistency**: Simplified error messages and made them more consistent across modules
- **Simplified logging setup**: Removed excessive debug logging statements and verbose startup information
- **Streamlined color handling in main.py**: Added helper function to reduce code duplication
- **Reduced code complexity**: Extracted helper functions to improve maintainability
- **Improved import organization**: Fixed import order and moved imports to top of files
- **Better line length management**: Reformatted long lines for better readability
- **Restored sophisticated CPU topology detection**: Reverted to original complex lscpu parsing logic to preserve E-core/P-core detection capabilities as requested
- **Refactored main function**: Broke down complex main function into smaller, focused helper functions to reduce complexity from 22 to under 15
- **Updated ruff configuration**: Set complexity threshold to 15 for better code quality enforcement
- **Enhanced justfile**: Improved error handling, added better output messages, and more robust clean command
- **Expanded test coverage**: Extended coverage scope to include all archpkgtools modules, achieving 95% total coverage
- **Improved runner module coverage**: Enhanced runner.py test coverage from 81% to 93% with comprehensive edge case testing

### Removed
- Duplicate `is_git_repo` function from utils.py
- Excessive debug logging statements that cluttered output
- Verbose startup debug information
- Arch Linux specific .gitignore section that was conflicting with source code tracking
- Duplicate header and statements from changelog

### Fixed
- Import order and organization
- Consistent error handling patterns
- Type hint coverage improvements
- Main function complexity by extracting helper functions for argument parsing, directory validation, SSH setup, and summary printing
- Changelog formatting issues and duplicate headers
- Justfile error handling with proper exit codes and `|| true` removal
- Clean command robustness with better error suppression

### Technical Details
- Reduced codebase complexity while maintaining all functionality
- Restored sophisticated CPU topology detection with lscpu parsing, frequency analysis, and hyperthreading logic
- All 114 tests continue to pass with 95% coverage
- Runner module improved from 81% to 93% coverage with comprehensive edge case and error handling tests
- Code is now more maintainable while preserving advanced CPU detection capabilities

## [0.1.0] - 2025-08-10

### Added
- Initial release of archpkgtools
- Package checking and upgrading using pkgctl
- Git repository management
- Parallel processing with CPU topology detection
- Progress bar with statistics
- Comprehensive test suite with 91% coverage
