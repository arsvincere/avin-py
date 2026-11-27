# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

set shell := ["bash", "-uc"]
python_version := "3.13"
venv := ".venv"
python := venv + "/bin/python"

# List of all commands
default:
    @just --list --unsorted \
        --list-heading $'\033[1mAVIN DEV COMMANDS\033[0m\n\n' \
        --list-prefix '  → '

# ----------------------------------------------------------------------------
# Environment
# ----------------------------------------------------------------------------

# Create local cache dir
[group('Environment')]
cache:
    mkdir -p .cache

# Create python venv if missing (.venv)
[group('Environment')]
venv:
    @if [ ! -d "{{venv}}" ]; then \
        uv venv --python {{python_version}} {{venv}}; \
    fi

# Install AVIN in editable mode
[group('Environment')]
install: venv cache
    uv pip install -e .

# Install AVIN with dev dependencies
[group('Environment')]
install-dev: venv cache
    uv pip install -e ".[dev]"
    just install-tbank

# Install T-Bank SDK from custom registry
[group('Environment')]
install-tbank: venv
    uv pip install t-tech-investments==1.49.2 \
        --allow-insecure-host opensource.tbank.ru \
        --extra-index-url \
        https://opensource.tbank.ru/api/v4/projects/238/packages/pypi/simple

# ----------------------------------------------------------------------------
# Code quality
# ----------------------------------------------------------------------------

# Fix imports
[group('Code quality')]
imports:
    uv run ruff check --select I --fix avin tests

# Format code
[group('Code quality')]
fmt:
    uv run ruff format avin tests

# Run ruff linter
[group('Code quality')]
lint:
    uv run ruff check avin tests

# Run basedpyright type check
[group('Code quality')]
type:
    uv run basedpyright avin

# ----------------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------------

# Run unit tests
[group('Tests')]
test:
    uv run pytest -m "not integration and not slow"

# Run one test file with stdout
[group('Tests')]
test-file file:
    uv run pytest "{{file}}" -s

# Run integration tests
[group('Tests')]
test-integration:
    uv run pytest -m integration

# Run slow tests
[group('Tests')]
test-slow:
    uv run pytest -m slow

# Run smoke tests
[group('Tests')]
test-smoke:
    uv run pytest -m smoke -q

# Run all tests
[group('Tests')]
test-all:
    uv run pytest tests

# ----------------------------------------------------------------------------
# Coverage
# ----------------------------------------------------------------------------

# Run full test coverage
[group('Coverage')]
cov-all:
    uv run pytest --cov=avin --cov-report=term-missing

[group('Coverage')]
cov-data:
    uv run pytest tests/data --cov=avin.data --cov-report=term-missing

[group('Coverage')]
cov-domain:
    uv run pytest tests/domain --cov=avin.domain --cov-report=term-missing

[group('Coverage')]
cov-service:
    uv run pytest tests/service --cov=avin.service --cov-report=term-missing

[group('Coverage')]
cov-storage:
    uv run pytest tests/storage --cov=avin.storage --cov-report=term-missing

[group('Coverage')]
cov-workspace:
    uv run pytest tests/workspace --cov=avin.workspace --cov-report=term-missing

# ----------------------------------------------------------------------------
# Benchmarks
# ----------------------------------------------------------------------------

# Bench build footprint from ticks
[group('Benchmarks')]
bench-footprint:
    uv run python bench/footprint_builder.py

# ----------------------------------------------------------------------------
# Project
# ----------------------------------------------------------------------------

# Fix imports, format, lint, typecheck and test
[group('Project')]
pre-commit:
    just imports
    just fmt
    just lint
    just type
    just test

# Remove caches
[group('Project')]
clean:
    uv run ruff clean || true
    rm -rf *.egg-info
    rm -rf .cache
    rm -rf .coverage
    rm -rf .mypy_cache
    rm -rf .pytest_cache
    rm -rf .ruff_cache
    rm -rf avin.zip
    rm -rf coverage.xml
    rm -rf htmlcov
    rm -rf build
    rm -rf dist

# Remove caches and .venv
[group('Project')]
clean-all:
    just clean
    rm -rf {{venv}}/

# Create avin.zip from HEAD
[group('Project')]
archive:
    git archive --format zip HEAD -o avin.zip

# Check development environment
[group('Project')]
doctor:
    python3 script/doctor.py
