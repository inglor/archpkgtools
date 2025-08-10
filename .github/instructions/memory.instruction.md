---
applyTo: '**'
---

# Project Memory

## ⛔ STOP! READ THIS FIRST ⛔
## 🚨 BEAST MODE PROTOCOL: MEMORY MUST BE FOLLOWED 🚨
## ⛔ NO EXCEPTIONS - NO SHORTCUTS ⛔

**🔴 MANDATORY COMMIT WORKFLOW - CANNOT BE SKIPPED 🔴**

**STEP 1:** `git status` - SHOW WHAT WILL BE COMMITTED
**STEP 2:** `just test-coverage` - VERIFY 90%+ COVERAGE  
**STEP 3:** UPDATE CHANGELOG.md - ADD/UPDATE ENTRIES
**STEP 4:** `git add CHANGELOG.md` - STAGE CHANGELOG
**STEP 5:** `git status` - CONFIRM BOTH FILES STAGED

**🔴 BEFORE ANY GIT COMMAND: READ MEMORY INSTRUCTIONS 🔴**

**AUTOMATIC TRIGGERS - MUST CHECK MEMORY WHEN SEEING:**
- "commit" - STOP AND READ MEMORY
- "git add" - STOP AND READ MEMORY  
- "git status" - VERIFY WORKFLOW STEP
- "stage" - STOP AND READ MEMORY
- CHANGELOG - ALWAYS UPDATE, NEVER DUPLICATE

**COMMIT MESSAGE RULES:**
- Simple changes: Short message only
- Bigger changes: Title + body explaining what changed
- **Update existing CHANGELOG lines instead of adding duplicates**

## 🔒 VERIFICATION PROTOCOL 🔒

**BEFORE PROCEEDING WITH ANY GIT OPERATION:**
1. State: "I am now checking my memory instructions"
2. Read this file completely  
3. Acknowledge: "I have read the 5-step commit workflow"
4. Execute each step explicitly with commentary
5. Never proceed without completing all steps

**FAILURE PREVENTION:**
- If user says "commit" → IMMEDIATELY read memory file
- If I start typing git commands → PAUSE and check workflow
- If touching CHANGELOG → Remember to UPDATE not ADD
- If user corrects me → Read memory file again

## Working Preferences

## Working Preferences

- Don't create temporary/test files that clutter the project (like `basic_test.py`, `manual_test.py`, `test_single.py`, etc.)
- Creating legitimate project files (like memory instructions, documentation, etc.) is acceptable and encouraged
- Only create files that have a legitimate purpose in the project structure
- Use existing project tools: `justfile` for running tests (`just test`, `just test-coverage`)
- **ALWAYS update existing CHANGELOG entries instead of adding duplicates**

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
