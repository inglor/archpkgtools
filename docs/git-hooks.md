# Git Hooks for archpkgtools

This project includes comprehensive git hooks to ensure code quality and maintain project standards.

## Overview

The git hooks enforce:
- ✅ **90%+ test coverage requirement**
- ✅ **Code quality checks (linting, formatting)**
- ✅ **CHANGELOG.md update requirement**
- ✅ **Pre-commit validation**

## Installation

Install the git hooks using the justfile:

```bash
just install-hooks
```

This installs both:
1. **Traditional git hooks** (`.git/hooks/pre-commit`)
2. **Pre-commit framework hooks** (if `pre-commit` is available)

## Available Commands

```bash
# Install git hooks
just install-hooks

# Uninstall git hooks
just uninstall-hooks

# Test pre-commit hook manually
just pre-commit

# Check coverage manually
just check-coverage
```

## Hook Details

### Pre-commit Hook

The pre-commit hook runs automatically before each commit and performs:

1. **Code Quality Checks**
   - Runs `just lint` to check code formatting and style
   - Uses ruff for linting and formatting
   - Uses pyright for type checking

2. **Test Coverage Enforcement**
   - Runs `just test-coverage` to execute the full test suite
   - Parses coverage output and ensures ≥90% coverage
   - Blocks commit if coverage requirement is not met

3. **CHANGELOG.md Validation**
   - Checks if Python files are being committed
   - Ensures CHANGELOG.md is updated when code changes are made
   - Reminds to update existing entries instead of adding duplicates

### Coverage Requirements

- **Minimum coverage:** 90%
- **Current coverage:** 95% ✅
- **Coverage tool:** pytest-cov
- **Run command:** `just test-coverage`

## Manual Testing

You can test the hooks manually:

```bash
# Test coverage enforcement
just check-coverage

# Test full pre-commit checks
just pre-commit

# Test with pre-commit framework
pre-commit run --all-files
```

## Bypassing Hooks (Emergency Only)

In emergency situations, you can bypass the hooks:

```bash
# Skip all pre-commit hooks
git commit --no-verify -m "emergency commit"
```

**⚠️ Warning:** Only use `--no-verify` for genuine emergencies. The hooks exist to maintain code quality.

## Hook Configuration Files

- **Traditional hooks:** `.githooks/pre-commit`
- **Pre-commit framework:** `.pre-commit-config.yaml`
- **Coverage script:** `scripts/check-coverage.py`

## Troubleshooting

### "justfile not found"
Ensure you're in the project root directory where the `justfile` exists.

### "pre-commit not found"
Install the pre-commit framework:
```bash
pip install pre-commit
```

### Coverage below 90%
Add more tests to improve coverage:
```bash
# See coverage report
just test-coverage

# Add tests for uncovered code
# Then run again
just test-coverage
```

### CHANGELOG.md not staged
When making code changes, always update CHANGELOG.md:
```bash
# Edit CHANGELOG.md to document your changes
vim CHANGELOG.md

# Stage the changelog
git add CHANGELOG.md

# Commit normally
git commit -m "your message"
```

## Benefits

✅ **Prevents broken code** from being committed
✅ **Maintains high test coverage** (95% current)
✅ **Enforces consistent code style**
✅ **Ensures documentation is updated**
✅ **Saves time in CI/CD** by catching issues early
✅ **Improves code review quality**
