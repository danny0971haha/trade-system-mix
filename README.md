# Trade System

A Django-based foundation for stock market analysis and trading tools.

## Overview

This project provides a scaffold for building stock analysis capabilities. It includes 12 Django apps organized under `apps/` covering symbol management, market data ingestion, technical analysis, screening, alerts, backtesting, and AI-powered news analysis.

The codebase uses Django 5.1 with Python 3.12+. Tests run with pytest and include browser-based smoke tests via Playwright.

## Prerequisites

- **Python**: 3.12 or higher
- **PostgreSQL**: 16 (optional, for Docker development)
- **Docker & Docker Compose**: optional, for containerized development

## Local Development

### Setup

1. Clone the repository and navigate to the project directory.

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install ".[dev]"
   ```

3. Copy the environment file and adjust as needed:
   ```bash
   cp .env.example .env
   ```

4. Run database migrations:
   ```bash
   python manage.py migrate
   ```

5. Start the development server:
   ```bash
   python manage.py runserver
   ```

The server will start on port 8000 by default. Visit http://localhost:8000 to view the application.

**Note**: `manage.py` defaults to using `config.settings.local` for local development settings. pytest uses `config.settings.test` with SQLite.

## Docker Development

For a containerized environment with PostgreSQL:

1. Copy the environment file:
   ```bash
   cp .env.example .env
   ```

2. Build and start the services:
   ```bash
   docker-compose up --build
   ```

This starts two services:
- **db**: PostgreSQL 16 database
- **web**: Django development server

The web service mounts the current directory, so code changes reflect immediately. Database data persists in a Docker volume named `postgres_data`.

## Testing

The project uses pytest with pytest-django for testing.

### Run All Tests

```bash
python -m pytest
```

**Note**: pytest uses `config.settings.test` which configures SQLite as the database backend. This keeps tests self-contained and fast.

### Run Specific Test Categories

```bash
# Unit tests only
python -m pytest tests/unit

# Integration tests
python -m pytest tests/integration

# Contract tests for external adapters
python -m pytest tests/contracts
```

## Coverage

Generate test coverage reports:

```bash
python -m pytest --cov=apps --cov=config --cov-report=term-missing --cov-report=xml
```

This command:
- Measures coverage for the `apps/` and `config/` directories
- Prints missing lines to the terminal
- Generates `coverage.xml` for CI artifact upload

Coverage configuration lives in `pyproject.toml` under `[tool.coverage.run]`.

## End-to-End Smoke Tests

Browser smoke tests use Playwright through pytest-playwright.

### Install Browsers

```bash
python -m playwright install --with-deps chromium
```

### Run E2E Tests

```bash
python -m pytest tests/e2e -m e2e
```

The smoke tests verify:
- Home page loads with expected branding and search form
- Invalid symbol searches display appropriate error messages

These tests run against a live Django server using pytest-django's `live_server` fixture.

## CI

GitHub Actions runs on every push and pull request. The workflow in `.github/workflows/test.yml` performs:

1. **Dependency Installation**: Installs the package with dev dependencies
2. **Browser Setup**: Installs Chromium for Playwright
3. **Backend Tests**: Runs pytest with coverage reporting
4. **E2E Tests**: Executes browser smoke tests
5. **Artifact Upload**: Saves `coverage.xml` as a build artifact

The CI environment uses `config.settings.test` with SQLite, keeping builds self-contained without external service dependencies.

### CI Environment

- **OS**: ubuntu-latest
- **Python**: 3.12
- **Database**: SQLite (via test settings)
- **Browser**: Chromium