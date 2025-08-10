---
applyTo: '**'
---

# Project Memory

## Working Preferences

- Don't create temporary/test files that clutter the project (like `basic_test.py`, `manual_test.py`, `test_single.py`, etc.)
- Creating legitimate project files (like memory instructions, documentation, etc.) is acceptable and encouraged
- Only create files that have a legitimate purpose in the project structure
- Use existing project tools: `justfile` for running tests (`just test`, `just test-coverage`)
- **ALWAYS show `git status` before committing** - Display what changes are staged for commit to review before proceeding
- **Commit message style**: Simple changes get short messages only; bigger changes get commit body explaining what changed
- **ALWAYS update CHANGELOG.md with every commit** - Update the changelog to reflect what changes were made in each commit
- **MAINTAIN 90%+ test coverage before every commit** - Run coverage tests and ensure coverage stays at or above 90% before committing

## Development Guidelines

- When implementing new features use Test Driven Development (TDD) approach when possible
- Ask for sample files and stdout output of commands if missing information and can't run commands yourself
- Use the ruff and pyright rules defined in the project when writing code so we don't have to do linting fixes afterward
- Follow existing code patterns and project structure

## Project Information

### Project Type & Structure
- Python project: `archpkgtools` - Arch Linux package management tools
- Uses `pyproject.toml`, `justfile` for task running
- Source code in `src/archpkgtools/`
- Tests in `tests/` directory using pytest
- Main modules: `pkgops/` (cleanup, cpu_topology, gitops, pkgctl, runner, utils)

### Technical Details
- CPU topology detection: unified lscpu function with two modes (hyperthreading vs frequency-only) → fallback to all P-cores
- Hyperthreading logic: 2 CPUs per core = P-core, 1 CPU per core = E-core
- Frequency logic: Group CPUs by max frequency, higher frequency = P-cores, lower = E-cores
- Refactored approach: Single `_detect_cores_from_lscpu()` function with mode parameter to eliminate code duplication
- Real lscpu headers are plain text (no `#` prefix), test mocks should match this format
- Worker allocation: Configurable percentage of cores (default 80%) via `--worker-percent` CLI flag (0.0-1.0), passed through runner.py to cpu_topology.py
- Default behavior: use_all_cores=True (includes both P-cores and E-cores by default for maximum performance)
