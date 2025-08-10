# List available commands
default:
    @just --list

# Run archpkgtools
run *args:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    PYTHONPATH=src python -m archpkgtools.main {{args}}

# Run the full test suite
test:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    PYTHONPATH=src python -m pytest tests/ -v

# Run specific test pattern
test-pattern pattern:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    PYTHONPATH=src python -m pytest tests/ -v -k "{{pattern}}"

# Run tests with coverage report
test-coverage:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    PYTHONPATH=src python -m pytest tests/ --cov=src/archpkgtools --cov-report=term-missing -v

# Run linting checks
lint:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    echo "Running ruff check..."
    ruff check src tests
    echo "Running pyright..."
    pyright src tests

# Format and organize imports
format:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    echo "Fixing imports..."
    ruff check --select I --fix src tests
    echo "Formatting code..."
    ruff format src tests
    echo "Fixing remaining issues..."
    ruff check --fix src tests

# Install development dependencies
install-dev:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    pip install -e ".[dev]"

# Build the package
build:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    python -m build

# Install the package in development mode
install:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    pip install -e .

# Clean up Python cache files and build artifacts
clean:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    # Remove cache directories if they exist
    find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name "build" -exec rm -rf {} + 2>/dev/null || true
    find . -type d -name "dist" -exec rm -rf {} + 2>/dev/null || true
    # Remove cache files if they exist
    find . -type f -name "*.pyc" -delete 2>/dev/null || true
    find . -type f -name "*.pyo" -delete 2>/dev/null || true
    find . -type f -name ".coverage" -delete 2>/dev/null || true
    echo "Clean completed"

# Run all checks (lint + test)
check: lint test

# Setup development environment
setup: install-dev
    @echo "Development environment setup complete"

# Install git hooks
install-hooks:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    echo "Installing git hooks..."

    # Create hooks directory if it doesn't exist
    mkdir -p .git/hooks

    # Install traditional git hooks
    if [ -f ".githooks/pre-commit" ]; then
        cp .githooks/pre-commit .git/hooks/pre-commit
        chmod +x .git/hooks/pre-commit
        echo "✅ Installed traditional pre-commit hook"
    fi

    # Install pre-commit framework hooks (if pre-commit is available)
    if command -v pre-commit >/dev/null 2>&1; then
        pre-commit install
        echo "✅ Installed pre-commit framework hooks"
    else
        echo "⚠️  pre-commit not found. Install with: pip install pre-commit"
    fi

    echo "🎉 Git hooks installation complete!"

# Uninstall git hooks
uninstall-hooks:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    echo "Uninstalling git hooks..."

    # Remove traditional hooks
    rm -f .git/hooks/pre-commit

    # Uninstall pre-commit framework hooks
    if command -v pre-commit >/dev/null 2>&1; then
        pre-commit uninstall
    fi

    echo "✅ Git hooks uninstalled"

# Check coverage manually
check-coverage:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    python scripts/check-coverage.py

# Run pre-commit checks manually
pre-commit:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    if [ -f ".git/hooks/pre-commit" ]; then
        ./.git/hooks/pre-commit
    else
        echo "❌ Pre-commit hook not installed. Run 'just install-hooks' first."
        exit 1
    fi
