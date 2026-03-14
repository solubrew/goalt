# CI/CD Pipeline Documentation

## Overview

This document describes the continuous integration and deployment pipeline for GoaLT.

## GitHub Actions Workflow

The project uses GitHub Actions for CI/CD. See `.github/workflows/ci.yml`.

### Workflow Triggers

- **Push** to `main` or `orin-ws` branches
- **Pull requests** to `main` branch

### Jobs

#### Test Job
- Runs on: `ubuntu-latest`
- Python version: 3.10
- Steps:
  1. Checkout code
  2. Set up Python
  3. Install dependencies
  4. Run tests with pytest
  5. Run type check with pyright
  6. Run security checks (bandit, ruff)

## Local Development

To run the same checks locally:

```bash
# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Run type check
pyright goalt/

# Run security checks
bandit -r goalt/
ruff check goalt/
```
