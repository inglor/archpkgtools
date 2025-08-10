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

# Run tests with coverage report

test-coverage:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    PYTHONPATH=src python -m pytest tests/ --cov=src/archpkgtools/pkgops --cov-report=term-missing -v

# Run linting checks
lint:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    ruff check src tests
    pyright src tests

# Format and organize imports
format:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    ruff check --select I --fix src tests || true  # Fix imports first
    ruff format src tests || true                  # Format code
    ruff check --fix src tests                     # Fix remaining issues

# Install development dependencies
install-dev:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    pip install -e ".[dev]"

# Clean up Python cache files
clean:
    #!/usr/bin/env bash
    cd "{{justfile_directory()}}"
    find . -type d -name "__pycache__" -exec rm -r {} +
    find . -type d -name "*.egg-info" -exec rm -r {} +
    find . -type f -name "*.pyc" -delete
    find . -type f -name "*.pyo" -delete
    find . -type f -name ".coverage" -delete
    find . -type d -name ".pytest_cache" -exec rm -r {} +
    find . -type d -name ".mypy_cache" -exec rm -r {} +
    find . -type d -name ".ruff_cache" -exec rm -r {} +
